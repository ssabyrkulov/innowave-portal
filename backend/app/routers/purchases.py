"""Поступления товаров (закупки у поставщиков) — файл ВыгрузкаПост.

Построчный формат 1С: Дата, Номер, Контрагент, Склад, Номенклатура,
Количество, Цена, Сумма, Валюта, СуммаДокумента, СчетУчета, Единица.
Цена и итог документа — в валюте закупки (импорт обычно в USD), сумма строки
приходит уже в сомах. Открывает кредиторку, себестоимость и товарный баланс.
"""

from collections import defaultdict
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from .. import models, onec
from ..database import get_db
from ..deps import get_current_user
from .ledger import base_scope
from .returns import returns_without_lines

router = APIRouter(prefix="/purchases", tags=["purchases"])

HEADERS = {
    "Дата": "date",
    "Номер": "doc_number",
    "КонтрагентНаименование": "supplier",
    "Контрагент": "supplier",
    "КонтрагентGUID": "supplier_guid",
    "СкладНаименование": "warehouse",
    "Склад": "warehouse",
    "НоменклатураНаименование": "product",
    "Номенклатура": "product",
    "НоменклатураGUID": "product_guid",
    "ЕдИзм": "unit",
    "Валюта": "currency",
    "Количество": "qty",
    "Цена": "price",
    "Сумма": "amount_kgs",
    "ВалютаДокументаНаименование": "currency",
    "СуммаДокумента": "doc_total",
    "СчетУчета": "account",
    "НоменклатураЕдиницаИзмеренияНаименование": "unit",
    "ДокументGUID": "doc_guid",
    # Непроведённые и помеченные на удаление — не операции.
    **onec.header_map(),
}


def import_purchases_workbook(db: Session, content: bytes, filename: str,
                              user_id: int, org: str = models.DEFAULT_ORG) -> dict:
    """Импорт закупок. Файл выгружается за всю историю, поэтому загрузка
    заменяет данные организации целиком; сначала разбор, потом замена —
    битый файл не может стереть данные."""
    from ..services import xlsx  # читалка с починкой архива 1С ред. 1.7
    from .tax import _day, _num

    org = models.normalize_org(org)
    wb = xlsx.load_workbook(content)
    ws = wb[wb.sheetnames[0]]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]

    header_idx, col = None, {}
    for i, row in enumerate(rows[:10]):
        names = {str(c).strip(): j for j, c in enumerate(row) if c}
        # Имена колонок различаются в старом и новом формате выгрузок —
        # ищем шапку по полям, а не по конкретным названиям.
        got = {HEADERS[k] for k in names if k in HEADERS}
        if {"supplier", "product", "date"} <= got:
            header_idx = i
            col = {HEADERS[k]: j for k, j in names.items() if k in HEADERS}
            break
    if header_idx is None:
        raise HTTPException(status_code=400,
                            detail="Не найдены колонки поступлений товаров")

    def cell(row, key):
        j = col.get(key)
        return row[j] if j is not None and j < len(row) else None

    parsed: list[models.Purchase] = []
    not_posted = 0
    for row in rows[header_idx + 1:]:
        if onec.skip_reason({k: cell(row, k) for k in ("_posted", "_deleted")}):
            not_posted += 1
            continue
        d = _day(cell(row, "date"))
        amount = _num(cell(row, "amount_kgs"))
        supplier = str(cell(row, "supplier") or "").strip()
        if d is None or amount is None or not supplier:
            continue
        parsed.append(models.Purchase(
            organization=org,
            date=d,
            supplier=supplier,
            supplier_guid=(str(cell(row, "supplier_guid") or "").strip().lower()
                           or None),
            warehouse=str(cell(row, "warehouse") or "").strip() or None,
            product=str(cell(row, "product") or "").strip() or None,
            product_guid=(str(cell(row, "product_guid") or "").strip().lower()
                          or None),
            qty=_num(cell(row, "qty")),
            price=_num(cell(row, "price")),
            amount_kgs=amount,
            currency=str(cell(row, "currency") or "KGS").strip() or "KGS",
            doc_number=str(cell(row, "doc_number") or "").strip() or None,
            doc_total=_num(cell(row, "doc_total")),
            unit=str(cell(row, "unit") or "").strip() or None,
            account=str(cell(row, "account") or "").strip() or None,
            doc_guid=str(cell(row, "doc_guid") or "").strip() or None,
        ))
    if not parsed:
        raise HTTPException(status_code=400,
                            detail="В файле поступлений не нашлось ни одной строки")

    db.query(models.Purchase).filter(
        models.Purchase.organization == org).delete(synchronize_session=False)
    db.bulk_save_objects(parsed)
    db.add(models.ImportLog(
        filename=f"[закупки:{org}] {filename}",
        user_id=user_id, added=len(parsed), skipped=0, errors_count=0,
    ))
    db.commit()
    return {"added": len(parsed), "skipped_not_posted": not_posted}


import re


# Латинские буквы, неотличимые на вид от кириллических. В названиях они
# попадаются вперемешку: «Шампунь SPLASH для волос c кондиционером» написан
# с ЛАТИНСКОЙ «c», а в налоговой базе тот же товар — с кириллической. На
# глаз одно и то же, для сравнения строк — разные товары.
_ОДНОЛИКИЕ = str.maketrans("acepxykmtbh", "асерхукмтвн")


def _norm_product(s: str | None) -> str:
    """Ключ сопоставления номенклатуры между контурами и документами.

    Названия пишутся по-разному: закупка «Подгузники StarKid размер L*4»,
    продажа «Детские подгузники StarKid размер L», а в налоговой базе тот же
    шампунь называется без марки — «Шампунь для жирных волос» против
    «Шампунь SPLASH для жирных волос». Убираем фасовку «*N», слова, которые
    есть только в одном контуре, пунктуацию, регистр и разнобой латиницы с
    кириллицей — остальное должно совпасть."""
    s = (s or "").lower().replace("ё", "е")
    s = re.sub(r"\*\s*\d+", " ", s)
    # Марку убираем ДО замены однолики́х: после неё «splash» превратится в
    # «sрlаsн» с кириллическими буквами и по имени уже не найдётся.
    s = re.sub(r"\b(детские|splash|сплэш|сплеш)\b", " ", s)
    s = s.translate(_ОДНОЛИКИЕ)
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Порядок как в голове у владельца, а не по алфавиту или объёму:
# подгузники ONE (обычные, затем mini), StarKid, туалетная бумага,
# салфетки, Splash, остальное.
def _norm_product_exact(s: str | None) -> str:
    """То же, что _norm_product, но фасовка «*N» сохраняется.

    Нужен ровно там, где «*4» и «*6» — разные позиции справочника, а не
    разное написание одной. StarKid так и живёт: карточку с фасовкой по 4
    закрыли в феврале, с июня закупают по 6. Общая нормализация склеивает
    их в одно имя намеренно — она задумывалась как мост между контурами,
    где фасовку пишут как попало. Для поиска GUID по названию такая склейка
    губительна: остаток из снапшота уезжает на чужую карточку."""
    s = (s or "").lower().replace("ё", "е")
    s = re.sub(r"\b(детские|splash|сплэш|сплеш)\b", " ", s)
    s = s.translate(_ОДНОЛИКИЕ)
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _group_of(name: str) -> int:
    s = (name or "").lower()
    one = "one" in s
    if "подгуз" in s and one:
        return 1 if "mini" not in s and "мини" not in s else 2
    if "подгуз" in s and "starkid" in s:
        return 3
    if "бумаг" in s and one:
        return 4
    # Салфетки и бумажные полотенца — одна группа: это один вид товара.
    if ("салфет" in s or "полотенц" in s) and one:
        return 5
    if "splash" in s or "сплэш" in s or "сплеш" in s:
        return 6
    return 7


# Внутри группы — по размеру, а не по алфавиту: NB, S, M, L, XL, XXL.
# Границы слова обязательны, иначе «L» находится внутри «XL», а «S» —
# внутри «StarKid».
_SIZE_RANK = {"nb": 0, "s": 1, "m": 2, "l": 3, "xl": 4, "xxl": 5}


def _size_of(name: str) -> int:
    s = (name or "").lower()
    for tok in ("xxl", "xl", "nb", "s", "m", "l"):  # от длинных к коротким
        if re.search(rf"\b{tok}\b", s):
            return _SIZE_RANK[tok]
    return 99  # без размера — после размерных


def _product_keys(db: Session):
    """Возвращает функцию «(название, GUID) → ключ товара» и каноничные имена.

    Ключ выбирается по убыванию надёжности:
      1. GUID из самой выгрузки — точное совпадение, как его понимает 1С;
      2. GUID, найденный в справочнике по названию — мост для строк,
         загруженных до того, как портал начал читать НоменклатураGUID;
      3. нормализованное название — как было раньше, когда больше не на что
         опереться (справочник не загружен, позиции в нём нет).

    Смешивать эти три уровня в одном отчёте безопасно именно потому, что мост
    приводит их к одному значению: строка с GUID и строка без него сходятся,
    если справочник знает такое имя."""
    # Два индекса имён. Точный сохраняет фасовку «*N», общий — нет.
    # Снапшот остатков приходит матрицей по складам и GUID не несёт вовсе,
    # так что позицию в нём приходится узнавать по названию. Пока индекс был
    # один, общий, «StarKid размер M*4» и «M*6» сходились в одно имя, и
    # остаток с новой карточки садился на старую: в сверке появлялась Δ там,
    # где обе стороны на самом деле совпадают.
    by_exact: dict[str, str] = {}
    by_name: dict[str, str] = {}
    canon: dict[str, str] = {}
    info: dict[str, dict] = {}
    for p in db.query(models.Product.guid, models.Product.name,
                      models.Product.name_full, models.Product.is_group,
                      models.Product.is_service,
                      models.Product.group_name).all():
        if p.is_group:
            continue  # папка справочника, в движениях не встречается
        canon[p.guid] = p.name or p.name_full or ""
        info[p.guid] = {"service": bool(p.is_service), "group": p.group_name}
        for candidate in (p.name, p.name_full):
            if candidate:
                by_exact.setdefault(_norm_product_exact(candidate), p.guid)
                by_name.setdefault(_norm_product(candidate), p.guid)

    if not by_name:
        # Справочник не загружен — ключом остаётся название, как было всегда.
        # Иначе получилось бы хуже, чем раньше: строка с GUID и строка без
        # него — а часть выгрузок его не отдаёт и часть истории загружена до
        # того, как портал начал его читать, — разъехались бы в две позиции
        # там, где нормализация имени их успешно склеивала. Моста, который
        # сводит их обратно, без справочника нет.
        return (lambda product, guid=None: _norm_product(product)), canon, info

    def key_of(product: str | None, guid: str | None = None) -> str:
        g = (guid or "").strip().lower()
        # GUID становится ключом, только если справочник его знает. Незнакомый
        # GUID пришлось бы держать ключом самому по себе, а строки без GUID
        # свести к нему нечем — и одна позиция разъезжается на две: движения
        # свежей выгрузки отдельно, вся прежняя история отдельно. Мост через
        # справочник — единственное, что удерживает вместе выгрузки разной
        # свежести, и без него имя надёжнее ключа, которого никто не знает.
        if g and g not in canon:
            g = ""
        if not g:
            # Сначала точное имя с фасовкой, и только потом общее. Порядок
            # решает: обратный склеил бы разные карточки одной марки.
            g = (by_exact.get(_norm_product_exact(product))
                 or by_name.get(_norm_product(product), ""))
        return g or _norm_product(product)

    return key_of, canon, info


def _regrade_moves(db: Session, org: str, until: date | None = None,
                   since: date | None = None) -> list[dict]:
    """Ручные операции 1С по товарным счетам (16xx) — пересорт и прочие
    корректировки штук мимо документов.

    Пересорт в 1С делают «Операцией, введённой вручную»: Дт 1610 один размер,
    Кт 1610 другой. Документных выгрузок у неё нет, поэтому расчёт по
    документам её не видел, и после пересорта ONE (01.11: L −700, XL −350 →
    S +1 050) строки разошлись с отчётом 1С ровно на эти числа. Источник —
    журнал проводок управленки: там у операции есть и товар, и количество.

    Возвращает движения со знаком: дебет товарного счёта — приход (+),
    кредит — расход (−). Операция внутри одного счёта даёт пару строк, и по
    фирме в сумме они гасятся — меняется только раскладка по позициям."""
    L = models.LedgerEntry
    q = base_scope(models.org_scope(db.query(L), L, org), "upr").filter(
        or_(L.doc.like("Операция%"), L.doc.like("операция%")),
        or_(L.debit_account.like("16%"), L.credit_account.like("16%")))
    if until is not None:
        q = q.filter(L.date <= until)
    if since is not None:
        q = q.filter(L.date >= since)
    out: list[dict] = []
    for r in q.all():
        for acc, sub, wh, qty, sign in (
                (r.debit_account, r.debit_sub, r.debit_sub2, r.debit_qty, 1),
                (r.credit_account, r.credit_sub, r.credit_sub2, r.credit_qty, -1)):
            if not (acc or "").startswith("16") or not sub or not qty:
                continue
            out.append({"date": r.date, "doc": r.doc, "product": sub,
                        "warehouse": wh, "delta": sign * float(qty)})
    return out


def _stock_qty(e: dict) -> float:
    """Расчётный остаток позиции: одна формула на все карточки."""
    return (e["purchased"] + e["received"] - e["sold"] + e["returned"]
            - e["written_off"] + e.get("regraded", 0.0))


def _calc_stock(db: Session, org: str, until: date | None = None,
                key_of=None) -> dict[str, dict]:
    """Расчётные остатки по нормализованной номенклатуре — «как должно быть».

    Считается по фирме ЦЕЛИКОМ, по всем складам сразу: перемещения между
    складами внутри фирмы взаимно сокращаются и на итог не влияют. Разрез по
    отдельному складу потребовал бы склада во всех движениях, а возвраты
    покупателей приходят без него.

    until — считать остаток НА ДАТУ, отбросив более поздние движения. Нужно
    для честной сверки со снапшотом: в выгрузках встречаются документы,
    датированные завтрашним днём, и без отсечки они выглядят расхождением."""
    def scope(q, model):
        q = models.org_scope(q, model, org)
        if until is not None:
            q = q.filter(model.date <= until)
        return q

    agg: dict[str, dict] = {}

    if key_of is None:
        key_of, _, _ = _product_keys(db)

    def entry(product, guid=None):
        key = key_of(product, guid)
        e = agg.get(key)
        if e is None:
            e = agg[key] = {"name": product or "(без названия)",
                            "purchased": 0.0, "sold": 0.0, "returned": 0.0,
                            "written_off": 0.0, "received": 0.0,
                            "regraded": 0.0, "has_purchase": False}
        return e

    for p in scope(db.query(models.Purchase), models.Purchase).all():
        e = entry(p.product, p.product_guid)
        e["purchased"] += float(p.qty or 0)
        e["has_purchase"] = True
        e["name"] = p.product or e["name"]  # имя из закупки — каноничное
    for s in scope(db.query(models.Sale), models.Sale).all():
        entry(s.product, s.product_guid)["sold"] += float(s.qty or 0)
    for r in scope(db.query(models.ReturnLine), models.ReturnLine).all():
        entry(r.product, r.product_guid)["returned"] += float(r.qty or 0)
    for w in scope(db.query(models.WriteOff), models.WriteOff).all():
        entry(w.product, w.product_guid)["written_off"] += float(w.qty or 0)
    # Оприходование — приход без поставщика: излишки инвентаризации, возврат
    # из эксплуатации. Держим отдельно от закупки: смешать значило бы
    # спрятать в «поступило» то, что закупкой не является.
    for r in scope(db.query(models.StockReceipt), models.StockReceipt).all():
        entry(r.product, r.product_guid)["received"] += float(r.qty or 0)
    # Пересорт — ручные операции по товарным счетам из журнала проводок.
    for m in _regrade_moves(db, org, until=until):
        entry(m["product"])["regraded"] += m["delta"]
    return agg


@router.get("/stock-calc")
def stock_calc(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    org: str = "all",
):
    """Расчётные остатки: поступило + оприходовано − продано + возвраты − списано
    ± пересорт.

    Списания теперь выгружаются (ВыгрузкаСпис) и вычитаются наравне с
    продажами — раньше их приходилось считать невидимой погрешностью, и
    расчёт был заведомо верхней оценкой. Пересорт берётся из ручных операций
    журнала проводок (отдельной выгрузки у него нет). Инвентаризации всё ещё
    не выгружаются, так что расхождение с фактическими остатками теперь
    показывает именно их. Продажи Innowave выгружаются документами без
    товарных строк — расчёт работает там, где продажи построчные."""
    # Ключ товара считаем один раз и отдаём обеим сторонам сверки: если
    # движения склеены по GUID, а снапшот 1С по названию, строки разъедутся
    # и расхождение окажется выдуманным.
    key_of, canon, pinfo = _product_keys(db)
    agg = _calc_stock(db, org, key_of=key_of)

    # Правая сторона сверки — отчёт 1С по остаткам (снапшот ВыгрузкаОст).
    # Слева наша математика из движений, справа то, что говорит учёт.
    onec: dict[str, dict] = {}
    onec_at = None
    for r in models.org_scope(db.query(models.StockBalance),
                              models.StockBalance, org).all():
        e = onec.setdefault(key_of(r.product, r.product_guid),
                            {"qty": 0.0, "amount": 0.0, "name": r.product})
        e["qty"] += float(r.qty or 0)
        e["amount"] += float(r.amount or 0)
        if onec_at is None or (r.updated_at and r.updated_at > onec_at):
            onec_at = r.updated_at

    # Δ против 1С считаем НА ДАТУ снапшота: движения позже него (в т.ч.
    # документы завтрашней датой) — не расхождение, а разные даты среза.
    cut = onec_at.date() if onec_at else None
    agg_at = _calc_stock(db, org, until=cut, key_of=key_of) if cut else agg

    qty_of = _stock_qty

    future_excluded = round(sum(qty_of(e) for e in agg.values())
                            - sum(qty_of(e) for e in agg_at.values()), 1) \
        if cut else 0.0

    rows = []
    # Услуга остатка иметь не может: «Доставка до клиента» в сверке склада —
    # строка, которая всегда будет расходиться и всегда безрезультатно.
    # Прячем, но не молча: сколько именно спрятано, карточка называет.
    services_hidden = 0
    # Итоги двух колонок считаются по РАЗНЫМ наборам строк, и это сбивает с
    # толку сильнее всего: Δ по каждой строке ноль, а «Итого» расходятся.
    # Позиция, которой нет в снапшоте, всё равно попадает в левый итог, а
    # позиция без движений — в правый. Считаем обе части отдельно, чтобы
    # карточка могла показать, из чего складывается разница, а не оставлять
    # человека гадать.
    only_calc = 0.0   # есть в движениях, нет в снапшоте 1С
    only_onec = 0.0   # есть в снапшоте, нет в движениях
    for key, e in agg.items():
        if pinfo.get(key, {}).get("service"):
            services_hidden += 1
            continue
        calc = qty_of(e)
        at = agg_at.get(key)
        calc_at = round(qty_of(at), 1) if at is not None else None
        o = onec.pop(key, None)
        if o is None and at is not None:
            only_calc += qty_of(at)
        rows.append({
            # Каноничное имя из справочника 1С, если товар в нём есть: иначе
            # строка называлась бы так, как её написали в первой попавшейся
            # выгрузке, и одна позиция звалась бы по-разному день ото дня.
            "product": canon.get(key) or e["name"],
            # Группа из справочника 1С — справочно, под названием. Порядок
            # строк по-прежнему задан вручную: он про то, как владелец
            # смотрит на товар, а не про то, как 1С его классифицировала.
            "group": pinfo.get(key, {}).get("group"),
            "purchased": round(e["purchased"], 1),
            "received": round(e["received"], 1),
            "sold": round(e["sold"], 1),
            "returned": round(e["returned"], 1),
            "written_off": round(e["written_off"], 1),
            "regraded": round(e["regraded"], 1),
            "onec_qty": round(o["qty"], 1) if o else None,
            "onec_amount": round(o["amount"], 2) if o else None,
            "diff_onec": (round(calc_at - o["qty"], 1)
                          if o and calc_at is not None else None),
            "calc_qty": round(calc, 1),
            # Продано то, чего не закупали (по имени) — почти всегда значит,
            # что имена не склеились; честно помечаем вместо тихого минуса.
            "unmatched": not e["has_purchase"] and e["sold"] > 0,
        })
    # Позиции, которые есть в отчёте 1С, но не встречались в движениях
    # (например, канцтовары до первой закупки в выгрузке) — тоже показываем:
    # «в учёте есть, в математике нет» — это находка, а не мусор.
    for okey, o in onec.items():
        if pinfo.get(okey, {}).get("service"):
            services_hidden += 1
            continue
        only_onec += o["qty"]
        rows.append({
            "product": canon.get(okey) or o["name"],
            "group": pinfo.get(okey, {}).get("group"), "purchased": 0, "received": 0, "sold": 0,
            "returned": 0, "written_off": 0, "regraded": 0, "calc_qty": None,
            "onec_qty": round(o["qty"], 1), "onec_amount": round(o["amount"], 2),
            "diff_onec": None, "unmatched": False,
        })
    rows.sort(key=lambda x: (_group_of(x["product"]),
                             _size_of(x["product"]),
                             x["product"] or ""))
    return {
        "org": (org or "all"),
        "has_onec": onec_at is not None,
        "onec_updated_at": onec_at.isoformat() if onec_at else None,
        # Сколько штук движений позже снапшота исключено из Δ — чтобы человек
        # видел, почему «расчётный остаток» и Δ могут не биться напрямую.
        "future_excluded_qty": future_excluded,
        # Возвраты, пришедшие документами без товарных строк: их товар в 1С
        # на склад вернулся, а в нашей математике нет — прямая причина
        # отрицательной Δ, и увидеть её больше негде.
        "returns_no_lines": returns_without_lines(db, org),
        # Услуги, убранные из сверки склада: молчать о них нельзя — иначе
        # непонятно, почему позиция из справочника в карточке не видна.
        "services_hidden": services_hidden,
        # Разбор разницы итогов. Тождество, которое должно сходиться:
        # Σрасчёт − Σ1С = движения после снапшота + Δ + только-в-расчёте
        #                 − только-в-1С.
        "only_calc_qty": round(only_calc, 1),
        "only_onec_qty": round(only_onec, 1),
        "rows": rows,
        "totals": {
            "purchased": round(sum(r["purchased"] for r in rows), 1),
            "received": round(sum(r["received"] for r in rows), 1),
            "sold": round(sum(r["sold"] for r in rows), 1),
            "returned": round(sum(r["returned"] for r in rows), 1),
            "written_off": round(sum(r["written_off"] for r in rows), 1),
            "regraded": round(sum(r["regraded"] for r in rows), 1),
            "calc_qty": round(sum(r["calc_qty"] or 0 for r in rows), 1),
            "onec_qty": round(sum(r["onec_qty"] or 0 for r in rows), 1),
            "onec_amount": round(sum(r["onec_amount"] or 0 for r in rows), 2),
            "diff_onec": round(sum(r["diff_onec"] or 0 for r in rows), 1),
        },
        "unmatched_count": sum(1 for r in rows if r["unmatched"]),
    }


@router.get("/stock-moves")
def stock_moves(
    product: str,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    org: str = "all",
    days: int = 30,
):
    """Движения по одному товару — из чего сложился его расчётный остаток.

    Сверка показывает расхождение, но не его причину. Чтобы понять, откуда
    взялась Δ, нужно смотреть сами документы: какой приход не пришёл, какое
    списание задвоилось, что прошло уже после снапшота 1С. Товар ищем по
    тому же нормализованному ключу, что и сверка, — иначе строка карточки и
    её раскрытие показывали бы разные вещи.

    days — окно в днях от сегодня. По умолчанию месяц: расхождения ищут по
    свежим документам, а полная история товара живёт в столбцах карточки."""
    key_of, _, _ = _product_keys(db)
    key = key_of(product)
    since = date.today() - timedelta(days=max(1, min(days, 3650)))

    moves: list[dict] = []

    def collect(model, kind, sign, party_attr):
        rows = models.org_scope(db.query(model), model, org).filter(
            model.date >= since).all()
        for r in rows:
            if key_of(r.product, r.product_guid) != key:
                continue
            qty = float(r.qty or 0)
            moves.append({
                "kind": kind,
                "date": r.date.isoformat(),
                "qty": round(qty, 1),
                "delta": round(sign * qty, 1),
                "doc": getattr(r, "doc_number", None),
                "party": getattr(r, party_attr, None) if party_attr else None,
                "warehouse": getattr(r, "warehouse", None),
            })

    collect(models.Purchase, "purchase", 1, "supplier")
    # У оприходования поставщика нет — вместо него основание документа.
    collect(models.StockReceipt, "receipt", 1, "basis")
    collect(models.Sale, "sale", -1, "client")
    # У возврата покупателя склада нет — 1С его в этой выгрузке не отдаёт.
    collect(models.ReturnLine, "return", 1, "client")
    # У списания вместо контрагента — субконто: видно, куда ушёл товар.
    collect(models.WriteOff, "writeoff", -1, "subconto")
    # Пересорт: ручная операция по товарному счёту. Количество со знаком —
    # одна операция у одного размера приход, у другого расход.
    for m in _regrade_moves(db, org, since=since):
        if key_of(m["product"]) != key:
            continue
        moves.append({
            "kind": "regrade",
            "date": m["date"].isoformat(),
            "qty": round(m["delta"], 1),
            "delta": round(m["delta"], 1),
            "doc": m["doc"],
            "party": None,
            "warehouse": m["warehouse"],
        })

    moves.sort(key=lambda m: (m["date"], m["kind"]), reverse=True)

    totals: dict[str, float] = defaultdict(float)
    for m in moves:
        totals[m["kind"]] += m["qty"]
    # Длинный хвост режем, но молча — нельзя: обрезанный список выглядит как
    # полный, и по нему считают выводы.
    LIMIT = 400
    return {
        "product": product,
        "since": since.isoformat(),
        "days": days,
        "moves": moves[:LIMIT],
        "shown": min(len(moves), LIMIT),
        "total_moves": len(moves),
        "totals": {k: round(v, 1) for k, v in totals.items()},
        "net": round(sum(m["delta"] for m in moves), 1),
    }


@router.get("/stock-compare")
def stock_compare(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    org: str = "all",
):
    """Остатки тремя путями рядом: расчёт из движений · факт 1С · SalesDoc.

    Это сверка «как должно быть ↔ как на самом деле» для товара. Расчёт —
    из загруженных движений (закупки − продажи + возвраты − списания), факт
    1С — из ВыгрузкаОст, SalesDoc — из зеркала остатков. Все три считаются по
    фирме целиком, по всем складам: перемещения внутри фирмы на итог не
    влияют.

    Знак расхождения — диагноз: расчёт больше факта — недостача или
    неучтённое списание; меньше — неоприходованный приход или пересорт."""
    key_of, canon, _ = _product_keys(db)
    calc = _calc_stock(db, org, key_of=key_of)

    # Факт 1С (снапшот ВыгрузкаОст). Пустая таблица — не «нулевые остатки»,
    # а «выгрузки ещё не было»: эти состояния различаем флагом has_onec.
    onec: dict[str, dict] = {}
    onec_names: dict[str, str] = {}
    # GUID номенклатуры из плоской выгрузки: по нему строка SalesDoc позже
    # склеится с этой же позицией через getProduct.code_1C — точнее, чем по
    # названию, которое в системах пишется по-разному.
    guid_to_key: dict[str, str] = {}
    for r in models.org_scope(db.query(models.StockBalance),
                              models.StockBalance, org).all():
        key = key_of(r.product, r.product_guid)
        e = onec.setdefault(key, {"qty": 0.0, "amount": 0.0})
        e["qty"] += float(r.qty or 0)
        e["amount"] += float(r.amount or 0)
        onec_names.setdefault(key, r.product)
        if r.product_guid:
            guid_to_key.setdefault(r.product_guid.lower(), key)

    # SalesDoc: склады выбранной фирмы плюс не привязанные к фирме — их
    # исключать нельзя, иначе товар «пропадёт» из сверки только из-за того,
    # что складу не назначили организацию.
    o = models.normalize_org(org) if (org or "").lower() in models.ORGS else None
    allowed = None
    if o:
        allowed = {s.store_id for s in db.query(models.SalesDocStore).all()
                   if s.store_id and (s.organization or None) in (o, None)}
    # Товар SalesDoc несёт GUID номенклатуры 1С (getProduct.code_1C) — если
    # этот GUID пришёл и в выгрузке остатков, ключом становится он.
    sd_guid = {p.sd_id: (p.code_1c or "").lower()
               for p in db.query(models.SalesDocProduct).all() if p.code_1c}
    sd: dict[str, float] = {}
    sd_names: dict[str, str] = {}
    sd_rows = 0
    for r in db.query(models.SalesDocStock).all():
        if allowed is not None and r.store_sd_id not in allowed:
            continue
        sd_rows += 1
        key = (guid_to_key.get(sd_guid.get(r.product_sd_id or "", ""))
               or key_of(r.product_name))
        sd[key] = sd.get(key, 0.0) + float(r.quantity or 0)
        sd_names.setdefault(key, r.product_name)

    rows = []
    for key in set(calc) | set(onec) | set(sd):
        c = calc.get(key)
        calc_qty = round(_stock_qty(c), 1) if c else None
        name = (canon.get(key) or (c and c["name"]) or onec_names.get(key)
                or sd_names.get(key) or "—")
        onec_qty = round(onec[key]["qty"], 1) if key in onec else None
        sd_qty = round(sd[key], 1) if key in sd else None
        rows.append({
            "product": name,
            "calc_qty": calc_qty,
            "onec_qty": onec_qty,
            "onec_amount": round(onec[key]["amount"], 2) if key in onec else None,
            "sd_qty": sd_qty,
            # Разница считается только там, где есть обе стороны: «нет данных»
            # и «ноль» — разные вещи, и превращать первое во второе нельзя.
            "diff_sd": (round(calc_qty - sd_qty, 1)
                        if calc_qty is not None and sd_qty is not None else None),
            "diff_onec": (round(calc_qty - onec_qty, 1)
                          if calc_qty is not None and onec_qty is not None else None),
        })
    rows.sort(key=lambda x: (_group_of(x["product"]), _size_of(x["product"]),
                             x["product"] or ""))

    def total(field):
        vals = [r[field] for r in rows if r[field] is not None]
        return round(sum(vals), 1) if vals else None

    return {
        "org": (org or "all"),
        "has_onec": bool(onec),
        "has_sd": sd_rows > 0,
        "rows": rows,
        "totals": {f: total(f) for f in
                   ("calc_qty", "onec_qty", "sd_qty", "diff_sd", "diff_onec")},
    }


LINES_CAP = 3000


@router.get("/lines")
def purchases_lines(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    org: str = "all",
):
    """Построчная детализация закупок — как в файле, без группировок.

    Фильтр и сортировка делаются на клиенте: строк немного (сотни), а живой
    поиск без походов на сервер удобнее."""
    q = db.query(models.Purchase)
    o = models.normalize_org(org) if (org or "").lower() in models.ORGS else None
    if o:
        q = q.filter(models.Purchase.organization == o)
    rows = q.order_by(models.Purchase.date.desc(),
                      models.Purchase.doc_number.desc()).limit(LINES_CAP).all()
    return {
        "total": q.count(),
        "cap": LINES_CAP,
        "items": [
            {
                "date": p.date.isoformat(),
                "doc_number": p.doc_number,
                "supplier": p.supplier,
                "warehouse": p.warehouse,
                "product": p.product,
                "qty": float(p.qty) if p.qty is not None else None,
                "unit": p.unit,
                "price": float(p.price) if p.price is not None else None,
                "amount_kgs": float(p.amount_kgs),
                "currency": p.currency,
                "doc_total": float(p.doc_total) if p.doc_total is not None else None,
                "account": p.account,
            }
            for p in rows
        ],
    }


@router.get("/summary")
def purchases_summary(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    org: str = "all",
):
    """Закупки по поставщикам и годам. Суммы — в сомах (строки 1С уже
    пересчитаны); валюта показывается отдельно, чтобы видеть импорт."""
    q = db.query(models.Purchase)
    o = models.normalize_org(org) if (org or "").lower() in models.ORGS else None
    if o:
        q = q.filter(models.Purchase.organization == o)
    rows = q.all()

    by_supplier: dict[str, dict] = {}
    by_year: dict[int, float] = defaultdict(float)
    docs_seen: set = set()
    for p in rows:
        amt = float(p.amount_kgs)
        by_year[p.date.year] += amt
        s = by_supplier.setdefault(p.supplier, {
            "amount_kgs": 0.0, "docs": set(), "currencies": set(),
            "last_date": None,
        })
        s["amount_kgs"] += amt
        s["currencies"].add(p.currency)
        if p.doc_number:
            s["docs"].add((p.doc_number, p.date))
        if s["last_date"] is None or p.date > s["last_date"]:
            s["last_date"] = p.date
        docs_seen.add((p.doc_number, p.date, p.supplier))

    return {
        "org": o or "all",
        "rows_total": len(rows),
        "docs_total": len(docs_seen),
        "amount_kgs": round(sum(float(p.amount_kgs) for p in rows), 2),
        "by_year": [{"year": y, "amount_kgs": round(a, 2)}
                    for y, a in sorted(by_year.items())],
        "suppliers": sorted(
            ({"supplier": name,
              "amount_kgs": round(v["amount_kgs"], 2),
              "docs": len(v["docs"]),
              "currencies": sorted(v["currencies"]),
              "last_date": v["last_date"] and v["last_date"].isoformat()}
             for name, v in by_supplier.items()),
            key=lambda x: -x["amount_kgs"],
        ),
    }
