"""Сверка управленки с налоговой по журналам проводок.

Документная сверка (страница «Контуры 1С») ищет пару каждому документу. Но
остаток товара и деньги складываются из всех документов сразу, и пропуск
одного звена — забытое списание, оплата, внесённая в одну базу, ручная
операция — виден только здесь, в итоге: штуки по товару и поступления от
покупателей в двух журналах должны совпадать.

Эталон — управленка: она сверена с фактом (пересчёт склада, выписки банка).
Поэтому расхождение остатка — задача налоговой, а оплата, которой нет в
одной из баз, — задача той базы, где её нет.
"""

import re
from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import or_
from sqlalchemy.orm import Session

from .. import models
from ..routers.ledger import base_scope

# Счета товаров: 1610 товары, 1620 материалы (бензин, упаковка), 1640 товары
# в налоговой Хайджина. Остаток считается по всем — забытый бензин в
# налоговой такая же дыра, как забытое списание подгузников.
GOODS_PREFIXES = ("161", "162", "163", "164")
# Покупатели и авансы покупателей — с кредита этих счетов приходят оплаты.
CUSTOMER_ACCOUNTS = ("1410", "3210")
# Касса и банк — куда приходят деньги.
MONEY_PREFIXES = ("10", "12")
# Тестовые QR-платежи по 1–2 сома в налоговой сажают одной суммой, в
# управленке — по точкам. Это не расхождение, и задачей быть не должно.
MIN_PAYMENT = 50.0
# QR-оплату на 1 166,40 в одной базе сажают как 1 166 — тыйыны округляют.
AMOUNT_TOLERANCE = 1.0
# Оплату в две базы сажают в разные дни: выписку разносят пакетом.
PAYMENT_DAYS = 3
# QR вечера пятницы управленка вносит во вторник — это четыре дня.
QR_DAYS = 5


def has_nal_ledger(db: Session, org: str) -> bool:
    return (db.query(models.LedgerEntry.id)
            .filter(models.LedgerEntry.organization == org,
                    models.LedgerEntry.base == "nal").first()) is not None


def has_upr_ledger(db: Session, org: str) -> bool:
    """Управленка без метки base — строки, загруженные до налогового журнала."""
    return (db.query(models.LedgerEntry.id)
            .filter(models.LedgerEntry.organization == org,
                    or_(models.LedgerEntry.base == "upr",
                        models.LedgerEntry.base.is_(None))).first()) is not None


def _norm(name: str) -> str:
    s = (name or "").strip().lower().replace("ё", "е")
    s = re.sub(r"\s+", " ", s)
    # «Детские подгузники ONE» в налоговой и «Подгузники ONE» в управленке —
    # один товар: справочники баз заводили разные люди.
    s = re.sub(r"^детские\s+", "", s)
    return s


def parse_aliases(text: str | None) -> dict[str, str]:
    """«налоговое = управленческое» по строке → карта нормализованных имён."""
    out = {}
    for line in (text or "").splitlines():
        if "=" not in line:
            continue
        a, b = line.split("=", 1)
        if a.strip() and b.strip():
            out[_norm(a)] = _norm(b)
    return out


# Связки, которые налоговая не может вывести сама: на ИП ещё нет реализаций
# со ссылкой на номер управленки, а оплаты уже идут (авансы Байго от ИП
# Мендалы уулу, 02.11.2026). Атабекова — на случай, когда реестр налоговых
# реализаций не загружен.
DEFAULT_PARTY_ALIASES = ("ИП Мендалы уулу = Байго Трейд\n"
                         "ИП Атабекова = Байго Трейд")

# Связки, которые действуют всегда, что бы ни было в настройках. Байго платит
# в налоговой через разные ИП, и список этих ИП растёт: 05.11.2026 добавилась
# ИП Зикирия кызы — и портал поставил «исправить контрагента» на оплату,
# которая записана верно. «ИП *» — любой ИП.
BUILTIN_PARTY_ALIASES = "ИП * = Байго Трейд"

# Любой ИП: в паре вместо слов имени — этот знак.
ANY_IP = frozenset({"*ип"})


def party_aliases_text(cfg) -> str:
    return DEFAULT_PARTY_ALIASES if cfg.party_aliases is None else cfg.party_aliases


def _alias_side(text: str) -> frozenset:
    """Слова имени для связки; «ИП *» — любой ИП."""
    from ..routers.tax import _customer_tokens

    if re.fullmatch(r"\s*ип\s*\*\s*", text, re.IGNORECASE):
        return ANY_IP
    return _customer_tokens(text)


def parse_party_aliases(text: str | None) -> list[tuple[frozenset, frozenset]]:
    """«в налоговой = в управленке» по строке → пары слов имён. Сравнение —
    по словам без кода карточки и формы, поэтому «Байго Трейд» подходит к
    «БАЙГО ТРЕЙД (j8_530) ХАЙДЖИН». «ИП * = Байго Трейд» — любой ИП."""
    out = []
    for line in (text or "").splitlines():
        if "=" not in line:
            continue
        a, b = (_alias_side(x) for x in line.split("=", 1))
        if a and b:
            out.append((a, b))
    return out


def _alias_fits(side: frozenset, name: str | None, tokens: frozenset) -> bool:
    if side == ANY_IP:
        return bool(re.match(r"\s*ип\s", (name or "") + " ", re.IGNORECASE))
    return side <= tokens


def stock_by_item(db: Session, org: str, base: str,
                  aliases: dict[str, str] | None = None) -> dict[str, dict]:
    """Остаток в штуках по каждому товару одного контура."""
    E = models.LedgerEntry
    goods = [E.debit_account.like(p + "%") for p in GOODS_PREFIXES] + \
            [E.credit_account.like(p + "%") for p in GOODS_PREFIXES]
    q = base_scope(
        db.query(E.debit_account, E.debit_sub, E.debit_qty,
                 E.credit_account, E.credit_sub, E.credit_qty)
        .filter(E.organization == org, or_(*goods)), base)
    aliases = aliases or {}
    out: dict[str, dict] = {}

    def add(sub, qty, sign):
        if not sub or qty is None:
            return
        key = _norm(sub)
        key = aliases.get(key, key)
        a = out.get(key)
        if a is None:
            a = out[key] = {"name": sub.strip(), "qty": 0.0}
        a["qty"] += sign * float(qty)

    for da, ds, dq, ca, cs, cq in q.all():
        if da and da.startswith(GOODS_PREFIXES):
            add(ds, dq, 1)
        if ca and ca.startswith(GOODS_PREFIXES):
            add(cs, cq, -1)
    return out


def stock_diffs(db: Session, org: str,
                aliases: dict[str, str] | None = None) -> list[dict]:
    """Товары, у которых остаток в налоговой не равен управленке."""
    upr = stock_by_item(db, org, "upr", aliases)
    nal = stock_by_item(db, org, "nal", aliases)
    out = []
    for key in sorted(set(upr) | set(nal)):
        u = round(upr.get(key, {}).get("qty", 0.0), 3)
        n = round(nal.get(key, {}).get("qty", 0.0), 3)
        if abs(u - n) < 0.001:
            continue
        # Название показываем управленческое: управленка — эталон.
        name = (upr.get(key) or nal.get(key))["name"]
        out.append({"key": key, "item": name, "upr": u, "nal": n,
                    "diff": round(n - u, 3)})
    return out


def _receipts(db: Session, org: str, base: str, since: date) -> list[dict]:
    """Поступления от покупателей — по документу, с суммой и плательщиком."""
    E = models.LedgerEntry
    q = base_scope(
        db.query(E.doc_guid, E.doc, E.date, E.credit_sub, E.amount,
                 E.debit_account)
        .filter(E.organization == org, E.date >= since,
                E.credit_account.in_(CUSTOMER_ACCOUNTS)), base)
    docs: dict[str, dict] = {}
    for guid, doc, d, party, amount, debit in q.all():
        if not debit or not debit.startswith(MONEY_PREFIXES):
            continue
        key = guid or f"{doc}|{d}"
        x = docs.get(key)
        if x is None:
            x = docs[key] = {"doc": doc or "", "date": d,
                             "party": (party or "").strip(), "amount": 0.0}
        x["amount"] += float(amount or 0)
    return [x for x in docs.values() if x["amount"] >= MIN_PAYMENT]


def payment_diffs(db: Session, org: str, since: date) -> dict:
    """Оплаты покупателей, которые есть в одной базе и нет в другой.

    Пара — та же сумма (до сома) и дата в пределах трёх дней. Контрагенты
    в базах разные (в налоговой розница идёт на «ККМ», в управленке — на
    точку), поэтому плательщика для пары не сравниваем."""
    upr = _receipts(db, org, "upr", since)
    nal = _receipts(db, org, "nal", since)
    return pair_payments(upr, nal)


# Расчёты с персоналом по оплате труда.
SALARY_ACCOUNT = "3520"
# Аванс 5-го числа закрывает начисление в конце месяца, а зарплату за месяц
# платят в начале следующего. Выплата без начисления — задача, только если
# начисления нет и через 35 дней.
SALARY_GRACE_DAYS = 35


# Расчёты с подотчётными лицами.
ACCOUNTABLE_ACCOUNT = "1520"
# Срок авансового отчёта — 7 дней с выдачи (учётная политика, п. 11).
ACCOUNTABLE_DAYS = 7


def accountable_overdue(db: Session, org: str, base: str, today: date) -> list[dict]:
    """Подотчёт, по которому нет отчёта дольше ACCOUNTABLE_DAYS дней.

    Выданное под отчёт (Дт 1520) закрывается авансовым отчётом или
    возвратом (Кт 1520). Закрытие идёт в счёт самых ранних выдач.

    Задача появляется, только когда хоть одна незакрытая выдача старше
    срока: свежие выдачи сами по себе — не долг. Но сумма в задаче — весь
    открытый остаток человека, как в карточке 1520 в 1С, а не только
    просроченная часть: иначе портал и 1С показывают разные цифры, а
    свежие выдачи всплывали бы отдельной задачей неделей позже.
    Просроченная часть — отдельно (overdue), отсчёт — от самой ранней
    незакрытой выдачи (since)."""
    E = models.LedgerEntry
    q = base_scope(db.query(
        E.date, E.debit_account, E.debit_sub, E.credit_account, E.credit_sub,
        E.amount).filter(E.organization == org, or_(
            E.debit_account == ACCOUNTABLE_ACCOUNT,
            E.credit_account == ACCOUNTABLE_ACCOUNT)), base)
    issued: dict = defaultdict(list)
    closed: dict = defaultdict(float)
    for d, da, ds, ka, ks, amount in q.all():
        a = float(amount or 0)
        if da == ka:
            continue
        if da == ACCOUNTABLE_ACCOUNT:
            issued[(ds or "").strip()].append((d, a))
        if ka == ACCOUNTABLE_ACCOUNT:
            closed[(ks or "").strip()] += a
    cutoff = today - timedelta(days=ACCOUNTABLE_DAYS)
    out = []
    for who, rows in issued.items():
        left = closed.get(who, 0.0)
        overdue, total, since = 0.0, 0.0, None
        for d, a in sorted(rows):
            covered = min(a, left)
            left -= covered
            rest = a - covered
            if rest <= 0.005:
                continue
            total += rest
            since = since or d
            if d <= cutoff:
                overdue += rest
        if overdue >= 1 and who:
            out.append({"person": who, "amount": round(total, 2),
                        "overdue": round(overdue, 2), "since": since})
    return out


def salary_gaps(db: Session, org: str, base: str, today: date) -> list[dict]:
    """Сотрудники, которым выплачено больше, чем начислено.

    Начисленное выплачивается, а обратное не проверял никто: месяцы,
    начисленные символической суммой, неначисленный месяц, оплата услуг
    «прочим расходом» на счёте зарплаты, доля зарплаты, которую фирма
    платит, но не начисляет. Считаем по сотруднику: всё начисленное против
    выплаченного (и удержанного) раньше чем 35 дней назад."""
    E = models.LedgerEntry
    q = base_scope(db.query(
        E.date, E.debit_account, E.debit_sub, E.credit_account, E.credit_sub,
        E.amount).filter(E.organization == org, or_(
            E.debit_account == SALARY_ACCOUNT,
            E.credit_account == SALARY_ACCOUNT)), base)
    cutoff = today - timedelta(days=SALARY_GRACE_DAYS)
    accrued: dict = defaultdict(float)
    paid: dict = defaultdict(list)
    for d, da, ds, ka, ks, amount in q.all():
        a = float(amount or 0)
        if da == ka:
            continue
        if ka == SALARY_ACCOUNT:
            accrued[(ks or "").strip()] += a
        if da == SALARY_ACCOUNT and d <= cutoff:
            paid[(ds or "").strip()].append((d, a))
    out = []
    for who, rows in paid.items():
        excess = sum(a for _, a in rows) - accrued.get(who, 0.0)
        if excess < 1 or not who:
            continue
        # С какой выплаты начался перебор: идём от последних к первым, пока
        # не наберём лишнее.
        left, since = excess, None
        for d, a in sorted(rows, reverse=True):
            since = d
            left -= a
            if left <= 0:
                break
        out.append({"employee": who, "amount": round(excess, 2), "since": since})
    return out


def qr_missing(db: Session, org: str, base: str = "upr",
               since: date | None = None) -> list[dict]:
    """QR-оплаты из отчёта банка, которых нет в управленке (base="upr") или
    в налоговой (base="nal"). В налоговой розничная QR-оплата — поступление
    на банк от «ККМ»; пачка нескольких QR одной строкой — тоже пара.

    Сверка баз видит только то, что внесено хотя бы в одну: три QR вечера
    26.10 на 7 182 сом не внесли ни управленка, ни налоговая — и задачи не
    было. Пара — оплата покупателя в управленке на ту же сумму (до сома) в
    пределах пяти дней: QR вечера пятницы вносят во вторник. Две-три QR
    одной точки, внесённые одной оплатой, — тоже пара.

    Дата «Контроль с» здесь не действует: отчёт загружают за тот период,
    который хотят сверить, — загрузили июль, значит, сверяем июль. Сдвигать
    «Контроль с» ради этого нельзя: вместе с QR всплыла бы вся история
    документов."""
    Q = models.QrPayment
    qr = [{"txn_id": t, "date": d, "paid_at": at, "amount": float(a or 0),
           "party": c or ""}
          for t, d, at, a, s, c in db.query(
              Q.txn_id, Q.date, Q.paid_at, Q.amount, Q.status, Q.comment)
          .filter(Q.organization == org).all()
          if (s or "").lower() == "оплата прошла" and float(a or 0) >= MIN_PAYMENT
          and (since is None or d >= since)]
    if not qr:
        return []
    first = min(q["date"] for q in qr)
    rec = _receipts(db, org, base, first - timedelta(days=QR_DAYS))
    missing, free = _pair_qr(qr, rec)
    missing = _batches(missing, rec, free, QR_DAYS)
    return _split_qr(missing, [rec[i] for i in sorted(free)])


def _pair_qr(qr: list[dict], upr: list[dict]) -> tuple[list[dict], set]:
    """QR по порядку времени — к самой ранней свободной оплате той же суммы,
    внесённой в день QR или позже, но не позже чем через QR_DAYS.

    Сверка баз ищет пару сначала в тот же день — там это верно. А QR
    банк зачисляет с задержкой: QR вечера пятницы 31.07 пришли в выписку
    04.08, и каждая следующая оплата той же суммы съезжает на день-два. Пара
    «в тот же день» цепляла QR 04.08 к оплате 04.08, и QR 31.07 оставался
    без пары, хотя оплат в управленке ровно столько же, сколько QR."""
    by_amount: dict = defaultdict(list)
    for i, u in enumerate(upr):
        by_amount[round(u["amount"])].append(i)
    free = set(range(len(upr)))
    missing = []
    for q in sorted(qr, key=lambda x: (x["date"], x["paid_at"])):
        a = round(q["amount"])
        cand = [i for k in (a - 1, a, a + 1) for i in by_amount.get(k, ())
                if i in free
                and abs(upr[i]["amount"] - q["amount"]) < AMOUNT_TOLERANCE
                and 0 <= (upr[i]["date"] - q["date"]).days <= QR_DAYS]
        if cand:
            free.discard(min(cand, key=lambda i: (upr[i]["date"], i)))
        else:
            missing.append(q)
    return missing, free


# Склад Хайджин в Оше. «Глобус 14 Ош Нурзаман» покупает у Инновейва, а товар
# везут со склада Хайджин в Оше. Инновейв продаёт со своего склада в Бишкеке,
# поэтому под каждую такую продажу Хайджин перемещает те же штуки со склада
# Ош на основной склад — иначе в Оше по 1С лежит товар, которого там уже нет.
OSH_CUSTOMERS = ("нурзаман",)
OSH_SELLER, OSH_KEEPER = "innowave", "hygiene"
OSH_DAYS = 3


def osh_transfers_missing(db: Session, since: date) -> list[dict]:
    """Продажи Инновейва ошским магазинам без перемещения Хайджин Ош → Бишкек.

    Пара — перемещение со склада Ош того же товара не дальше OSH_DAYS дней
    от продажи, раньше или позже: штуки гасятся сначала ближайшим по дате.
    Перемещение №8 от 01.09.2026 закрыло задним числом продажи за год одним
    документом — поэтому сверяем с «Контроль с», а не за всё время.
    Возвраты не учитываются: их возят обратно, а не в Ош."""
    E = models.LedgerEntry

    def lines(org, *filters):
        q = db.query(E.date, E.doc, E.doc_guid, E.debit_account, E.debit_sub,
                     E.debit_sub2, E.credit_account, E.credit_sub, E.credit_sub2,
                     E.debit_qty, E.credit_qty, E.amount).filter(E.organization == org, *filters)
        return base_scope(q, "upr").all()

    sales: dict[str, dict] = {}
    for (d, doc, guid, da, ds, d2, ca, cs, c2, dq, cq, amount) in lines(
            OSH_SELLER, E.date >= since, E.doc.like("Реализация%")):
        x = sales.setdefault(guid or doc, {"doc": doc or "", "date": d, "party": "",
                                           "items": defaultdict(float), "amount": 0.0})
        if da == "1410":
            x["party"] = (ds or "").strip()
            x["amount"] += float(amount or 0)
        if ca == "1610" and cs:
            x["items"][cs.strip()] += float(cq or 0)
    sales = {k: x for k, x in sales.items()
             if any(c in x["party"].lower() for c in OSH_CUSTOMERS)}
    if not sales:
        return []
    pool: dict[str, list] = defaultdict(list)
    for (d, doc, guid, da, ds, d2, ca, cs, c2, dq, cq, amount) in lines(
            OSH_KEEPER, E.date >= since - timedelta(days=OSH_DAYS),
            E.doc.like("Перемещение%"), E.debit_account == "1610"):
        if "ош" in (c2 or "").lower().split() and "ош" not in (d2 or "").lower().split():
            pool[_norm(ds)].append([d, float(dq or 0)])
    out = []
    for x in sorted(sales.values(), key=lambda x: (x["date"], x["doc"])):
        left = {}
        for item, qty in x["items"].items():
            need = qty
            for t in sorted(pool.get(_norm(item), []),
                            key=lambda t: (abs((t[0] - x["date"]).days), t[0])):
                if need <= 0.001:
                    break
                if abs((t[0] - x["date"]).days) > OSH_DAYS or t[1] <= 0:
                    continue
                take = min(need, t[1])
                t[1] -= take
                need -= take
            if need > 0.001:
                left[item] = need
        if left:
            out.append({**x, "items": left})
    return out


# Выписка банка против базы: дни, на которые проводка может разойтись с
# датой операции в банке.
BANK_DAYS = 3


def _bank_lines(db: Session, org: str, base: str, since: date) -> list[dict]:
    """Движения по банковским счетам (12xx) в базе — построчно: в одном
    платёжном поручении 1С и платёж, и комиссия банка, а в выписке это
    две строки. Перевод между своими счетами — и приход, и расход."""
    E = models.LedgerEntry
    q = base_scope(
        db.query(E.date, E.doc, E.debit_account, E.debit_sub, E.credit_account,
                 E.credit_sub, E.amount)
        .filter(E.organization == org, E.date >= since,
                or_(E.debit_account.like("12%"), E.credit_account.like("12%"))), base)
    out = []
    for d, doc, da, ds, ca, cs, a in q.all():
        a = float(a or 0)
        if (da or "").startswith("12"):
            out.append({"date": d, "dir": "in", "amount": a, "doc": doc or "", "party": cs or ""})
        if (ca or "").startswith("12"):
            out.append({"date": d, "dir": "out", "amount": a, "doc": doc or "", "party": ds or ""})
    return out


def bank_missing(db: Session, org: str, base: str) -> tuple[list, dict]:
    """Операции выписки банка, которых нет в базе.

    Пара — движение по банку в базе той же суммы (до сома), того же
    направления, не дальше BANK_DAYS дней. Если строке выписки не нашлось
    пары, а непарные строки базы того же дня в сумме дают её сумму, это
    один платёж, разнесённый в базе на несколько строк (например, одна
    оплата по договору — несколько выплат по людям в управленке).

    QR в задачи не идут — их сверяет QR-отчёт банка. Комиссии банка
    возвращаются отдельно, по месяцам: базы проводят их сводно.
    Возвращает (непарные операции, {месяц: [непарные комиссии]})."""
    from .bank_statement import is_fee

    T = models.BankTxn
    txns = [t for t in db.query(T).filter(T.organization == org).all() if not t.is_qr]
    if not txns:
        return [], {}
    first = min(t.date for t in txns)
    led = _bank_lines(db, org, base, first - timedelta(days=BANK_DAYS))
    free = set(range(len(led)))
    by_amount: dict = defaultdict(list)
    for i, x in enumerate(led):
        by_amount[(x["dir"], round(x["amount"]))].append(i)
    missing = []
    for t in sorted(txns, key=lambda t: (t.date, t.id)):
        dirn = "in" if float(t.amount_in or 0) else "out"
        amount = float(t.amount_in or 0) or float(t.amount_out or 0)
        a = round(amount)
        cand = [i for k in (a - 1, a, a + 1) for i in by_amount.get((dirn, k), ())
                if i in free and abs(led[i]["amount"] - amount) < AMOUNT_TOLERANCE
                and abs((led[i]["date"] - t.date).days) <= BANK_DAYS]
        if cand:
            free.discard(min(cand, key=lambda i: (abs((led[i]["date"] - t.date).days), i)))
        else:
            missing.append((t, dirn, amount))
    left = []
    for t, dirn, amount in missing:
        same = [i for i in free if led[i]["dir"] == dirn and led[i]["date"] == t.date]
        if len(same) > 1 and abs(sum(led[i]["amount"] for i in same) - amount) < AMOUNT_TOLERANCE:
            free.difference_update(same)
            continue
        left.append(t)
    fees: dict = defaultdict(list)
    rest = []
    for t in left:
        if is_fee(t):
            fees[t.date.strftime("%Y-%m")].append(t)
        else:
            rest.append(t)
    # Комиссии месяца: если непарных мелких расходов (до 500 сом) в базе за
    # месяц не меньше, чем непарных комиссий в выписке, — проведены сводно.
    for month in list(fees):
        booked = sum(led[i]["amount"] for i in free
                     if led[i]["dir"] == "out" and led[i]["amount"] <= 500
                     and led[i]["date"].strftime("%Y-%m") == month)
        need = sum(float(t.amount_out or 0) for t in fees[month])
        if booked + AMOUNT_TOLERANCE >= need:
            del fees[month]
    return rest, dict(fees)


def _split_qr(missing: list[dict], free: list[dict]) -> list[dict]:
    """Один QR, разнесённый в управленке на несколько точек: QR 25.08 на
    16 300 — это «Маркет Таза шоп Араванская» 9 300 и «Тазалык дуйносу»
    7 000. Если сумма двух-четырёх непарных оплат управленки в пределах
    окна равна непарному QR (до сома на оплату), QR внесён."""
    from itertools import combinations

    left = list(free)
    out = []
    for q in sorted(missing, key=lambda x: x["date"]):
        near = [u for u in left if abs((u["date"] - q["date"]).days) <= QR_DAYS
                and u["amount"] < q["amount"] + AMOUNT_TOLERANCE]
        hit = None
        if 2 <= len(near) <= 12:
            for k in range(2, min(BATCH_MAX, len(near)) + 1):
                hit = next((c for c in combinations(near, k)
                            if abs(sum(u["amount"] for u in c) - q["amount"])
                            < AMOUNT_TOLERANCE * k), None)
                if hit:
                    break
        if hit:
            for u in hit:
                left.remove(u)
        else:
            out.append(q)
    return out


def _other_inflows(db: Session, org: str, since: date) -> list[dict]:
    """Поступления на кассу и банк налоговой, проведённые НЕ как оплата
    покупателя: возврат аванса поставщиком, прочий приход, займ. Переводы
    между своими счетами (касса ↔ банк) не в счёт."""
    E = models.LedgerEntry
    q = base_scope(
        db.query(E.doc_guid, E.doc, E.date, E.credit_account, E.credit_sub,
                 E.content, E.amount, E.debit_account)
        .filter(E.organization == org, E.date >= since), "nal")
    docs: dict[str, dict] = {}
    for guid, doc, d, acc, party, content, amount, debit in q.all():
        if not debit or not debit.startswith(MONEY_PREFIXES):
            continue
        if not acc or acc in CUSTOMER_ACCOUNTS or acc.startswith(MONEY_PREFIXES):
            continue
        key = guid or f"{doc}|{d}"
        x = docs.get(key)
        if x is None:
            x = docs[key] = {"doc": doc or "", "date": d, "account": acc,
                             "party": (party or "").strip(),
                             "content": (content or "").strip(), "amount": 0.0}
        x["amount"] += float(amount or 0)
    return [x for x in docs.values() if x["amount"] >= MIN_PAYMENT]


def _wrong_operation(only_upr: list[dict], other: list[dict]) -> tuple[list, list]:
    """Оплата покупателя из управленки, которой нет среди оплат покупателей
    налоговой, но в налоговой в те же дни есть поступление на ту же сумму
    другим видом операции — значит, её провели не тем видом: Ош рынок
    25 200 от 05.10 налоговая записала «возвратом аванса» от поставщика."""
    free = list(range(len(other)))
    left, wrong = [], []
    for u in sorted(only_upr, key=lambda x: x["date"]):
        best = None
        for i in free:
            n = other[i]
            days = abs((n["date"] - u["date"]).days)
            if abs(n["amount"] - u["amount"]) < AMOUNT_TOLERANCE and days <= PAYMENT_DAYS \
                    and (best is None or days < best[0]):
                best = (days, i)
        if best is None:
            left.append(u)
        else:
            free.remove(best[1])
            wrong.append((u, other[best[1]]))
    return left, wrong


def _party_mismatch(db: Session, org: str, pairs: list,
                    manual: list | None = None) -> list:
    """Пары, где сумма и дата сошлись, а покупатель — нет: в налоговой оплата
    записана на юрлицо (Булак Маркет, ИП Маманов), а в управленке это оплата
    точки или другого покупателя. Розница в налоговой — «ККМ», не юрлицо.
    Связки, которые налоговая сама держит по реализациям (Байго → ИП
    Атабекова), ошибкой не считаются. Те, что налоговая связать не может
    (на ИП ещё нет реализаций, только авансы), — ручной список manual из
    настроек бота: пары слов (налоговая, управленка)."""
    from ..routers.tax import _customer_tokens, _is_legal, _party_aliases

    odd = [(u, n) for u, n in pairs
           if _is_legal(n["party"])
           and not _customer_tokens(u["party"]) & _customer_tokens(n["party"])]
    if not odd:
        return []
    aliases = _party_aliases(db, org)

    manual = (manual or []) + parse_party_aliases(BUILTIN_PARTY_ALIASES)

    def linked(u, n):
        ut, nt = _customer_tokens(u["party"]), _customer_tokens(n["party"])
        un, nn = u["party"], n["party"]
        return (ut, nt) in aliases or any(
            (_alias_fits(a, nn, nt) and _alias_fits(b, un, ut))
            or (_alias_fits(a, un, ut) and _alias_fits(b, nn, nt))
            for a, b in manual)
    return [(u, n) for u, n in odd if not linked(u, n)]


def pair_payments(upr: list[dict], nal: list[dict],
                  days_max: int = PAYMENT_DAYS) -> dict:
    """Пары оплат: сначала — та же дата и сумма, потом оставшимся — ±3 дня.

    Розничные точки платят одними и теми же суммами (874, 1 749, 3 499 —
    цены упаковок), по десятку в день. Если сразу искать ближайшую в окне
    ±3 дня, один непарный платёж «съедает» чужую пару соседнего дня, тот —
    следующего, и «без пары» в итоге оказываются Комбини и Уют 22.10, хотя
    на самом деле в налоговой не хватает двух оплат 12.10, слитых в одну
    «ККМ 2 624» от 09.10."""
    free = set(range(len(nal)))
    rest = []
    pairs = []
    by_day: dict = defaultdict(list)
    for i, n in enumerate(nal):
        by_day[(n["date"], round(n["amount"]))].append(i)
    for u in sorted(upr, key=lambda x: x["date"]):
        same = [i for i in by_day.get((u["date"], round(u["amount"])), [])
                if i in free and abs(nal[i]["amount"] - u["amount"]) < AMOUNT_TOLERANCE]
        if same:
            free.remove(same[0])
            pairs.append((u, nal[same[0]]))
        else:
            rest.append(u)
    only_upr = []
    for u in rest:
        best = None
        for i in free:
            n = nal[i]
            if abs(n["amount"] - u["amount"]) >= AMOUNT_TOLERANCE:
                continue
            days = abs((n["date"] - u["date"]).days)
            if days <= days_max and (best is None or days < best[0]):
                best = (days, i)
        if best is None:
            only_upr.append(u)
        else:
            free.remove(best[1])
            pairs.append((u, nal[best[1]]))
    only_upr = _batches(only_upr, nal, free, days_max)
    return {"only_upr": only_upr, "only_nal": [nal[i] for i in sorted(free)],
            "pairs": pairs}


# Пачка ККМ: сколько оплат управленки может лечь в одну строку налоговой.
BATCH_MAX = 4
# Оплата сети одним платежом: на сколько её точек управленка может разнести.
CHAIN_MAX = 8


def _batches(only_upr: list[dict], nal: list[dict], free: set,
             days_max: int = PAYMENT_DAYS) -> list[dict]:
    """Розничные оплаты налоговая вправе проводить пачкой через ККМ: две
    оплаты точек 12.10 — Family Home 1 749 и Альбина 874 — в налоговой
    одной строкой «ККМ 2 624». Если сумма нескольких непарных оплат
    управленки в пределах трёх дней равна непарной строке налоговой (до
    сома на оплату), это пачка, а не два пропуска и одна лишняя."""
    from itertools import combinations

    from ..routers.tax import _customer_tokens, _is_legal

    left = list(only_upr)
    for i in sorted(free, key=lambda i: nal[i]["date"]):
        n = nal[i]
        if _is_legal(n.get("party")):
            # Оплата юрлица в пачку собирается только из оплат его же точек:
            # «Умай Групп ОсОО - Глобус» 85 108 в управленке разнесён на
            # «Глобус 11», «Глобус 12», «Глобус 14», «Глобус 26». Случайно
            # совпавшая сумма чужих мелких оплат юрлицо прятать не должна.
            chain = _customer_tokens(n.get("party"))
            near = [u for u in left if abs((u["date"] - n["date"]).days) <= days_max
                    and u["amount"] < n["amount"] + AMOUNT_TOLERANCE
                    and _customer_tokens(u.get("party")) & chain]
            most = CHAIN_MAX
        else:
            near = [u for u in left if abs((u["date"] - n["date"]).days) <= days_max
                    and u["amount"] < n["amount"] + AMOUNT_TOLERANCE
                    and not _is_legal(u.get("party"))]
            most = BATCH_MAX
        if len(near) < 2 or len(near) > 12:
            continue
        hit = None
        for k in range(2, min(most, len(near)) + 1):
            for combo in combinations(near, k):
                if abs(sum(u["amount"] for u in combo) - n["amount"]) < AMOUNT_TOLERANCE * k:
                    hit = combo
                    break
            if hit:
                break
        if hit:
            free.discard(i)
            for u in hit:
                left.remove(u)
    return left


# Как документ, которого нет во второй базе, сдвигает остаток «нал − упр».
# Продажа, внесённая только в управленку, — в налоговой товар ещё на складе,
# там больше; поступление только в управленке — в налоговой меньше. Документ
# только в налоговой — наоборот.
_OUTFLOW = ("sale", "writeoff")
_INFLOW = ("purchase", "return")


def _doc_lines(db: Session, org: str, kind: str, side: str, number: str | None,
               d: date, party: str | None) -> list[tuple[str, float]]:
    """Товары и штуки одного документа — из строк выгрузки его базы."""
    if side == "upr" and kind == "return":
        # Строки возвратов управленки лежат без номера документа — только
        # дата и покупатель; по ним и находим.
        R = models.ReturnLine
        q = db.query(R.product, R.qty).filter(
            R.organization == org, R.date == d, R.client == party)
    elif side == "upr":
        model, name = {
            "sale": (models.Sale, models.Sale.product),
            "writeoff": (models.WriteOff, models.WriteOff.product),
            "purchase": (models.Purchase, models.Purchase.product),
        }.get(kind, (None, None))
        if model is None or not number:
            return []
        q = db.query(name, model.qty).filter(
            model.organization == org, model.doc_number == number,
            model.date == d)
    else:
        if not number:
            return []
        T = models.TaxOperation
        q = db.query(T.product, T.qty).filter(
            T.organization == org, T.kind == kind, T.doc_number == number,
            T.date == d,
            # Доп. расходы повторяют товары поступления — не второй приход.
            or_(T.source.is_(None), ~T.source.ilike("%доп расход%")))
    return [(p, float(qty)) for p, qty in q.all() if p and qty]


# Вид документа → начало его названия в журнале проводок обеих баз
# («Реализация товаров и услуг 136 от…», «Реализация ТМЗ и услуг 00000000137
# от…»).
_LEDGER_DOC = {"sale": "Реализация", "return": "Возврат",
               "writeoff": "Списание", "purchase": "Поступление"}


def _ledger_docs(db: Session, org: str, base: str, since: date) -> set | None:
    """Документы, уже попавшие в журнал проводок базы: (вид, номер, дата).
    None — журнала этой базы нет вовсе, проверять не по чему."""
    L = models.LedgerEntry
    cond = (L.base == "nal") if base == "nal" else or_(L.base == "upr", L.base.is_(None))
    rows = (db.query(L.doc, L.date).filter(L.organization == org, cond,
                                           L.date >= since).distinct().all())
    if not rows and not (has_nal_ledger(db, org) if base == "nal"
                         else has_upr_ledger(db, org)):
        return None
    out = set()
    for doc, d in rows:
        for kind, head in _LEDGER_DOC.items():
            if (doc or "").startswith(head):
                out.add((kind, _doc_number(doc), d))
    return out


def pending_by_item(db: Session, org: str, pending: list[dict],
                    aliases: dict[str, str]) -> dict[str, dict]:
    """На сколько штук по каждому товару остаток налоговой обязан отличаться
    от управленки из-за документов, ещё не внесённых во вторую базу.

    Невнесённая реализация №134 на 150 шт — и в налоговой ровно на 150 шт
    больше: это не вторая задача, а та же самая.

    Остаток считается по журналам проводок, а список документов — по
    отдельным выгрузкам документов. Из 1С они приходят разными файлами и не
    всегда одновременно: реализация №137 уже была в выгрузке реализаций, а
    журнал налоговой ещё старый, без неё. Вычесть её штуки из остатка,
    который их ещё не видел, — значит создать «лишние 42 шт.» на ровном
    месте. Поэтому документ учитывается, только если он уже есть в журнале
    своей базы; не попал — подождём следующей выгрузки журнала."""
    out: dict[str, dict] = {}
    mine = [p for p in pending if p["org"] == org
            and p["kind"] in _OUTFLOW + _INFLOW]
    since = min((p["date"] for p in mine), default=None)
    journals = ({"upr": _ledger_docs(db, org, "upr", since),
                 "tax": _ledger_docs(db, org, "nal", since)} if since else {})
    for p in mine:
        kind, side = p["kind"], p["side"]
        seen = journals.get(side)
        num = re.sub(r"^[0\-]+(?=\d)", "", p.get("number") or "")
        num = re.sub(r"\D.*$", "", num) if num else ""
        if seen is not None and num and (kind, num, p["date"]) not in seen:
            continue
        sign = (1 if kind in _OUTFLOW else -1) * (1 if side == "upr" else -1)
        for product, qty in _doc_lines(db, org, kind, side, p.get("number"),
                                   p["date"], p.get("party")):
            key = _norm(product)
            key = aliases.get(key, key)
            a = out.setdefault(key, {"qty": 0.0, "docs": []})
            a["qty"] += sign * qty
            label = p["label"]
            if label not in a["docs"]:
                a["docs"].append(label)
    return out


# За сколько дней назад искать документы, уже пришедшие файлом документов,
# но ещё не попавшие в журнал проводок своей базы. Файлы из 1С расходятся
# на минуты-часы; две недели — с большим запасом.
LAG_DAYS = 14


def _norm_num(number: str | None) -> str:
    n = re.sub(r"^[0\-]+(?=\d)", "", number or "")
    return re.sub(r"\D.*$", "", n)


def journal_lag(db: Session, org: str, pending: list[dict],
                aliases: dict[str, str], today: date) -> dict[str, dict]:
    """Документы, которые уже есть в выгрузке документов своей базы, но ещё
    не в её журнале проводок, — на сколько штук из-за них «врёт» остаток.

    Остаток считается по журналу, а пары документов — по файлам документов.
    Налоговая выгрузила реализацию №138 (Глобус, 6 пачек L): файл реализаций
    уже пришёл, и портал спарил её с №136 управленки, а журнал налоговой ещё
    старый — в нём эти 6 пачек на складе. Выходило «в налоговой лишние 6 шт.»
    на ровном месте. Документы без пары сюда не входят: их учитывает
    pending_by_item, и только когда они уже в журнале."""
    lo = today - timedelta(days=LAG_DAYS)
    skip = {(p["side"], p["kind"], _norm_num(p.get("number")), p["date"])
            for p in pending if p["org"] == org}
    out: dict[str, dict] = {}
    for side, base in (("tax", "nal"), ("upr", "upr")):
        seen = _ledger_docs(db, org, base, lo)
        if seen is None:
            continue
        docs: set = set()
        if side == "tax":
            T = models.TaxOperation
            for kind, num, d in (db.query(T.kind, T.doc_number, T.date)
                                 .filter(T.organization == org, T.date >= lo,
                                         T.date <= today,
                                         T.kind.in_(_OUTFLOW + _INFLOW))
                                 .distinct().all()):
                docs.add((kind, num, d))
        else:
            for kind, model in (("sale", models.Sale),
                                ("writeoff", models.WriteOff),
                                ("purchase", models.Purchase)):
                for num, d in (db.query(model.doc_number, model.date)
                               .filter(model.organization == org,
                                       model.date >= lo, model.date <= today)
                               .distinct().all()):
                    docs.add((kind, num, d))
        for kind, num, d in docs:
            n = _norm_num(num)
            if not n or (kind, n, d) in seen or (side, kind, n, d) in skip:
                continue
            # Не в журнале своей базы: остаток этой базы ещё «до документа».
            sign = (1 if kind in _OUTFLOW else -1) * (1 if side == "tax" else -1)
            base_name = "налоговой" if side == "tax" else "управленки"
            label = (f"{'реализация' if kind == 'sale' else kind} №{n} {base_name} "
                     f"ещё не в журнале проводок")
            for product, qty in _doc_lines(db, org, kind, side, num, d, None):
                key = _norm(product)
                key = aliases.get(key, key)
                a = out.setdefault(key, {"qty": 0.0, "docs": []})
                a["qty"] += sign * qty
                if label not in a["docs"]:
                    a["docs"].append(label)
    return out


def _doc_number(doc: str) -> str | None:
    m = re.search(r"(\d+)\s+от", doc or "")
    return (m.group(1).lstrip("0") or "0") if m else None


def extra_events(db: Session, cfg: "models.TaskBotSettings | None",
                 today: date, pending: list[dict] | None = None) -> list[dict]:
    """Расхождения остатков и оплат — в виде событий журнала контуров.

    Остатки и оплаты считаются только для фирм, где загружен налоговый
    журнал: без него налоговой стороны нет вовсе, и «всё расходится» было бы
    враньём. Зарплата и подотчёт — своя галочка и своя логика (срок внутри
    каждой базы, см. _staff_events), налоговая им не нужна.

    pending — документы без пары во второй базе, по которым уже есть задача
    («внести реализацию №134»). Разница остатка, которую они объясняют,
    отдельной задачей не становится: внесут документ — сойдётся и остаток."""
    if cfg is None:
        return []
    aliases = parse_aliases(cfg.item_aliases)
    since = cfg.control_from or today.replace(day=1)
    stock_orgs = split_orgs(cfg.stock_orgs)
    pay_orgs = split_orgs(cfg.payment_orgs)
    out: list[dict] = []
    for org in models.ORGS:
        if org in staff_orgs(cfg):
            out += _staff_events(db, org, today)
        if has_nal_ledger(db, org):
            out += tax_events(db, org, today)
        if org not in stock_orgs and org not in pay_orgs:
            continue
        if not has_nal_ledger(db, org):
            continue
        if org in stock_orgs:
            waiting = pending_by_item(db, org, pending or [], aliases)
            lag = journal_lag(db, org, pending or [], aliases, today)
            for d in stock_diffs(db, org, aliases):
                w = waiting.get(d["key"])
                g = lag.get(d["key"])
                rest = round(d["diff"] - (w["qty"] if w else 0.0)
                             - (g["qty"] if g else 0.0), 3)
                if abs(rest) < 0.001:
                    continue
                note = f"упр {_fmt(d['upr'])} · нал {_fmt(d['nal'])}"
                if w and abs(w["qty"]) >= 0.001:
                    note += (f"; ещё {_fmt(abs(w['qty']))} — это "
                             f"{', '.join(w['docs'])}, задача уже есть")
                if g and abs(g["qty"]) >= 0.001:
                    note += (f"; ещё {_fmt(abs(g['qty']))} — "
                             f"{', '.join(g['docs'])}")
                out.append({
                    "key": f"{org}|stock|{d['key']}",
                    "organization": org, "kind": "stock", "side": "tax",
                    "doc_date": today,
                    "doc_number": note,
                    "party": d["item"], "qty": rest, "amount": 0,
                    "is_task": True,
                })
        if org in pay_orgs:
            res = payment_diffs(db, org, since)
            age_ok = lambda d: (today - d).days >= (cfg.grace_days or 0)
            manual = parse_party_aliases(party_aliases_text(cfg))
            for u, n in _party_mismatch(db, org, res["pairs"], manual):
                num = _doc_number(n["doc"])
                out.append({
                    "key": f"{org}|payparty|{n['date'].isoformat()}|{num}|{n['amount']:.2f}",
                    "organization": org, "kind": "payparty", "side": "tax",
                    "doc_date": n["date"], "doc_number": num,
                    "party": f"{n['party']} → {u['party']}", "qty": 0,
                    "amount": round(n["amount"], 2), "is_task": age_ok(n["date"]),
                })
            other = _other_inflows(db, org, since - timedelta(days=PAYMENT_DAYS))
            res["only_upr"], wrong = _wrong_operation(res["only_upr"], other)
            for u, n in wrong:
                num = _doc_number(n["doc"])
                how = n["content"] or "другой операцией"
                out.append({
                    "key": f"{org}|payop|{n['date'].isoformat()}|{num}|{n['amount']:.2f}",
                    "organization": org, "kind": "payop", "side": "tax",
                    "doc_date": n["date"], "doc_number": num,
                    "party": f"«{how}», счёт {n['account']}, {n['party'] or '—'} → {u['party']}",
                    "qty": 0, "amount": round(n["amount"], 2), "is_task": age_ok(n["date"]),
                })
            for q in qr_missing(db, org):
                out.append({
                    "key": f"{org}|qr|{q['txn_id']}",
                    "organization": org, "kind": "qr", "side": "bank",
                    "doc_date": q["date"], "doc_number": f"{q['paid_at']:%H:%M}",
                    "party": q["party"] or "QR", "qty": 0,
                    "amount": round(q["amount"], 2), "is_task": age_ok(q["date"]),
                })
            # Та же проверка для налоговой: QR пришёл на счёт, а поступления
            # в налоговой нет. Как и для управленки — за весь загруженный
            # отчёт банка, без «Контроль с»: деньги на счёте есть, значит, в
            # налоговой их тоже должно быть видно, когда бы они ни пришли.
            if has_nal_ledger(db, org):
                for q in qr_missing(db, org, "nal"):
                    out.append({
                        "key": f"{org}|qrtax|{q['txn_id']}",
                        "organization": org, "kind": "qrtax", "side": "tax",
                        "doc_date": q["date"], "doc_number": f"{q['paid_at']:%H:%M}",
                        "party": q["party"] or "QR", "qty": 0,
                        "amount": round(q["amount"], 2), "is_task": age_ok(q["date"]),
                    })
            # Выписка банка: операция по счёту, которой нет в базе.
            for side, base in (("upr", "upr"), ("tax", "nal")):
                if base == "nal" and not has_nal_ledger(db, org):
                    continue
                rest, fees = bank_missing(db, org, base)
                for t in rest:
                    amount = float(t.amount_in or 0) or -float(t.amount_out or 0)
                    purpose = (t.purpose or "").strip()
                    out.append({
                        "key": f"{org}|bank|{side}|{t.key}",
                        "organization": org, "kind": "bank", "side": side,
                        "doc_date": t.date, "doc_number": t.doc or "",
                        "party": (t.party or "—") + (f" — {purpose[:120]}" if purpose else ""),
                        "qty": 0, "amount": round(amount, 2), "is_task": age_ok(t.date),
                    })
                for month, rows in fees.items():
                    total = sum(float(t.amount_out or 0) for t in rows)
                    last = max(t.date for t in rows)
                    out.append({
                        "key": f"{org}|bankfee|{side}|{month}",
                        "organization": org, "kind": "bankfee", "side": side,
                        "doc_date": last, "doc_number": f"{month[5:]}.{month[:4]}",
                        "party": "Комиссии банка", "qty": len(rows),
                        "amount": round(-total, 2), "is_task": age_ok(last),
                    })
            if org == OSH_KEEPER:
                for x in osh_transfers_missing(db, since):
                    items = ", ".join(f"{_short_item(k)} ×{_fmt(v)}" for k, v in x["items"].items())
                    num = _doc_number(x["doc"])
                    out.append({
                        "key": f"{org}|osh|{x['date'].isoformat()}|{num}",
                        "organization": org, "kind": "osh", "side": "upr",
                        "doc_date": x["date"], "doc_number": num,
                        "party": f"{x['party']}: {items}",
                        "qty": round(sum(x["items"].values()), 3),
                        "amount": round(x["amount"], 2), "is_task": age_ok(x["date"]),
                    })
            legal, retail = _split_retail(res)
            out += _retail_months(org, retail, today)
            for side, rows in (("upr", legal["upr"]), ("tax", legal["tax"])):
                repeats: dict[str, int] = defaultdict(int)
                for r in sorted(rows, key=lambda x: (x["date"], x["doc"])):
                    base = "|".join([org, "payment", side, r["date"].isoformat(),
                                     r["party"], f'{r["amount"]:.2f}'])
                    repeats[base] += 1
                    key = base if repeats[base] == 1 else f"{base}#{repeats[base]}"
                    age = (today - r["date"]).days
                    out.append({
                        "key": key, "organization": org, "kind": "payment",
                        "side": side, "doc_date": r["date"],
                        "doc_number": _doc_number(r["doc"]),
                        "party": r["party"], "qty": 0,
                        "amount": round(r["amount"], 2),
                        "is_task": age >= (cfg.grace_days or 0),
                    })
    # Дубли точек SalesDoc — задача тому, кто ведёт справочник покупателей
    # (управленка): объединить карточки в SalesDoc и 1С.
    from .client_dups import nogps_events, task_events
    out += task_events(db, today)
    out += nogps_events(db, today, since)
    return out


# Налоги проверяются в налоговой базе: по ней сдаются декларации и по ней же
# платятся налоги. Управленка налоги не ведёт (начисляет, но оплат в ней
# нет), её цифры были бы шумом.
TAX_PREFIXES = ("34", "353")
# Таможня (3485) платится при ввозе и сверяется по ГТД, а не сроками.
TAX_SKIP = ("3485",)
# Подоходный налог и соцфонд идут вместе с зарплатой, а не с выручки.
PAYROLL_TAXES = ("3420", "353")
# Налог за месяц платится до 20-го следующего; ещё 5 дней на разнос выписки.
TAX_DUE_DAY = 25
# Налог с выручки ниже 0,5% — значит, он не начислен: единый налог 2%, НДС
# 12%, налог с продаж 1%. Начисленные копейки (пеня по ручной операции) за
# начисление не считаются.
TAX_MIN_RATE = 0.005
TAX_MIN_REVENUE = 10000.0
# Недоплата меньше 100 сом — округления при разносе, а не долг.
TAX_MIN_DEBT = 100.0
REVENUE_ACCOUNT = "6110"
DIVIDEND_ACCOUNT = "3540"
# Насколько назад смотреть налоги: декларации за год ещё можно поправить.
TAX_LOOKBACK_MONTHS = 12
# Названия, когда журнал их не несёт (в налоговой Хайджина колонки названий
# нет). 3480 у разных фирм — разное (налог с продаж, единый налог), поэтому
# нейтрально.
TAX_NAMES = {
    "3410": "налог на прибыль / единый налог", "3411": "единый налог",
    "3420": "подоходный налог", "3430": "НДС", "3480": "налог с выручки",
    "3483": "налог с выручки", "3490": "прочие налоги",
    "3531": "соцфонд", "3532": "соцфонд", "3533": "соцфонд", "3534": "ГНПФ",
}


def _is_tax(acc: str | None) -> bool:
    return bool(acc) and acc.startswith(TAX_PREFIXES) and acc not in TAX_SKIP


def _month_start(d: date, shift: int = 0) -> date:
    y, m = divmod(d.year * 12 + d.month - 1 + shift, 12)
    return date(y, m + 1, 1)


def _tax_name(acc: str, names: dict) -> str:
    name = (names.get(acc) or TAX_NAMES.get(acc) or "налог").strip()
    return f"{name[:1].upper()}{name[1:]} ({acc})"


def tax_events(db: Session, org: str, today: date) -> list[dict]:
    """Налоги в налоговой базе: начислены ли и уплачены ли в срок.

    Три вещи, которых документная сверка не видит:
    * начисленный налог не уплачен к 25-му следующего месяца — по каждому
      счёту налога; уплаченное гасит самые ранние начисления;
    * налог с выручки не начислен — месяц с выручкой, где на счетах налогов
      (кроме налогов с зарплаты) почти ничего не начислено;
    * зарплата не начислена — месяц без начисления, хотя в предыдущих оно
      было: вместе с ней не начислены подоходный налог и соцфонд;
    * дивиденды выплачены без начисления — нет решения учредителей и налога
      с дивидендов."""
    E = models.LedgerEntry
    start = _month_start(today, -TAX_LOOKBACK_MONTHS)
    q = base_scope(db.query(
        E.date, E.doc, E.debit_account, E.debit_name, E.credit_account,
        E.credit_name, E.amount).filter(E.organization == org, or_(
            E.debit_account.like("34%"), E.credit_account.like("34%"),
            E.debit_account.like("353%"), E.credit_account.like("353%"),
            E.debit_account == REVENUE_ACCOUNT,
            E.credit_account == REVENUE_ACCOUNT,
            E.debit_account == SALARY_ACCOUNT,
            E.credit_account == SALARY_ACCOUNT,
            E.debit_account == DIVIDEND_ACCOUNT,
            E.credit_account == DIVIDEND_ACCOUNT)), "nal")
    names: dict = {}
    accrued: dict = defaultdict(list)     # счёт → [(дата, сумма)]
    paid: dict = defaultdict(float)
    revenue: dict = defaultdict(float)    # месяц → выручка
    sales_tax: dict = defaultdict(float)  # месяц → налог с выручки
    payroll: dict = defaultdict(float)    # месяц → начислено зарплаты
    div_out = div_in = 0.0
    div_since = None
    for d, doc, da, dn, ka, kn, amount in q.all():
        a = float(amount or 0)
        if da == ka or not a:
            continue
        month = d.replace(day=1)
        # Закрытие месяца переносит выручку на финансовый результат — это
        # не продажа и не возврат.
        closing = (doc or "").startswith("Закрытие месяца")
        if _is_tax(ka):
            names.setdefault(ka, kn)
            accrued[ka].append((d, a))
            if not ka.startswith(PAYROLL_TAXES):
                sales_tax[month] += a
        if _is_tax(da):
            names.setdefault(da, dn)
            paid[da] += a
        if not closing:
            if ka == REVENUE_ACCOUNT:
                revenue[month] += a
            if da == REVENUE_ACCOUNT:
                revenue[month] -= a
        if ka == SALARY_ACCOUNT:
            payroll[month] += a
        if da == DIVIDEND_ACCOUNT:
            div_out += a
            div_since = min(div_since or d, d)
        if ka == DIVIDEND_ACCOUNT:
            div_in += a
    out: list[dict] = []

    # 1. Начислено, но не уплачено в срок.
    for acc, rows in accrued.items():
        left = paid.get(acc, 0.0)
        late: dict = defaultdict(float)
        for d, a in sorted(rows):
            covered = min(a, left)
            left -= covered
            rest = a - covered
            due = _month_start(d, 1).replace(day=TAX_DUE_DAY)
            if rest > 0.5 and due <= today:
                late[d.replace(day=1)] += rest
        total = sum(late.values())
        if total < TAX_MIN_DEBT:
            continue
        first, last = min(late), max(late)
        period = (f"{first:%m.%y}" if first == last
                  else f"{first:%m.%y}–{last:%m.%y}")
        out.append({
            "key": f"{org}|tax|unpaid|{acc}",
            "organization": org, "kind": "tax", "side": "tax",
            "doc_date": first,
            "doc_number": f"не уплачен за {period}",
            "party": _tax_name(acc, names), "qty": 0,
            "amount": round(total, 2), "is_task": True,
        })

    # 2. Налог с выручки не начислен. Месяц проверяется, когда прошёл срок
    # декларации — 25-е следующего месяца.
    for month, rev in sorted(revenue.items()):
        if month < start or rev < TAX_MIN_REVENUE:
            continue
        if _month_start(month, 1).replace(day=TAX_DUE_DAY) > today:
            continue
        got = sales_tax.get(month, 0.0)
        if got >= rev * TAX_MIN_RATE:
            continue
        out.append({
            "key": f"{org}|tax|accrual|{month:%Y-%m}",
            "organization": org, "kind": "tax", "side": "tax",
            "doc_date": month,
            "doc_number": (f"за {month:%m.%y} не начислен: выручка "
                           f"{_fmt(round(rev))}, начислено {_fmt(round(got))}"),
            "party": "Налог с выручки", "qty": 0,
            "amount": round(rev, 2), "is_task": True,
        })

    # 3. Зарплата не начислена за месяц, хотя в одном из трёх предыдущих
    # начислялась: с ней не начислены подоходный налог и соцфонд. Месяц
    # проверяется с 10-го следующего — закрытие месяца по зарплате делают в
    # начале следующего.
    if payroll:
        first_pay = min(m for m, v in payroll.items() if v > 0.5)
        month = max(first_pay, start)
        while _month_start(month, 1).replace(day=10) <= today:
            before = [payroll.get(_month_start(month, -k), 0.0) for k in (1, 2, 3)]
            if payroll.get(month, 0.0) < 0.5 and any(v > 0.5 for v in before):
                out.append({
                    "key": f"{org}|tax|payroll|{month:%Y-%m}",
                    "organization": org, "kind": "tax", "side": "tax",
                    "doc_date": month,
                    "doc_number": f"за {month:%m.%y} не начислена зарплата",
                    "party": "Подоходный налог и соцфонд", "qty": 0,
                    "amount": 0, "is_task": True,
                })
            month = _month_start(month, 1)

    # 4. Дивиденды выплачены без начисления.
    excess = div_out - div_in
    if excess >= 1:
        out.append({
            "key": f"{org}|tax|dividends",
            "organization": org, "kind": "tax", "side": "tax",
            "doc_date": div_since,
            "doc_number": "дивиденды выплачены без начисления",
            "party": f"Дивиденды ({DIVIDEND_ACCOUNT})", "qty": 0,
            "amount": round(excess, 2), "is_task": True,
        })
    return out


def staff_orgs(cfg: "models.TaskBotSettings") -> set[str]:
    """Фирмы, где проверяются зарплата и подотчёт. Пусто (NULL) — все: так
    проверка работает и там, где настройку ещё ни разу не сохраняли."""
    if cfg.staff_orgs is None:
        return set(models.ORGS)
    return split_orgs(cfg.staff_orgs)


def _accountable_number(g: dict) -> str:
    """«с 26.10.25» — весь остаток просрочен; иначе ещё и сколько из него
    старше срока: «с 26.10.25, из них 67 374 дольше 7 дн.»."""
    since = f"с {g['since']:%d.%m.%y}"
    if g["amount"] - g["overdue"] < 1:
        return since
    part = f"{g['overdue']:,.0f}".replace(",", " ")
    return f"{since}, из них {part} дольше {ACCOUNTABLE_DAYS} дн."


def _staff_events(db: Session, org: str, today: date) -> list[dict]:
    """Зарплата и подотчёт — сроки внутри каждой базы, а не сверка двух.

    Раньше они считались внутри «Оплат» и только при загруженном налоговом
    журнале: у Blue Carbon оплаты не сверяются (налоговая почти пустая), и
    подотчёт там не проверялся вовсе. Теперь каждая база проверяется сама по
    себе — управленка, когда есть управленка, налоговая — когда налоговая."""
    out: list[dict] = []
    for base, side, present in (("upr", "upr", has_upr_ledger),
                                ("nal", "tax", has_nal_ledger)):
        if not present(db, org):
            continue
        for g in salary_gaps(db, org, base, today):
            out.append({
                "key": f"{org}|salary|{side}|{g['employee']}",
                "organization": org, "kind": "salary", "side": side,
                "doc_date": g["since"], "doc_number": f"с {g['since']:%d.%m.%y}",
                "party": g["employee"], "qty": 0,
                "amount": g["amount"], "is_task": True,
            })
        for g in accountable_overdue(db, org, base, today):
            out.append({
                "key": f"{org}|accountable|{side}|{g['person']}",
                "organization": org, "kind": "accountable", "side": side,
                "doc_date": g["since"], "doc_number": _accountable_number(g),
                "party": g["person"], "qty": 0,
                "amount": g["amount"], "is_task": True,
            })
    return out


def _split_retail(res: dict) -> tuple[dict, dict]:
    """Непарные оплаты — на юрлиц и розницу.

    Оплаты юрлиц сверяются день в день, каждая. Розница (точки, рынок; в
    налоговой — «ККМ») идёт в налоговую через ККМ пачкой в конце месяца:
    задача по каждой точке на 874 сом — шум, а не контроль."""
    from ..routers.tax import _is_legal

    legal = {"upr": [], "tax": []}
    retail = {"upr": [], "tax": []}
    for side, rows in (("upr", res["only_upr"]), ("tax", res["only_nal"])):
        for r in rows:
            (legal if _is_legal(r["party"]) else retail)[side].append(r)
    return legal, retail


def _retail_months(org: str, retail: dict, today: date) -> list[dict]:
    """Непарная розница — одной строкой за месяц: сколько оплат точек в
    управленке не нашли пары в налоговой и наоборот, на какую сумму.

    Пачки ККМ кладут в налоговую одной суммой за несколько точек и дней,
    поэтому сравниваем итог месяца, а не оплаты поштучно: сошлись суммы —
    всё проведено, как бы ни разбили. Срок — тот же, что у ККМ за месяц
    (10-й рабочий день следующего месяца); до него это не задача."""
    from ..routers.tax import _MONTHS, kkm_deadline

    months: dict = defaultdict(lambda: {"upr": [], "tax": []})
    for side in ("upr", "tax"):
        for r in retail[side]:
            months[(r["date"].year, r["date"].month)][side].append(r)
    out = []
    for (y, m), g in sorted(months.items()):
        su = sum(r["amount"] for r in g["upr"])
        sn = sum(r["amount"] for r in g["tax"])
        n = len(g["upr"]) + len(g["tax"])
        if abs(su - sn) < AMOUNT_TOLERANCE * n:
            continue
        deadline = kkm_deadline(y, m)
        out.append({
            "key": f"{org}|kkmpay|{y}-{m:02d}",
            "organization": org, "kind": "kkmpay",
            "side": "upr" if su > sn else "tax",
            "doc_date": deadline,
            "doc_number": f"{_MONTHS[m - 1]} {y}",
            "party": (f"без пары: в управленке {len(g['upr'])} опл. на "
                      f"{_fmt(round(su))} сом, в налоговой {len(g['tax'])} "
                      f"на {_fmt(round(sn))} сом"),
            "qty": len(g["upr"]) - len(g["tax"]),
            "amount": round(su - sn, 2),
            "is_task": today > deadline,
        })
    return out


def split_orgs(value: str | None) -> set[str]:
    return {o.strip() for o in (value or "").split(",") if o.strip() in models.ORGS}


def upr_in_orgs(cfg: "models.TaskBotSettings") -> set[str]:
    """Фирмы, где входящие оплаты управленки ведёт отдельный человек.
    Пусто (NULL) — все: так настройка работает и до первого сохранения."""
    if cfg.upr_in_orgs is None:
        return set(models.ORGS)
    return split_orgs(cfg.upr_in_orgs)


def _short_item(name: str) -> str:
    """«Подгузники ONE размер XL» → «ONE XL»: в задаче важны модель и размер."""
    return re.sub(r"^(детские\s+)?подгузники\s+|размер\s+", "", (name or "").strip(),
                  flags=re.IGNORECASE).strip()


def _fmt(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ") if abs(x - round(x)) < 0.001 else f"{x:,.2f}".replace(",", " ")

