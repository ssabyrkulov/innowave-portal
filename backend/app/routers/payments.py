from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, require_roles

router = APIRouter(prefix="/payments", tags=["payments"])

# Admin and accountant may modify payments; viewer is read-only.
can_edit = require_roles(models.Role.admin, models.Role.accountant)


def _serialize(payment: models.Payment) -> schemas.PaymentOut:
    out = schemas.PaymentOut.model_validate(payment)
    out.creator_name = payment.creator.full_name if payment.creator else None
    return out


def org_payments(query, org: str | None):
    """Платежи выбранной фирмы: по фирме счёта. Платежи без счёта видны
    во всех срезах — иначе после импорта календарь выглядел бы пустым."""
    o = (org or "").strip().lower()
    allowed = (o,) if o in models.ORGS else models.GROUP_ORGS
    ids = select(models.CashAccount.id).where(models.CashAccount.organization.in_(allowed))
    return query.filter(or_(models.Payment.account_id.is_(None),
                            models.Payment.account_id.in_(ids)))


def _check_account(db: Session, account_id: int | None) -> None:
    if account_id is not None and not db.get(models.CashAccount, account_id):
        raise HTTPException(status_code=400, detail="Счёт не найден")


@router.get("", response_model=list[schemas.PaymentOut])
def list_payments(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    status_filter: models.Status | None = Query(default=None, alias="status"),
    direction: models.Direction | None = Query(default=None),
    account_id: int | None = Query(default=None),
    org: str = Query(default="all"),
):
    query = org_payments(db.query(models.Payment), org)
    if account_id is not None:
        query = query.filter(models.Payment.account_id == account_id)
    if date_from:
        query = query.filter(models.Payment.due_date >= date_from)
    if date_to:
        query = query.filter(models.Payment.due_date <= date_to)
    if status_filter:
        query = query.filter(models.Payment.status == status_filter)
    if direction:
        query = query.filter(models.Payment.direction == direction)
    payments = query.order_by(models.Payment.due_date.asc()).all()
    return [_serialize(p) for p in payments]


@router.get("/summary", response_model=schemas.CalendarSummary)
def summary(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    org: str = Query(default="all"),
):
    query = org_payments(db.query(models.Payment), org)
    if date_from:
        query = query.filter(models.Payment.due_date >= date_from)
    if date_to:
        query = query.filter(models.Payment.due_date <= date_to)
    payments = query.all()
    incoming = sum(
        (p.amount for p in payments if p.direction == models.Direction.incoming), 0
    )
    outgoing = sum(
        (p.amount for p in payments if p.direction == models.Direction.outgoing), 0
    )
    return schemas.CalendarSummary(
        incoming_total=incoming,
        outgoing_total=outgoing,
        balance=incoming - outgoing,
        count=len(payments),
    )


@router.post("", response_model=schemas.PaymentOut, status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: schemas.PaymentCreate,
    db: Session = Depends(get_db),
    current: models.User = Depends(can_edit),
):
    _check_account(db, payload.account_id)
    payment = models.Payment(**payload.model_dump(), created_by=current.id)
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return _serialize(payment)


# Колонки Excel платёжного календаря. Формат — как у файла «Движение денег
# по дням»: дата, кому/за что, приход и расход отдельными колонками, статья.
# Заголовки ищутся по началу названия, без учёта регистра и пробелов.
_IMPORT_COLUMNS = {
    "date": ("дата",),
    "title": ("комузачто", "назначение", "наименование", "описание"),
    "incoming": ("приход", "поступление"),
    "outgoing": ("расход", "списание"),
    "category": ("статья",),
    "counterparty": ("контрагент", "кому"),
    "status": ("статус",),
    "note": ("примечание", "комментарий"),
}


def _norm(text) -> str:
    return "".join(ch for ch in str(text or "").lower() if ch.isalnum())


def _find_columns(row) -> dict:
    names = [_norm(c) for c in row]
    found = {}
    for key, prefixes in _IMPORT_COLUMNS.items():
        for i, n in enumerate(names):
            if n and any(n.startswith(p) for p in prefixes) and i not in found.values():
                found[key] = i
                break
    return found


def import_payments_workbook(db: Session, content: bytes, user_id: int) -> dict:
    """Платежи из Excel в календарь. Каждая строка с датой и суммой —
    плановый платёж (или оплаченный, если в колонке «Статус» написано
    «Факт»/«Оплачен»). Строка, которая уже есть в календаре с той же датой,
    названием, суммой и направлением, второй раз не добавляется — файл
    можно загружать повторно после правок."""
    from ..services import xlsx
    from .tax import _day, _num

    try:
        wb = xlsx.load_workbook(content)
    except Exception:
        raise HTTPException(status_code=400, detail="Не удалось открыть файл Excel")
    rows, cols = [], {}
    for ws in wb.worksheets:
        sheet = list(ws.iter_rows(values_only=True))
        for i, row in enumerate(sheet[:30]):
            c = _find_columns(row)
            if "date" in c and ("incoming" in c or "outgoing" in c):
                rows, cols = sheet[i + 1:], c
                break
        if cols:
            break
    wb.close()
    if not cols:
        raise HTTPException(
            status_code=400,
            detail="Не найдены колонки «Дата» и «Приход»/«Расход»",
        )

    def cell(row, key):
        j = cols.get(key)
        return row[j] if j is not None and j < len(row) else None

    existing = {
        (p.due_date, p.title, round(float(p.amount), 2), p.direction)
        for p in db.query(models.Payment).all()
    }
    added = duplicates = skipped = 0
    for row in rows:
        due = _day(cell(row, "date"))
        if due is None:
            skipped += 1 if any(v not in (None, "") for v in row) else 0
            continue
        category = str(cell(row, "category") or "").strip() or None
        title = (str(cell(row, "title") or "").strip() or category
                 or "Без названия")
        state = _norm(cell(row, "status"))
        status_ = (models.Status.paid if state.startswith(("факт", "оплач"))
                   else models.Status.planned)
        for key, direction in (("incoming", models.Direction.incoming),
                               ("outgoing", models.Direction.outgoing)):
            amount = _num(cell(row, key))
            if not amount or amount <= 0:
                continue
            ident = (due, title, round(amount, 2), direction)
            if ident in existing:
                duplicates += 1
                continue
            existing.add(ident)
            db.add(models.Payment(
                title=title, amount=round(amount, 2), direction=direction,
                status=status_, due_date=due, category=category,
                counterparty=str(cell(row, "counterparty") or "").strip() or None,
                note=str(cell(row, "note") or "").strip() or None,
                created_by=user_id,
            ))
            added += 1
    db.commit()
    return {"added": added, "duplicates": duplicates, "skipped": skipped}


@router.post("/import")
def import_payments(
    file: UploadFile,
    db: Session = Depends(get_db),
    current: models.User = Depends(can_edit),
):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="Ожидается файл Excel (.xlsx)")
    content = file.file.read()  # синхронно: разбор не держит цикл событий
    return import_payments_workbook(db, content, current.id)


@router.patch("/{payment_id}", response_model=schemas.PaymentOut)
def update_payment(
    payment_id: int,
    payload: schemas.PaymentUpdate,
    db: Session = Depends(get_db),
    current: models.User = Depends(can_edit),
):
    payment = db.get(models.Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    data = payload.model_dump(exclude_unset=True)
    if "account_id" in data:
        _check_account(db, data["account_id"])
    for key, value in data.items():
        setattr(payment, key, value)
    # У перевода сумма, дата и статус общие для обеих половин.
    if payment.transfer_id:
        shared = {k: v for k, v in data.items() if k in ("amount", "due_date", "status", "note")}
        for twin in _transfer_twins(db, payment):
            for key, value in shared.items():
                setattr(twin, key, value)
    db.commit()
    db.refresh(payment)
    return _serialize(payment)


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current: models.User = Depends(can_edit),
):
    payment = db.get(models.Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    for twin in _transfer_twins(db, payment):
        db.delete(twin)
    db.delete(payment)
    db.commit()


def _transfer_twins(db: Session, payment: models.Payment) -> list:
    if not payment.transfer_id:
        return []
    return db.query(models.Payment).filter(
        models.Payment.transfer_id == payment.transfer_id,
        models.Payment.id != payment.id,
    ).all()
