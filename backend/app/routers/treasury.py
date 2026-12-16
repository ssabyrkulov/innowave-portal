"""Казначейство платёжного календаря: счета/кассы с начальным остатком и
переводы между ними.

Остаток счёта считается из платежей календаря: начальный остаток на дату
плюс оплаченные приходы минус оплаченные расходы с этой даты. Плановые
платежи остаток не меняют — они идут в прогноз.
"""

import uuid
from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, require_roles
from .receipts import DEFAULT_RATES

router = APIRouter(prefix="/treasury", tags=["treasury"])

can_edit = require_roles(models.Role.admin, models.Role.accountant)

KINDS = ("bank", "cash")


def _balances(db: Session, accounts: list) -> dict:
    """{account_id: (оплачено_приход, оплачено_расход, план_приход, план_расход)}."""
    if not accounts:
        return {}
    by_id = {a.id: a for a in accounts}
    acc = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    rows = db.query(models.Payment).filter(models.Payment.account_id.in_(list(by_id))).all()
    for p in rows:
        a = by_id[p.account_id]
        amount = float(p.amount)
        incoming = p.direction == models.Direction.incoming
        if p.status == models.Status.paid:
            if p.due_date < a.opening_date:
                continue  # уже сидит в начальном остатке
            acc[a.id][0 if incoming else 1] += amount
        else:
            acc[a.id][2 if incoming else 3] += amount
    return acc


def _auto_rate(currency: str) -> tuple[float, str]:
    """Курс, когда на счёте его не указали. Поступления 1С здесь не помогут:
    их курс при импорте тоже берётся по умолчанию, а не из документа."""
    if currency == "KGS":
        return 1.0, "сом"
    return float(DEFAULT_RATES.get(currency, 1.0)), "примерный"


def _out(a: models.CashAccount, sums, db: Session) -> dict:
    paid_in, paid_out, plan_in, plan_out = sums
    opening = float(a.opening_balance or 0)
    if a.currency == "KGS":
        rate, rate_source = 1.0, "сом"
    elif a.rate:
        rate, rate_source = float(a.rate), "вручную"
    else:
        rate, rate_source = _auto_rate(a.currency)
    balance = opening + paid_in - paid_out
    return {
        "id": a.id,
        "organization": a.organization,
        "name": a.name,
        "kind": a.kind,
        "currency": a.currency,
        "opening_balance": round(opening, 2),
        "opening_date": a.opening_date.isoformat(),
        "is_active": a.is_active,
        "sort": a.sort,
        "paid_in": round(paid_in, 2),
        "paid_out": round(paid_out, 2),
        "planned_in": round(plan_in, 2),
        "planned_out": round(plan_out, 2),
        "balance": round(balance, 2),
        "rate": rate,
        "rate_source": rate_source,
        "manual_rate": float(a.rate) if a.rate else None,
        "balance_kgs": round(balance * rate, 2),
    }


def _validate(data: dict) -> None:
    if "kind" in data and data["kind"] not in KINDS:
        raise HTTPException(status_code=400, detail="Тип счёта: bank или cash")
    if "organization" in data:
        if (data["organization"] or "").lower() not in models.ORGS:
            raise HTTPException(status_code=400, detail="Неизвестная фирма")
        data["organization"] = data["organization"].lower()
    if "currency" in data and data["currency"]:
        data["currency"] = data["currency"].upper()[:3]


@router.get("/accounts")
def list_accounts(
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
    org: str = Query(default="all"),
    include_inactive: bool = Query(default=False),
):
    q = models.org_scope(db.query(models.CashAccount), models.CashAccount, org)
    if not include_inactive:
        q = q.filter(models.CashAccount.is_active.is_(True))
    accounts = q.order_by(models.CashAccount.organization, models.CashAccount.sort,
                          models.CashAccount.id).all()
    sums = _balances(db, accounts)
    return [_out(a, sums[a.id], db) for a in accounts]


@router.post("/accounts", status_code=status.HTTP_201_CREATED)
def create_account(
    payload: schemas.CashAccountIn,
    db: Session = Depends(get_db),
    _: models.User = Depends(can_edit),
):
    data = payload.model_dump()
    _validate(data)
    account = models.CashAccount(**data)
    db.add(account)
    db.commit()
    db.refresh(account)
    return _out(account, _balances(db, [account])[account.id], db)


@router.patch("/accounts/{account_id}")
def update_account(
    account_id: int,
    payload: schemas.CashAccountUpdate,
    db: Session = Depends(get_db),
    _: models.User = Depends(can_edit),
):
    account = db.get(models.CashAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Счёт не найден")
    data = payload.model_dump(exclude_unset=True)
    _validate(data)
    for key, value in data.items():
        setattr(account, key, value)
    db.commit()
    db.refresh(account)
    return _out(account, _balances(db, [account])[account.id], db)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    account_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(can_edit),
):
    """Счёт с платежами не удаляется, а скрывается: иначе история потеряет
    привязку к счёту."""
    account = db.get(models.CashAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Счёт не найден")
    used = db.query(models.Payment.id).filter(models.Payment.account_id == account_id).first()
    if used:
        account.is_active = False
    else:
        db.delete(account)
    db.commit()


@router.post("/transfer", status_code=status.HTTP_201_CREATED)
def create_transfer(
    payload: schemas.TransferIn,
    db: Session = Depends(get_db),
    current: models.User = Depends(can_edit),
):
    if payload.from_account_id == payload.to_account_id:
        raise HTTPException(status_code=400, detail="Счета списания и зачисления совпадают")
    src = db.get(models.CashAccount, payload.from_account_id)
    dst = db.get(models.CashAccount, payload.to_account_id)
    if not src or not dst:
        raise HTTPException(status_code=400, detail="Счёт не найден")
    if src.currency != dst.currency:
        raise HTTPException(
            status_code=400,
            detail="Счета в разных валютах — оформите расход и приход отдельно, по курсу",
        )
    tid = uuid.uuid4().hex
    title = f"Перевод: {src.name} → {dst.name}"
    common = dict(
        title=title, amount=payload.amount, currency=src.currency,
        status=payload.status, due_date=payload.due_date, category="Перевод",
        note=payload.note, transfer_id=tid, created_by=current.id,
    )
    out = models.Payment(direction=models.Direction.outgoing, account_id=src.id, **common)
    inc = models.Payment(direction=models.Direction.incoming, account_id=dst.id, **common)
    db.add_all([out, inc])
    db.commit()
    return {"transfer_id": tid, "ids": [out.id, inc.id]}
