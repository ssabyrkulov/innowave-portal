from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import Direction, Role, Status


# ---------- Auth ----------
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Users ----------
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: Role = Role.viewer
    is_active: bool = True
    agent_name: str | None = None
    approve_limit: Decimal | None = None


class UserCreate(UserBase):
    password: str = Field(min_length=6)


class UserUpdate(BaseModel):
    full_name: str | None = None
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6)
    agent_name: str | None = None
    approve_limit: Decimal | None = None


class UserOut(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ---------- Payments ----------
class PaymentBase(BaseModel):
    title: str
    amount: Decimal = Field(gt=0)
    currency: str = "KGS"
    direction: Direction = Direction.outgoing
    status: Status = Status.planned
    due_date: date
    counterparty: str | None = None
    category: str | None = None
    note: str | None = None
    account_id: int | None = None


class PaymentCreate(PaymentBase):
    pass


class PaymentUpdate(BaseModel):
    title: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    currency: str | None = None
    direction: Direction | None = None
    status: Status | None = None
    due_date: date | None = None
    counterparty: str | None = None
    category: str | None = None
    note: str | None = None
    account_id: int | None = None


class PaymentOut(PaymentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transfer_id: str | None = None
    created_by: int
    creator_name: str | None = None
    created_at: datetime
    updated_at: datetime


class CalendarSummary(BaseModel):
    incoming_total: Decimal
    outgoing_total: Decimal
    balance: Decimal
    count: int


# ---------- Казначейство: счета и переводы ----------

class CashAccountIn(BaseModel):
    name: str = Field(min_length=1)
    organization: str = "hygiene"
    kind: str = "bank"
    currency: str = "KGS"
    opening_balance: Decimal = Decimal("0")
    opening_date: date
    rate: Decimal | None = None
    is_active: bool = True
    sort: int = 0


class CashAccountUpdate(BaseModel):
    name: str | None = None
    organization: str | None = None
    kind: str | None = None
    currency: str | None = None
    opening_balance: Decimal | None = None
    opening_date: date | None = None
    rate: Decimal | None = None
    is_active: bool | None = None
    sort: int | None = None


class TransferIn(BaseModel):
    from_account_id: int
    to_account_id: int
    amount: Decimal = Field(gt=0)
    due_date: date
    status: Status = Status.paid
    note: str | None = None
