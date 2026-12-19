"""Проекты Blue Carbon — объекты от предоплаты до последнего сома.

Blue Carbon продаёт не коробки, а объекты: панели, инверторы и монтаж для
школы, айыл окмоту, фермера. Каждый объект живёт месяцами — предоплата,
закупка, отгрузка, монтаж, акт, оплата, — и всё это уже лежит в журнале
проводок управленки, только вперемешку. Здесь журнал собирается обратно в
объекты: этапы с датами для диаграммы Ганта и деньги рядом.

Проект — покупатель (счета 1410/3210). Расходы монтажа ведутся на 7400.1, и
к покупателю их привязывает только договор: в субконто расхода стоит договор
покупателя — тот же, что во втором субконто его 1410/3210. Названия объектов
не сравниваются и ничего не угадывается. Расход без договора покупателя —
отдельная строка «Расход без договора»: её видно сразу, и бухгалтерия
проставляет договор.
"""

import json
from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import or_
from sqlalchemy.orm import Session

from .. import models
from ..routers.ledger import base_scope

ORG = "bluecarbon"
CUSTOMER_ACCOUNTS = ("1410", "3210")
# Выручка: 6110 — товары и монтаж, 6120 — прочая реализация (её сторно по
# покупателю — тоже возврат).
REVENUE_PREFIX = "61"
OBJECT_COST_ACCOUNT = "7400.1"
# Себестоимость реализации: 72xx — товар, 71xx — материалы монтажа
# (кабели, крепления), которые списываются со склада той же реализацией.
GOODS_COST_PREFIXES = ("71", "72")
GOODS_PREFIXES = ("161", "162", "163", "164")
MONEY_PREFIXES = ("11", "12")
# Отгрузили и ждём оплату дольше месяца — это уже просрочка, а не «ещё
# не дошли деньги».
OVERDUE_DAYS = 30
# Последний расход по объекту свежее двух недель — монтаж, скорее всего,
# ещё идёт; старше — похоже, закончен, но это должен подтвердить человек.
INSTALL_FRESH_DAYS = 14
# Недоплата меньше 1% суммы и меньше 5 000 сом — хвост (округления, скидка
# при расчёте), а не долг, который надо выбивать.
TAIL_SHARE = 0.01
TAIL_MAX = 5000.0
NO_OBJECT = "Расходы монтажа без объекта"
# «Основной договор» есть почти у каждого контрагента — по нему объект не
# отличить, поэтому для связи расхода с покупателем он не годится.
GENERIC_CONTRACT = "основной договор"
def _no_contract(name: str | None) -> bool:
    return "без дог" in (name or "").lower()


def parse_plan(raw: str | None) -> list[dict]:
    """График оплат из отметки: [{date, amount, note}] по возрастанию дат.
    Битые строки пропускаем — график вводит человек, и одна опечатка не
    должна ронять страницу проектов."""
    if not raw:
        return []
    try:
        items = json.loads(raw)
    except ValueError:
        return []
    out = []
    for it in items if isinstance(items, list) else []:
        try:
            d = date.fromisoformat(str(it.get("date")))
            a = round(float(it.get("amount") or 0), 2)
        except (TypeError, ValueError, AttributeError):
            continue
        if a > 0:
            out.append({"date": d, "amount": a,
                        "note": (str(it.get("note") or "").strip() or None)})
    return sorted(out, key=lambda x: x["date"])


def _terms(mark, sold: float, paid: float, last_sale, today: date) -> dict:
    """Условия оплаты и что из них следует на сегодня.

    Три случая. График (рассрочка): плановые платежи нарастающим итогом
    против всех фактических оплат покупателя — просрочено то, что по графику
    уже должно было прийти и не пришло. Срок оплаты: весь долг просрочен со
    следующего дня после срока. Ничего не указано — общее правило: месяц
    после последней отгрузки."""
    debt = sold - paid
    plan = parse_plan(mark.pay_plan) if mark else []
    if plan:
        cum, rows, overdue, nxt, since = 0.0, [], 0.0, None, None
        for it in plan:
            cum += it["amount"]
            covered = paid >= cum - 1
            part = paid > cum - it["amount"] + 1 and not covered
            due = it["date"] <= today
            state = "paid" if covered else ("late" if due else ("part" if part else "plan"))
            if not covered and due:
                overdue = cum - paid
                since = since or it["date"]
            if not covered and not due and nxt is None:
                nxt = {"date": it["date"].isoformat(),
                       "amount": round(min(it["amount"], cum - paid), 2)}
            rows.append({"date": it["date"].isoformat(), "amount": it["amount"],
                         "note": it["note"], "cum": round(cum, 2), "state": state})
        return {"kind": "plan", "plan": rows, "planned": round(cum, 2),
                "overdue": round(max(overdue, 0), 2),
                "days_overdue": (today - since).days if since and overdue > 1 else 0,
                "next": nxt,
                # График на меньшую сумму, чем продано, — остаток без срока.
                "unplanned": round(max(sold - cum, 0), 2) if sold - cum > 1 else 0}
    if mark and mark.pay_due:
        late = debt > 1 and mark.pay_due < today
        return {"kind": "due", "due": mark.pay_due.isoformat(),
                "overdue": round(debt, 2) if late else 0.0,
                "days_overdue": (today - mark.pay_due).days if late else 0,
                "next": ({"date": mark.pay_due.isoformat(), "amount": round(debt, 2)}
                         if debt > 1 and not late else None)}
    due = last_sale + timedelta(days=OVERDUE_DAYS) if last_sale else None
    late = bool(due and debt > 1 and due < today)
    return {"kind": "default", "due": due and due.isoformat(),
            "overdue": round(debt, 2) if late else 0.0,
            "days_overdue": (today - due).days if late else 0, "next": None}


def _delivery(sales: list, paid: float, mark) -> dict:
    """Поставлено ли: ручная отметка, иначе реализация в 1С."""
    if mark and mark.delivery == "done":
        return {"state": "done", "date": mark.delivered_on and mark.delivered_on.isoformat(),
                "source": "manual"}
    if sales:
        return {"state": "done", "date": sales[0]["date"].isoformat(),
                "last": sales[-1]["date"].isoformat(), "source": "1c"}
    if paid > 1:
        return {"state": "waiting", "date": None, "source": "1c"}
    return {"state": "none", "date": None, "source": "1c"}


def _install(name: str, objects: list, costs: list, today: date, mark) -> dict:
    """Установлено ли. 1С знает только расходы на объект, поэтому без
    отметки это догадка: свежие расходы — идёт, давние — «был, подтвердите»."""
    if mark and mark.install:
        return {"state": mark.install,
                "date": mark.installed_on and mark.installed_on.isoformat(),
                "source": "manual"}
    text = " ".join([name, *objects]).lower()
    if "без установки" in text:
        return {"state": "not_needed", "date": None, "source": "1c"}
    if costs:
        first, last = costs[0]["date"], costs[-1]["date"]
        state = "progress" if (today - last).days <= INSTALL_FRESH_DAYS else "likely"
        return {"state": state, "date": last.isoformat(),
                "from": first.isoformat(), "source": "1c"}
    return {"state": "unknown", "date": None, "source": "1c"}


def build_projects(db: Session, today: date) -> dict:
    marks = {m.name: m for m in db.query(models.BCProjectMark).all()}
    E = models.LedgerEntry
    rows = base_scope(db.query(
        E.date, E.doc, E.doc_guid, E.debit_account, E.debit_sub,
        E.debit_sub2, E.debit_sub3, E.credit_account, E.credit_sub,
        E.credit_sub2, E.amount, E.content)
        .filter(E.organization == ORG), "upr").all()
    if not rows:
        return {"available": False, "projects": [], "summary": {}}

    projects: dict[str, dict] = {}

    def proj(name: str) -> dict:
        p = projects.get(name)
        if p is None:
            p = projects[name] = {
                "name": name, "client": name, "objects": [],
                "events": [], "sold": 0.0, "paid": 0.0, "goods_cost": 0.0,
                "object_cost": 0.0,
            }
        return p

    sale_client: dict[str, str] = {}   # документ → покупатель
    doc_cost: dict[str, float] = defaultdict(float)
    objects: dict[str, list] = defaultdict(list)  # объект → [(дата, сумма, документ, содержание)]
    # Договор → его покупатели (по 1410/3210). Договор с одним владельцем —
    # точный ключ объекта.
    contract_owners: dict[str, set] = defaultdict(set)
    cost_rows: list = []   # строки 7400.1: (дата, сумма, документ, [субконто], содержание)

    for d, doc, guid, da, ds, ds2, ds3, ka, ks, ks2, amount, content in rows:
        a = float(amount or 0)
        if not a or (doc or "").startswith("Закрытие месяца"):
            continue
        ds, ks = (ds or "").strip(), (ks or "").strip()
        for acc, who, contract in ((da, ds, ds2), (ka, ks, ks2)):
            contract = (contract or "").strip()
            if acc in CUSTOMER_ACCOUNTS and who and contract:
                contract_owners[contract].add(who)
        # Зачёт аванса того же покупателя внутри 1410/3210 — не событие.
        if da in CUSTOMER_ACCOUNTS and ka in CUSTOMER_ACCOUNTS and ds == ks:
            continue
        if da in CUSTOMER_ACCOUNTS and (ka or "").startswith(REVENUE_PREFIX):
            p = proj(ds)
            p["sold"] += a
            p["events"].append({"date": d, "kind": "sale", "amount": a, "doc": doc})
            sale_client[guid or doc] = ds
        elif ka in CUSTOMER_ACCOUNTS and (da or "").startswith(REVENUE_PREFIX):
            p = proj(ks)
            p["sold"] -= a
            p["events"].append({"date": d, "kind": "return", "amount": -a, "doc": doc})
        elif ka in CUSTOMER_ACCOUNTS and (da or "").startswith(MONEY_PREFIXES):
            p = proj(ks)
            p["paid"] += a
            p["events"].append({"date": d, "kind": "payment", "amount": a, "doc": doc})
        elif da in CUSTOMER_ACCOUNTS and (ka or "").startswith(MONEY_PREFIXES):
            p = proj(ds)
            p["paid"] -= a
            p["events"].append({"date": d, "kind": "refund", "amount": -a, "doc": doc})
        if (da or "").startswith(GOODS_COST_PREFIXES) and (ka or "").startswith(GOODS_PREFIXES):
            doc_cost[guid or doc] += a
        # Расходы объектов (7400.1) копятся здесь, а к покупателю
        # привязываются ниже, когда известны все договоры.
        if da == OBJECT_COST_ACCOUNT:
            subs = [x.strip() for x in (ds, ds2, ds3) if x and x.strip()]
            cost_rows.append((d, a, doc, subs, ds, (ds2 or "").strip(), content))

    for key, cost in doc_cost.items():
        client = sale_client.get(key)
        if client:
            projects[client]["goods_cost"] += cost

    # Договор покупателя в субконто расхода — точная связь. Так же точно —
    # если в субконто стоит сам покупатель. Иначе расход остаётся без
    # покупателя: отдельной строкой по объекту, записанному словами.
    exact = {c: next(iter(o)) for c, o in contract_owners.items()
             if len(o) == 1 and not c.lower().startswith(GENERIC_CONTRACT)}
    customers = {n for o in contract_owners.values() for n in o}
    for d, a, doc, subs, article, obj, content in cost_rows:
        contract = next((x for x in subs if x in exact), None)
        client = exact[contract] if contract else next(
            (x for x in subs if x in customers), None)
        if client:
            label = contract or client
            rest = [x for x in subs if x not in (contract, client)]
            p = proj(client)
            if label not in p["objects"]:
                p["objects"].append(label)
            p["object_cost"] += a
            p["events"].append({"date": d, "kind": "cost", "amount": a, "doc": doc,
                                "note": (rest[0] if rest else content) or label})
            continue
        # Договора нет: первое субконто — статья («Установка монтажа»),
        # второе — объект словами, если он записан. Без объекта расход идёт
        # в общую строку «Расходы монтажа без объекта».
        # «Основной договор» вместо объекта — тоже без объекта: по нему не
        # понять, чей это расход.
        if not obj or obj.lower().startswith(GENERIC_CONTRACT):
            obj = NO_OBJECT
        objects[obj].append((d, a, doc, article or content))

    # Расходы без договора — каждый объект отдельной строкой.
    for obj, items in objects.items():
        target = proj(obj)
        target["client"] = None
        target["unlinked"] = True
        target["objects"].append(obj)
        for d, a, doc, content in items:
            target["object_cost"] += a
            target["events"].append({"date": d, "kind": "cost", "amount": a,
                                     "doc": doc, "note": content or obj})

    out = []
    for p in projects.values():
        # Строки одного документа (реализация из пяти позиций, авансовый
        # отчёт из десяти чеков) — одно событие.
        merged: dict = {}
        for e in p["events"]:
            k = (e["date"], e["kind"], e["doc"])
            m = merged.get(k)
            if m is None:
                merged[k] = dict(e)
            else:
                m["amount"] += e["amount"]
                if e.get("note") and e["note"] not in (m.get("note") or ""):
                    m["note"] = f"{m['note']}, {e['note']}" if m.get("note") else e["note"]
        ev = sorted(merged.values(), key=lambda e: (e["date"], e["kind"]))
        if not ev:
            continue
        sales = [e for e in ev if e["kind"] in ("sale", "return")]
        pays = [e for e in ev if e["kind"] in ("payment", "refund")]
        costs = [e for e in ev if e["kind"] == "cost"]
        sold, paid = round(p["sold"], 2), round(p["paid"], 2)
        debt = round(sold - paid, 2)
        first_sale = sales[0]["date"] if sales else None
        last_sale = sales[-1]["date"] if sales else None
        first_pay = pays[0]["date"] if pays else None
        last_pay = pays[-1]["date"] if pays else None

        # Когда оплата догнала отгрузки — день, после которого долг закрыт.
        paid_off = None
        if sales and debt <= 1:
            s = q = 0.0
            for e in ev:
                if e["kind"] in ("sale", "return"):
                    s += e["amount"]
                elif e["kind"] in ("payment", "refund"):
                    q += e["amount"]
                if s > 0 and q >= s - 1:
                    paid_off = e["date"]
            paid_off = paid_off or last_pay

        stages = []
        if first_pay and (not first_sale or first_pay < first_sale):
            stages.append({"kind": "prepay", "label": "Предоплата → отгрузка",
                           "start": first_pay, "end": first_sale or today,
                           "open": not first_sale})
        if costs:
            stages.append({"kind": "install", "label": "Монтаж и расходы по объекту",
                           "start": costs[0]["date"], "end": costs[-1]["date"],
                           "open": False})
        if sales:
            stages.append({"kind": "ship", "label": "Отгрузки / акты",
                           "start": first_sale, "end": last_sale, "open": False})
            tail = 1 < debt <= min(TAIL_MAX, sold * TAIL_SHARE)
            if debt > 1 and not tail:
                stages.append({"kind": "wait", "label": "Ждём оплату",
                               "start": last_sale, "end": today, "open": True})
            elif paid_off and paid_off > last_sale:
                stages.append({"kind": "pay", "label": "Оплата после отгрузки",
                               "start": last_sale, "end": paid_off, "open": False})

        days_wait = (today - last_sale).days if (sales and debt > 1) else 0
        mark = marks.get(p["name"])
        terms = _terms(mark, sold, paid, last_sale, today)
        # Со сроком или графиком «просрочено» решают условия оплаты, а не
        # общий месяц после отгрузки: рассрочка на полгода — не просрочка.
        custom = terms["kind"] != "default"
        late = terms["overdue"] > 1 if custom else days_wait > OVERDUE_DAYS
        if p.get("unlinked"):
            status = "nocontract"
        elif not sales and paid > 1:
            status = "prepaid"
        elif not sales:
            status = "install"
        elif 1 < debt <= min(TAIL_MAX, sold * TAIL_SHARE):
            status = "tail"
            days_wait = 0
        elif debt > 1 and paid < 1:
            status = "nopay" if late else "waiting"
        elif debt > 1:
            status = "overdue" if late else "waiting"
        elif debt < -1:
            status = "prepaid"
        else:
            status = "closed"

        delivery, install = _delivery(sales, paid, mark), _install(
            p["name"], p["objects"], costs, today, mark)
        if install["state"] == "done" and install.get("date"):
            stages.append({"kind": "installed", "label": "Установлено",
                           "start": date.fromisoformat(install["date"]),
                           "end": date.fromisoformat(install["date"]),
                           "open": False})

        margin = round(sold - p["goods_cost"] - p["object_cost"], 2)
        out.append({
            "delivery": delivery,
            "install": install,
            "note": mark.note if mark else None,
            "mark_by": mark.updated_by if mark else None,
            "name": p["name"],
            "client": p["client"],
            "objects": p["objects"],
            "no_contract": _no_contract(p["name"]) or any(_no_contract(o) for o in p["objects"]),
            "status": status,
            "sold": sold, "paid": paid, "debt": debt,
            "paid_pct": round(paid / sold * 100) if sold > 0 else None,
            "goods_cost": round(p["goods_cost"], 2),
            "object_cost": round(p["object_cost"], 2),
            "margin": margin,
            "margin_pct": round(margin / sold * 100) if sold > 0 else None,
            "start": ev[0]["date"].isoformat(),
            "end": max(ev[-1]["date"], today if status in ("waiting", "overdue", "nopay", "prepaid") else ev[-1]["date"]).isoformat(),
            "first_sale": first_sale and first_sale.isoformat(),
            "last_sale": last_sale and last_sale.isoformat(),
            "last_payment": last_pay and last_pay.isoformat(),
            "paid_off": paid_off and paid_off.isoformat(),
            "days_waiting": days_wait,
            "terms": terms,
            "stages": [{**s, "start": s["start"].isoformat(),
                        "end": s["end"].isoformat()} for s in stages],
            "events": [{**e, "date": e["date"].isoformat(),
                        "amount": round(e["amount"], 2)} for e in ev],
        })

    # Расход без договора — наверху: его надо исправить в 1С.
    rank = {"nocontract": 0, "overdue": 0, "nopay": 0, "waiting": 1,
            "prepaid": 2, "install": 3, "tail": 4, "closed": 5}
    out.sort(key=lambda x: (rank[x["status"]], -abs(x["debt"]), x["name"]))
    debt_rows = [x for x in out if x["debt"] > 1]
    summary = {
        "projects": len(out),
        "active": sum(1 for x in out if x["status"] not in ("closed", "tail")),
        "sold": round(sum(x["sold"] for x in out), 2),
        "paid": round(sum(x["paid"] for x in out), 2),
        "debt": round(sum(x["debt"] for x in debt_rows), 2),
        # Просрочено — то, что уже должно было прийти: по графику это только
        # наступившие платежи, а не весь остаток рассрочки.
        "overdue": round(sum(min(x["terms"]["overdue"], x["debt"]) if x["terms"]["kind"] != "default"
                             else x["debt"] for x in debt_rows
                             if x["status"] in ("overdue", "nopay")), 2),
        # Сколько покупатели должны заплатить в ближайшие 30 дней по срокам
        # и графикам — для прогноза денег.
        "due_30": round(sum(x["terms"]["next"]["amount"] for x in out
                            if x["terms"].get("next")
                            and date.fromisoformat(x["terms"]["next"]["date"]) <= today + timedelta(days=30)), 2),
        "advances": round(sum(-x["debt"] for x in out if x["debt"] < -1), 2),
        "no_contract": sum(1 for x in out if x["no_contract"]),
        # Расходы без договора тоже уменьшают маржу: они где-то были.
        "margin": round(sum(x["margin"] for x in out
                            if x["sold"] > 0 or x["status"] == "nocontract"), 2),
        "unlinked": sum(1 for x in out if x["status"] == "nocontract"),
        "unlinked_cost": round(sum(-x["margin"] for x in out
                                   if x["status"] == "nocontract"), 2),
        "delivered": sum(1 for x in out if x["delivery"]["state"] == "done"),
        "not_delivered": sum(1 for x in out if x["delivery"]["state"] == "waiting"),
        "installed": sum(1 for x in out if x["install"]["state"] == "done"),
        "install_progress": sum(1 for x in out if x["install"]["state"] == "progress"),
        "install_check": sum(1 for x in out if x["install"]["state"] in ("likely", "unknown")
                             and x["delivery"]["state"] == "done"),
    }
    updated = max(r[0] for r in rows)
    return {"available": True, "today": today.isoformat(),
            "data_until": updated.isoformat(), "overdue_days": OVERDUE_DAYS,
            "summary": summary, "projects": out}
