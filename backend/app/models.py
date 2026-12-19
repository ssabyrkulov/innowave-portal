import enum
from datetime import datetime, date

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Role(str, enum.Enum):
    admin = "admin"
    accountant = "accountant"
    viewer = "viewer"


# Организации. Данные 1С грузятся по фирмам (фирма — первое слово в имени
# файла выгрузки) и нигде не смешиваются: разрез по organization есть во
# всех выгружаемых таблицах. hygiene — Innowave Hygiene (единый налог),
# innowave — Innowave (общий налог), bluecarbon — ОсОО «Блю Карбон Трейдинг
# Компани»: отдельный бизнес (солнечные панели, инверторы, батареи), ведётся
# в той же 1С и выгружается той же обработкой.
DEFAULT_ORG = "hygiene"
# Группа Innowave — две фирмы одного дела, их портал показывает вместе
# («Обе фирмы»). Blue Carbon в общий срез не входит: чужой товар и чужие
# клиенты в сводных остатках и продажах подгузников — это не сумма, а каша.
GROUP_ORGS = ("hygiene", "innowave")
ORGS = GROUP_ORGS + ("bluecarbon",)

# Плейсхолдер номенклатуры для документных реализаций (выгрузка без разбивки
# по товарам — только Дата/Сумма/Контрагент, как у Innowave). По нему такие
# продажи отличаются от построчных и исключаются из товарных проверок.
DOC_SALE_PRODUCT = "Реализация (документ)"


def normalize_org(value: str | None) -> str:
    v = (value or "").strip().lower()
    return v if v in ORGS else DEFAULT_ORG


def org_scope(query, model, org: str | None):
    """Фильтрует запрос по организации. 'all'/пусто → группа Innowave.

    Незнакомое значение — тоже группа, а не «всё подряд»: сторонняя фирма
    (Blue Carbon) видна только когда её выбрали явно."""
    o = (org or "").strip().lower()
    if o in ORGS:
        return query.filter(model.organization == o)
    return query.filter(model.organization.in_(GROUP_ORGS))


class Direction(str, enum.Enum):
    incoming = "incoming"
    outgoing = "outgoing"


class Status(str, enum.Enum):
    planned = "planned"
    paid = "paid"
    overdue = "overdue"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.viewer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Если задано — пользователь является торговым агентом (значение совпадает
    # с именем агента в продажах); он видит только своих клиентов в «Мой день».
    agent_name: Mapped[str | None] = mapped_column(String, nullable=True)
    # Согласование платежей: до какой суммы (сом) пользователь может утверждать
    # заявки сам. Пусто = не утверждает (кроме администратора, у него лимита нет).
    approve_limit: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    # Telegram-аккаунт, привязанный через бота (/start с кодом из портала):
    # по нему кнопки «Внесла» в группе знают, кто нажал, и задачи
    # ответственного подписываются его именем.
    telegram_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    telegram_name: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    payments: Mapped[list["Payment"]] = relationship(
        back_populates="creator", cascade="all, delete-orphan"
    )


class Sale(Base):
    """Строка реализации товаров из 1С (импорт из Excel)."""

    __tablename__ = "sales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    client: Mapped[str] = mapped_column(String, nullable=False, index=True)
    # GUID контрагента 1С — точный ключ клиента, в отличие от написания
    # названия, которое в каждой выгрузке своё.
    client_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    warehouse: Mapped[str | None] = mapped_column(String, nullable=True)
    product: Mapped[str] = mapped_column(String, nullable=False)
    # GUID номенклатуры 1С — точный ключ товара. Названия в закупке, продаже
    # и возврате пишутся по-разному, и склейка по имени всегда была догадкой.
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)
    price: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    doc_total: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    agent: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    discount_pct: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    account: Mapped[str | None] = mapped_column(String, nullable=True)
    responsible: Mapped[str | None] = mapped_column(String, nullable=True)
    # GUID документа 1С. SalesDoc отдаёт его же в поле code_1C, поэтому
    # связка документов по нему точная — в отличие от поиска по сумме и
    # дате с допуском, который рвётся от любой правки документа.
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # Хэш строки для идемпотентного импорта: повторная загрузка того же
    # файла не создаёт дублей.
    row_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Purchase(Base):
    """Строка поступления товаров из 1С (закупка у поставщика, ВыгрузкаПост).

    Цена и итог документа — в валюте закупки (у импортных поставок USD),
    сумма строки 1С отдаёт уже пересчитанной в сомы."""

    __tablename__ = "purchases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    supplier: Mapped[str] = mapped_column(String, nullable=False, index=True)
    supplier_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    warehouse: Mapped[str | None] = mapped_column(String, nullable=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True)
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    price: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    amount_kgs: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    doc_total: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    account: Mapped[str | None] = mapped_column(String, nullable=True)
    # GUID документа 1С — тот же идентификатор, который SalesDoc отдаёт в
    # code_1C. Он делает связку документов точной: раньше приходилось искать
    # по сумме и дате с допуском, а правка суммы или даты рвала совпадение.
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class WriteOff(Base):
    """Строка списания товаров из 1С (ВыгрузкаСпис).

    Сумму 1С в этой выгрузке не отдаёт — только количество, поэтому списания
    участвуют в товарном балансе (остатки), но не в деньгах. Зато отдаёт счёт
    затрат, субконто и комментарий: по ним видно, куда ушёл товар — торговому
    агенту, на маркетинг, в брак."""

    __tablename__ = "writeoffs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    warehouse: Mapped[str | None] = mapped_column(String, nullable=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True)
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    account: Mapped[str | None] = mapped_column(String, nullable=True)
    cost_account: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    subconto: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Receipt(Base):
    """Поступление денежных средств из 1С (оплаты клиентов и прочее)."""

    __tablename__ = "receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    # Курс к сому и сумма в сомах; для KGS курс = 1.
    rate: Mapped[float] = mapped_column(Numeric(12, 4), default=1, nullable=False)
    amount_kgs: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    payer: Mapped[str] = mapped_column(String, nullable=False, index=True)
    # GUID контрагента 1С. Дебиторка сводит плательщика к клиенту по имени и
    # ручным алиасам; GUID делает это сопоставление точным там, где пришёл.
    payer_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    operation: Mapped[str] = mapped_column(String, nullable=False, index=True)
    # Источник денег: банк (ВыгрузкаБанкВх) или касса (ВыгрузкаПКО). Старые
    # записи без вида считаем банком (историю до разделения не пере-размечаем).
    kind: Mapped[str | None] = mapped_column(String, default="bank", nullable=True)  # bank|cash
    # GUID документа 1С. SalesDoc отдаёт его же в поле code_1C, поэтому
    # связка документов по нему точная — в отличие от поиска по сумме и
    # дате с допуском, который рвётся от любой правки документа.
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    row_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Counterparty(Base):
    """Справочник контрагентов 1С — источник правды о клиенте и поставщике.

    Ту же роль, что Product для товара, играет здесь: GUID вместо склейки по
    написанию. Сейчас плательщики сводятся к клиентам вручную, через таблицу
    ClientAlias — кто-то садится и сопоставляет «ОсОО Глобус» с «Глобус
    ОсОО». GUID делает это сопоставление ненужным там, где он пришёл.

    Отдельно важен head_name: филиалы сети в 1С висят под головным
    контрагентом, и без него дебиторка считается по каждой точке, а не по
    сети целиком."""

    __tablename__ = "counterparties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    guid: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    code: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    name: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    name_full: Mapped[str | None] = mapped_column(String, nullable=True)
    inn: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    okpo: Mapped[str | None] = mapped_column(String, nullable=True)
    # «Головной контрагент» 1С отдаёт названием, без GUID — сеть собираем
    # по нему, приведя к тому же ключу, что и обычное имя.
    head_name: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    parent_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # Юридическое или физическое лицо — из колонки «ЮрФизЛицо».
    legal_type: Mapped[str | None] = mapped_column(String, nullable=True)
    is_group: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class StockTransfer(Base):
    """Перемещение товара между складами фирмы (ВыгрузкаПерем).

    На итог по фирме не влияет — сколько ушло с одного склада, столько
    пришло на другой. Нужно ради разреза по складам: без перемещений
    остаток отдельного склада посчитать нечем, и портал считал только по
    фирме целиком."""

    __tablename__ = "stock_transfers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    from_warehouse: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    to_warehouse: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AdvanceLine(Base):
    """Строка авансового отчёта: подотчётные деньги и что с ними стало.

    Сотрудник берёт деньги под отчёт — брокеру на таможню, водителю на
    дорогу, директору на билеты, — а потом отчитывается чеками. Пока он не
    отчитался, это долг перед фирмой, такой же настоящий, как дебиторка
    магазина, только его нигде не видно: в выгрузках оплат виден лишь уход
    денег из кассы.

    1С отдаёт отчёт построчно, и строки разного смысла — колонка ТипСтроки:
    «Документ выдачи» (чем выдали), «Оплата» и «Прочее» (на что потратил),
    «Сводка» (итог: остаток на начало, аванс, израсходовано, остаток на
    конец). Сводка — накопительная: её остаток на конец и есть сумма,
    которая сейчас на руках."""

    __tablename__ = "advance_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    employee: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    account: Mapped[str | None] = mapped_column(String, nullable=True)
    currency: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    line_type: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # Сводка: накопительный итог по подотчётному лицу на дату отчёта.
    opening: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    advance: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    spent: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    closing: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    # Документ выдачи: чем именно выдали деньги.
    issue_doc: Mapped[str | None] = mapped_column(String, nullable=True)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    issue_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    issue_left: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    # Оплата / Прочее: на что потрачено.
    counterparty: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    content: Mapped[str | None] = mapped_column(String, nullable=True)
    purpose: Mapped[str | None] = mapped_column(String, nullable=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    author: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PayrollLine(Base):
    """Строка начисления зарплаты — ФОТ из 1С.

    Одна строка — один сотрудник в одном документе начисления: оклад,
    отработанные дни против нормы, результат. Персональные данные, поэтому
    отчёт по ним отдаётся только администратору."""

    __tablename__ = "payroll_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    employee: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    position: Mapped[str | None] = mapped_column(String, nullable=True)
    department: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    calc_kind: Mapped[str | None] = mapped_column(String, nullable=True)
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    days_norm: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    days_worked: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    manual: Mapped[bool] = mapped_column(Boolean, default=False)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    author: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class LedgerEntry(Base):
    """Проводка из журнала 1С: дебет, кредит, сумма.

    Журнал — полная двойная запись фирмы, из него считается
    оборотно-сальдовая ведомость: по каждому счёту обороты и сальдо. Это
    первый отчёт в портале, который видит фирму целиком, а не по кускам —
    и последняя инстанция при расхождениях: если документные выгрузки и
    проводки говорят разное, врут выгрузки."""

    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    # Контур: upr — управленка, nal — налоговая. Журналы обоих контуров
    # лежат рядом, чтобы сверять остатки и оплаты проводка к проводке.
    # Пусто — строки, загруженные до появления налогового журнала: это
    # управленка.
    base: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    line_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    debit_account: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    debit_name: Mapped[str | None] = mapped_column(String, nullable=True)
    debit_sub: Mapped[str | None] = mapped_column(String, nullable=True)
    credit_account: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    credit_name: Mapped[str | None] = mapped_column(String, nullable=True)
    credit_sub: Mapped[str | None] = mapped_column(String, nullable=True)
    # Второе субконто — у товарных счетов это склад.
    debit_sub2: Mapped[str | None] = mapped_column(String, nullable=True)
    credit_sub2: Mapped[str | None] = mapped_column(String, nullable=True)
    # Третье субконто — например, договор покупателя у затрат по объектам.
    debit_sub3: Mapped[str | None] = mapped_column(String, nullable=True)
    credit_sub3: Mapped[str | None] = mapped_column(String, nullable=True)
    # Количество — по ним считаются остатки товаров в штуках.
    debit_qty: Mapped[float | None] = mapped_column(Numeric(16, 3), nullable=True)
    credit_qty: Mapped[float | None] = mapped_column(Numeric(16, 3), nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(16, 2), nullable=True)
    content: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ManualEntry(Base):
    """Ручная операция 1С — проводка мимо документов, и сторно.

    Обычный документ 1С рождается из события: продали, оплатили, списали.
    Ручная операция — это проводка в обход документов: бухгалтер вписал её
    сам. Иногда это нормально (перенос между счетами), иногда так правят то,
    что не сходится, и тогда портал видит одну картину, а баланс 1С — другую.

    Отдельный случай — сторно: операция отменяет ранее проведённый документ.
    Документ при этом остаётся в базе и в выгрузках, и портал считает его
    целиком, не зная, что 1С его сняла. Поэтому СторноGUID хранится рядом:
    по нему видно, какой именно документ мы считаем зря."""

    __tablename__ = "manual_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    content: Mapped[str | None] = mapped_column(String, nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    doc_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    typical: Mapped[str | None] = mapped_column(String, nullable=True)
    fill_method: Mapped[str | None] = mapped_column(String, nullable=True)
    # Что именно сторнируется: название документа и его GUID.
    reversed_doc: Mapped[str | None] = mapped_column(String, nullable=True)
    reversed_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    responsible: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    author: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ProblemDoc(Base):
    """Документ 1С, который сама 1С считает проблемным.

    Выгрузка «Проблемные документы» — это список непроведённых и помеченных
    на удаление документов: незакрытый авансовый отчёт, реализация, которую
    решили удалить, платёжка, которую не провели. В учёте они не работают, но
    существуют, и половина расхождений начинается именно с них.

    Портал держит их снимком отдельно от рабочих таблиц: это не операции, а
    список вопросов к бухгалтерии. Ценность — не в самом списке, а в сверке:
    если документ помечен на удаление, а его ДокументGUID лежит у нас в
    продажах или оплатах, значит он всё-таки просочился в расчёты."""

    __tablename__ = "problem_docs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    kind: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    status: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    counterparty: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    author: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    # Когда документ впервые появился в списке проблемных. Даты, когда в 1С
    # поставили пометку удаления, в выгрузке нет — она есть только в журнале
    # регистрации. Ближайшее, что можно знать точно: с какого дня документ
    # числится проблемным у нас. Список грузится заменой целиком, поэтому
    # значение переносится со старой записи по ДокументGUID.
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ImportCost(Base):
    """Строка ГТД по импорту: таможенная часть себестоимости партии.

    Товар приходит по инвойсу, но на склад он ложится дороже: пошлина, сбор,
    акциз, сопровождение. Портал считал маржу по сумме поступления, то есть
    завышал её на всю таможню и логистику.

    Связь с поступлением — по ПоступлениеGUID, с товаром — по
    НоменклатураGUID: 1С раскладывает расходы по строкам сама, портал только
    читает результат и ничего не распределяет заново."""

    __tablename__ = "import_costs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    gtd_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    customs: Mapped[str | None] = mapped_column(String, nullable=True)
    supplier: Mapped[str | None] = mapped_column(String, nullable=True)
    receipt_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    receipt_doc: Mapped[str | None] = mapped_column(String, nullable=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    invoice_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    duty: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    customs_fee: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    excise: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    escort: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    # «ДопРасходы» из ГТД — снимок на момент её проведения. В расчёт не идёт:
    # документы дополнительных расходов бывают и позже, и полнее, поэтому
    # берём их из своего источника, иначе часть учлась бы дважды.
    extra_at_gtd: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    rate: Mapped[float | None] = mapped_column(Numeric(12, 4), nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ExtraCost(Base):
    """Строка документа «Дополнительные расходы», отнесённая на товар.

    Стоянка в терминале, доставка, услуги брокера — всё, что 1С распределяет
    на партию после поступления. Считаем именно отсюда, а не из колонки
    «ДопРасходы» в ГТД: та фиксирует состояние на момент проведения ГТД, а
    расходы приходят и позже."""

    __tablename__ = "extra_costs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    counterparty: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    kind: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    receipt_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    receipt_doc: Mapped[str | None] = mapped_column(String, nullable=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    goods_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Product(Base):
    """Справочник номенклатуры 1С — источник правды о товаре.

    До него товары в портале склеивались по нормализованному названию: та же
    позиция в закупке называется «Подгузники StarKid размер L*4», а в продаже
    «Детские подгузники StarKid размер L». Догадка по строке работала не
    всегда — отсюда позиции с отрицательным расчётным остатком и строки
    «продано то, чего не закупали».

    Справочник даёт GUID (точный ключ), каноничное название, группу и признак
    услуги. Загружается заменой целиком: это снимок справочника, а не журнал
    операций, и фирме не принадлежит — номенклатура общая."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    guid: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    code: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    name: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    name_full: Mapped[str | None] = mapped_column(String, nullable=True)
    article: Mapped[str | None] = mapped_column(String, nullable=True)
    # Группа справочника («Подгузники», «Шампуни») — своя классификация 1С,
    # в отличие от порядка вывода на главной, заданного вручную.
    group_name: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    parent_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    # Папка справочника, а не товар: в движениях не встречается.
    is_group: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Услуга остатка иметь не может — по ней нечего сверять со складом.
    is_service: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    country: Mapped[str | None] = mapped_column(String, nullable=True)
    deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class StockReceipt(Base):
    """Оприходование товаров (ВыгрузкаОприх) — приход, не связанный с закупкой.

    Излишки инвентаризации, возврат из эксплуатации, ввод начальных остатков.
    Для склада это такой же приход, как поступление от поставщика, но
    поставщика у него нет — есть основание (чаще всего документ
    инвентаризации) и счёт оприходования.

    Без этих строк расчёт «поступило − продано + возвраты − списано» видит
    только половину картины: недостачи (списания) в нём есть, а излишки нет,
    и расчётный остаток систематически занижен против 1С."""

    __tablename__ = "stock_receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    warehouse: Mapped[str | None] = mapped_column(String, nullable=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    price: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    # «Основание» — документ, по которому оприходовали. У излишков это
    # инвентаризация, и по нему видно природу прихода.
    basis: Mapped[str | None] = mapped_column(String, nullable=True)
    account: Mapped[str | None] = mapped_column(String, nullable=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ReturnLine(Base):
    """Товарная строка возврата от покупателя (из построчного ТовВозв).

    ReturnDoc хранит возвраты суммами по клиентам — для дебиторки этого
    достаточно, но для расчётного остатка нужен товар и количество: возврат
    возвращает товар на склад."""

    __tablename__ = "return_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    client: Mapped[str | None] = mapped_column(String, nullable=True)
    client_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    # GUID документа 1С. SalesDoc отдаёт его же в поле code_1C, поэтому
    # связка документов по нему точная — в отличие от поиска по сумме и
    # дате с допуском, который рвётся от любой правки документа.
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Expense(Base):
    """Расход денежных средств: исходящие платёжки (банк) и РКО (касса)."""

    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    rate: Mapped[float] = mapped_column(Numeric(12, 4), default=1, nullable=False)
    amount_kgs: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    counterparty: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, default="bank", nullable=False)  # bank|cash
    basis: Mapped[str | None] = mapped_column(String, nullable=True)  # Основание / ВидОперации
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    # GUID документа 1С — есть в новом формате выгрузок. Точный ключ сверки
    # вместо совпадения по дате и сумме.
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    row_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ReturnDoc(Base):
    """Возврат товаров от покупателя (уровень документа) из 1С."""

    __tablename__ = "return_docs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    client: Mapped[str] = mapped_column(String, nullable=False, index=True)
    client_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # GUID документа 1С. SalesDoc отдаёт его же в поле code_1C, поэтому
    # связка документов по нему точная — в отличие от поиска по сумме и
    # дате с допуском, который рвётся от любой правки документа.
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    row_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CashBalance(Base):
    """Снапшот остатков денег по кассам/счетам (ВыгрузкаБанкКасса)."""

    __tablename__ = "cash_balances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    account: Mapped[str] = mapped_column(String, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class StockBalance(Base):
    """Снапшот остатков товаров по складам (ВыгрузкаОст)."""

    __tablename__ = "stock_balances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    product: Mapped[str] = mapped_column(String, nullable=False)
    # GUID номенклатуры 1С (из плоской выгрузки нашей обработки). SalesDoc
    # отдаёт его же в getProduct.code_1C — точный ключ вместо сопоставления по
    # названию, которое рвётся от переименования позиции.
    product_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    warehouse: Mapped[str | None] = mapped_column(String, nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    qty: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ClientAlias(Base):
    """Ручное сопоставление: имя плательщика → клиент из продаж."""

    __tablename__ = "client_aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    payer: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    client: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AgentTarget(Base):
    """План продаж агента на месяц (YYYY-MM)."""

    __tablename__ = "agent_targets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    agent: Mapped[str] = mapped_column(String, nullable=False, index=True)
    month: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)

    __table_args__ = ()


class BudgetItem(Base):
    """План БДДС: сумма по статье движения денег на месяц (план-факт).

    direction: 'in' — поступление, 'out' — выплата.
    article — статья ДДС (совпадает со статьёй в факте: Receipt.operation /
    Expense.basis), по ней и сводится план с фактом.
    """

    __tablename__ = "budget_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default="hygiene", nullable=False)
    period: Mapped[str] = mapped_column(String(7), nullable=False, index=True)  # YYYY-MM
    direction: Mapped[str] = mapped_column(String(3), nullable=False)  # in|out
    article: Mapped[str] = mapped_column(String, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), default=0, nullable=False)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ClientActivity(Base):
    """Действие агента по клиенту: визит, звонок, обещание оплаты, коммент.

    Превращает «Агентов» из отчёта в рабочий инструмент — агент фиксирует, что
    сделал в полях, а обещания оплаты всплывают в срок.
    """

    __tablename__ = "client_activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    agent: Mapped[str] = mapped_column(String, nullable=False, index=True)
    client: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False)  # visit|call|promise|order|note
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    promise_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    creator: Mapped["User"] = relationship()


class BadDebtClient(Base):
    """Помеченный контрагент в дебиторке. kind задаёт категорию:
    'bad_debt' — безнадёжный (к взысканию не рассчитываем),
    'disputed' — под вопросом (была оплата или нет — неясно, агенты сменились).

    Помеченные убираются из активной дебиторки в свою вкладку — чтобы не
    искажать «живой» долг и не тревожить агентов пустой работой. Клиент может
    быть максимум в одной категории (client уникален).
    """

    __tablename__ = "bad_debt_clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, default="bad_debt", nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    creator: Mapped["User"] = relationship()


class SalesDocStore(Base):
    """Привязка склада SalesDoc к организации портала.

    В SalesDoc одна база на обе фирмы; склады (2+2) относятся к разным
    организациям. По этой карте реализации из SalesDoc делятся по фирмам.
    """

    __tablename__ = "salesdoc_stores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    store_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)  # SD_id
    name: Mapped[str | None] = mapped_column(String, nullable=True)
    organization: Mapped[str | None] = mapped_column(String, nullable=True)  # hygiene|innowave|None
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocOrder(Base):
    """Зеркало заказа (реализации) SalesDoc.

    Серверный фильтр по клиенту SalesDoc не соблюдает — на один клиент он всё
    равно отдаёт весь журнал (проверено: 1173 записи и с фильтром, и без).
    Поэтому держим копию журнала у себя: карточка клиента и сверка читаются
    обычным SQL — мгновенно и без обращения к SalesDoc.
    """

    __tablename__ = "salesdoc_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    client_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    client_code_1c: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    store_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    returns_amount: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    code_1c: Mapped[str | None] = mapped_column(String, nullable=True)
    # Агент заказа. Именно он показывает, кто сейчас ведёт точку: getOrder не
    # отдаёт заказы деактивированных агентов, поэтому всё, что здесь лежит, —
    # работа действующих сотрудников.
    agent_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    agent_name: Mapped[str | None] = mapped_column(String, nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocPayment(Base):
    """Зеркало операции журнала оплат SalesDoc.

    Тут же живут и возвраты: в SalesDoc возврат товара — это операция
    «Возврат с полки» (transactionType=9), а не отдельный документ
    (getOrderDefect за 3 года пуст). Поэтому храним журнал целиком и
    разделяем по виду операции при чтении.
    """

    __tablename__ = "salesdoc_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    client_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    client_code_1c: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    txn: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    type_name: Mapped[str | None] = mapped_column(String, nullable=True)
    # Касса, на которую посажена операция. У оплат склада нет, поэтому фирму
    # такой точки по складам не определить — касса единственная зацепка.
    # Идентификаторы способа оплаты. Название хранить мало: фирму планируется
    # зашивать в способ («Bank Innowave (KGS)»), а названия переименовывают —
    # отбор должен идти по идентификатору, который не меняется.
    type_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    type_code_1c: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    cashbox_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    cashbox_name: Mapped[str | None] = mapped_column(String, nullable=True)
    # Заказы, которые закрывает эта оплата (поле orders в ответе SalesDoc),
    # через запятую. Единственный признак фирмы у оплаты: сама она склада не
    # знает, но заказ знает — а у заказа склад есть.
    order_ids: Mapped[str | None] = mapped_column(String, nullable=True)
    trade_sd_id: Mapped[str | None] = mapped_column(String, nullable=True)
    # GUID документа 1С на стороне SalesDoc — вторая половина связки по
    # идентификатору (у заказов это code_1c).
    code_1c: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocOrderChange(Base):
    """Замеченная смена склада (или статуса) у документа SalesDoc.

    В самом SalesDoc история изменений склад не пишет: в журнале документа
    остаётся первый склад, а последующие правки нигде не сохраняются — понять,
    когда и на что склад поменяли, невозможно. Раз зеркало раз в час
    перечитывает журнал целиком, мы такие правки видим и записываем: это
    единственное место, где эта история вообще существует.
    """

    __tablename__ = "salesdoc_order_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_sd_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    field: Mapped[str] = mapped_column(String, nullable=False)  # store|status
    old_value: Mapped[str | None] = mapped_column(String, nullable=True)
    new_value: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    client_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    noticed_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True)


class SalesDocClient(Base):
    """Зеркало точки SalesDoc: справочник + текущий долг.

    Чтобы список сверки читался только из нашей базы и открывался мгновенно —
    без похода в SalesDoc на каждое открытие раздела.
    """

    __tablename__ = "salesdoc_clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    code_1c: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    name: Mapped[str] = mapped_column(String, default="")
    debt: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    # Был ли клиент в ответе getBalance. Нолём долг может быть по двум разным
    # причинам: SalesDoc сообщил ноль или не упомянул точку вовсе — и это
    # надо различать, иначе «баланс 0» читается как факт, а не как заглушка.
    in_balance: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Карточка точки из getClient: адрес, ориентир, координаты GPS, ИНН и
    # дата заведения. Нужны, чтобы найти одну точку, заведённую дважды
    # (см. services/client_dups.py): одинаковое имя ещё не дубль — «Береке»
    # десятки, а одно имя в одном и том же месте — дубль.
    address: Mapped[str | None] = mapped_column(String, nullable=True)
    waymark: Mapped[str | None] = mapped_column(String, nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    inn: Mapped[str | None] = mapped_column(String, nullable=True)
    sd_created: Mapped[str | None] = mapped_column(String, nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocStock(Base):
    """Зеркало остатков SalesDoc: сколько штук каждой позиции на каждом складе.

    SalesDoc отдаёт только количество — цен и сумм в остатках у него нет.
    Ключ строки — «склад:товар» (sd_id), чтобы одна позиция на разных складах
    хранилась отдельно.
    """

    __tablename__ = "salesdoc_stock"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    store_sd_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    store_name: Mapped[str | None] = mapped_column(String, nullable=True)
    product_sd_id: Mapped[str | None] = mapped_column(String, nullable=True)
    product_name: Mapped[str] = mapped_column(String, default="", index=True)
    code_1c: Mapped[str | None] = mapped_column(String, nullable=True)
    quantity: Mapped[float] = mapped_column(Numeric(14, 3), default=0)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocVisit(Base):
    """Зеркало визита агента SalesDoc (getVisit).

    Визит — ядро работы с дебиторкой: по нему видно, когда точку последний раз
    посещали, когда запланирован следующий визит (planned=1, visited=0 с
    будущей датой) и чем визит закончился (has_order). Собственного ИД у
    визита в API нет — ключ синтетический: агент + точка + время."""

    __tablename__ = "salesdoc_visits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    agent_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    agent_name: Mapped[str | None] = mapped_column(String, nullable=True)
    client_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    client_name: Mapped[str | None] = mapped_column(String, nullable=True)
    at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    planned: Mapped[bool] = mapped_column(Boolean, default=False)
    visited: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    reject: Mapped[str | None] = mapped_column(String, nullable=True)
    has_order: Mapped[bool] = mapped_column(Boolean, default=False)
    order_summa: Mapped[float] = mapped_column(Numeric(14, 2), default=0)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocClientAgent(Base):
    """Закрепление точки за агентом (getClient.agents) с днями маршрута.

    Это настоящее «за кем точка», в отличие от агента в заказе: тот говорит
    лишь, кто выписал конкретный документ. days — дни недели визита по
    маршруту (1 = понедельник); их SalesDoc хранит прямо в карточке точки."""

    __tablename__ = "salesdoc_client_agents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_sd_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    agent_sd_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    days: Mapped[str | None] = mapped_column(String, nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocStoreLog(Base):
    """Строка журнала движений склада SalesDoc (getStoreLog).

    Единственное место, где видны списания: отдельного метода для их чтения в
    API нет (setExcretion умеет записать, getExcretion не существует). Здесь же
    лежат поступления, обмены, корректировки и возвраты — то есть весь товарный
    оборот построчно, с количеством и знаком: плюс приход, минус расход.

    Своего идентификатора у строки нет, ключ синтетический: склад + документ +
    товар + время."""

    __tablename__ = "salesdoc_store_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    store_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    store_name: Mapped[str | None] = mapped_column(String, nullable=True)
    document: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    document_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    product_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product_name: Mapped[str | None] = mapped_column(String, nullable=True)
    quantity: Mapped[float] = mapped_column(Numeric(14, 3), default=0)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocProduct(Base):
    """Справочник номенклатуры SalesDoc (getProduct).

    Нужен по двум причинам. Первая: строки перемещений и остатков приходят
    только с идентификатором товара — без справочника это набор кодов вида
    d0_15 вместо названий. Вторая важнее: code_1C здесь — GUID номенклатуры
    1С, то есть точный ключ вместо нынешнего сопоставления по нормализованному
    названию, где «Подгузники StarKid размер L*4» и «Детские подгузники
    StarKid размер L» склеиваются лишь потому, что мы срезаем фасовку."""

    __tablename__ = "salesdoc_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    code_1c: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    name: Mapped[str] = mapped_column(String, default="", index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    barcode: Mapped[str | None] = mapped_column(String, nullable=True)
    pack_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weight: Mapped[float | None] = mapped_column(Numeric(12, 3), nullable=True)
    volume: Mapped[float | None] = mapped_column(Numeric(12, 3), nullable=True)
    category_sd_id: Mapped[str | None] = mapped_column(String, nullable=True)
    group_sd_id: Mapped[str | None] = mapped_column(String, nullable=True)
    brand_sd_id: Mapped[str | None] = mapped_column(String, nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocMovement(Base):
    """Перемещение товара между складами SalesDoc (getMovement).

    Списанием оно не является — у документа два склада, «откуда» и «куда», а
    статьи затрат нет. Для товарного баланса это важно: перемещение не меняет
    общий остаток, но меняет остаток каждого склада, и без него расклад по
    складам не сходится. Сумм в документе нет, только количество."""

    __tablename__ = "salesdoc_movements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    from_store_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    from_store_name: Mapped[str | None] = mapped_column(String, nullable=True)
    to_store_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    to_store_name: Mapped[str | None] = mapped_column(String, nullable=True)
    qty: Mapped[float] = mapped_column(Numeric(14, 3), default=0)
    positions: Mapped[int] = mapped_column(Integer, default=0)
    code_1c: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocMovementLine(Base):
    """Товарная строка перемещения: что именно и сколько переехало."""

    __tablename__ = "salesdoc_movement_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    movement_sd_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    product_sd_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    product_code_1c: Mapped[str | None] = mapped_column(String, nullable=True)
    product_name: Mapped[str | None] = mapped_column(String, nullable=True)
    qty: Mapped[float] = mapped_column(Numeric(14, 3), default=0)


class SalesDocAgent(Base):
    """Справочник агентов SalesDoc с признаком «работает сейчас».

    Признак active — не украшение: деактивированного агента SalesDoc вычёркивает
    из выгрузки вместе со всей его историей продаж, а его точки остаются без
    хозяина. В дебиторке колонка «агент» без этого признака бесполезна:
    непонятно, кому ставить задачу по долгу."""

    __tablename__ = "salesdoc_agents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String, default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocSyncState(Base):
    """Состояние синхронизации зеркала: когда последний раз обновляли и как.

    kind — 'orders' | 'payments'. Хранит момент последней полной выгрузки и
    последней догрузки изменений, чтобы дельту брать с нужной точки.
    """

    __tablename__ = "salesdoc_sync_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    kind: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    last_full_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_delta_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    rows: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(String, nullable=True)


class SalesDocDiffSeen(Base):
    """Когда расхождение по точке впервые появилось в списке сверки.

    Ни 1С, ни SalesDoc момента «разъехалось» не знают — его видит только сам
    список. Запоминаем первое появление, чтобы сортировать сверку по свежести:
    новые проблемы сверху, застарелые внизу. Когда расхождение уходит, запись
    удаляется — повторное появление считается новым событием.
    """

    __tablename__ = "salesdoc_diff_seen"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    # «org:ключ точки» — по фирмам списки разные, событие тоже своё у каждой.
    key: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocClientFirm(Base):
    """Фирма точки SalesDoc, заданная вручную.

    Обычно фирму точки портал выводит по складам её реализаций. Но SalesDoc
    отдаёт через API не все документы (см. docs/SD_НЕВИДИМЫЕ_ДОКУМЕНТЫ.md): у
    части точек заказов не видно вовсе, и тогда фирму вычислить нечем — такие
    строки показывались в обеих фирмах сразу (вся клиентура Инновейв лезла в
    список Хайджин). Ручная привязка перекрывает догадку и работает независимо
    от того, починит ли SalesDoc выдачу.
    """

    __tablename__ = "salesdoc_client_firms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sd_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    organization: Mapped[str] = mapped_column(String, nullable=False)
    set_by: Mapped[str | None] = mapped_column(String, nullable=True)
    set_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SalesDocClientLink(Base):
    """Ручная связка контрагента 1С с клиентом SalesDoc (по SD_id).

    Когда имена в системах не совпадают (латиница/кириллица, сокращения),
    пользователь связывает точки вручную — сверка честно склеивает их.
    """

    __tablename__ = "salesdoc_client_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_1c: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    sd_id: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TaxOperation(Base):
    """Операция налогового контура (черновик, отдельно от управленки).

    Налоговая база (1С ред. 1.7) выгружается Эрмеком отдельными файлами.
    Смешивать их с управленческими таблицами нельзя — задвоятся деньги и
    продажи, поэтому весь налоговый контур живёт в одной своей таблице.
    kind: sale (строка реализации) | return (возврат) | cash_in (ПКО) |
    cash_out (РКО)."""

    __tablename__ = "tax_operations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    counterparty: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_total: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    warehouse: Mapped[str | None] = mapped_column(String, nullable=True)
    product: Mapped[str | None] = mapped_column(String, nullable=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    # Вид операции кассы («Выдача подотчётнику», «Оплата от покупателя»…) —
    # по нему деньги раскладываются на подотчёт/зарплату/инкассацию/клиентов.
    operation: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # Из какого файла приехала строка («Приходный кассовый ордер», «ПП
    # входящее», …). В старом пакете на каждый вид приходился ровно один файл,
    # и замена шла по виду. В новом на один вид их несколько — ПКО, ПП
    # входящее и платёжный ордер поступления все дают cash_in, — и замена по
    # виду стирала бы предыдущий файл. Поэтому снапшот заменяется по паре
    # «вид + источник».
    source: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # GUID документа 1С: в новом формате есть у всех документов, и это точный
    # ключ сверки налоговой с управленкой вместо совпадения по дате и сумме.
    doc_guid: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # Счёт учёта строки. Без него в остатках товаров оказывались бензин,
    # дизтопливо и офисная мебель: в налоговой базе они приходуются тем же
    # документом «Поступление товары», что и подгузники, и по одному
    # количеству их не отличить.
    account: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    # Комментарий документа. В нём бухгалтер вписывает номера документов
    # управленки, которые этот налоговый документ покрывает: «0000-000760/
    # 0000-000761». Это единственная прямая связь между контурами — GUID у
    # баз свои, контрагенты разные, а номера проставлены руками.
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    # Номер и дата счёта-фактуры (ЭСФ) реализации — из полей «Номер бланка
    # СФ» и «Дата СФ». Реализация юрлицу без номера — ЭСФ не выписан или
    # номер не внесён; один номер у двух реализаций — ошибка в одной из них.
    esf_number: Mapped[str | None] = mapped_column(String, nullable=True)
    esf_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TaxClientLink(Base):
    """Связка контрагентов налоговой базы и управленки — парами, без
    ограничения направления.

    Дробление бывает в обе стороны: Байго Трейд в налоговой проведён шестью
    юрлицами (много НАЛ → один УПР), а Императив — одно налоговое юрлицо, за
    которым в управленке несколько точек Алдей (один НАЛ → много УПР). Поэтому
    храним пары: у налогового имени может быть несколько управленческих и
    наоборот. Сводки склеивают обороты, сверка ищет пару среди связанных.
    """

    __tablename__ = "tax_client_pairs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tax_name: Mapped[str] = mapped_column(String, nullable=False, index=True)
    upr_name: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ContourEvent(Base):
    """Расхождение между базами 1С: документ, у которого нет пары в другой.

    Портал сверяет контуры каждый раз заново, и картинка «сейчас» ничего не
    помнит: документ появился без пары, через месяц бухгалтер провёл его во
    второй базе — и расхождение исчезло, будто его не было. Здесь оно
    остаётся событием: когда замечено, когда закрылось, кто счёл нормой.
    Так «ничего не забываем» перестаёт зависеть от того, кто и когда открыл
    страницу.

    Ключ — фирма, вид документа, сторона и сам документ. Пропал из списка
    непарных (нашлась пара) — событие закрывается, но не стирается: повтор
    той же истории будет виден как повтор.
    """

    __tablename__ = "contour_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    organization: Mapped[str] = mapped_column(String, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, index=True)  # sale|return|writeoff|purchase
    side: Mapped[str] = mapped_column(String, nullable=False, index=True)  # upr|tax
    doc_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    doc_number: Mapped[str | None] = mapped_column(String, nullable=True)
    party: Mapped[str | None] = mapped_column(String, nullable=True)
    qty: Mapped[float | None] = mapped_column(Numeric(14, 3), nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    # Дыра или хвост на момент, когда событие завели: хвост — обычное
    # отставание, дыра — пропуск внутри закрытого периода.
    gap: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    # Заполняется, когда документ нашёл пару: расхождение закрылось само.
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # «Это норма» — отметка человека, чтобы список не мозолил глаза.
    acked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    acked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    # Подсказка сверки: документ без пары повторяет другой документ той же
    # базы («№124 от 16.09.2026») — тогда это не пропуск, а дубль, и
    # разбирается он в своей базе.
    hint: Mapped[str | None] = mapped_column(String, nullable=True)
    # Задача для бухгалтера: расхождение, которое надо закрыть, а не
    # справочный хвост. Считается при каждом пересчёте журнала.
    is_task: Mapped[bool | None] = mapped_column(Boolean, nullable=True, index=True)
    # «Внесла» — бухгалтер говорит, что исправила. Задача не закрывается:
    # закроет её следующая выгрузка, если расхождение и правда ушло.
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    claimed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    # Сообщение о задаче в Telegram — его бот правит, когда задача закрылась.
    tg_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Сообщение-вопрос «напишите причину» после кнопки «Не нужно».
    tg_prompt_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Сообщение о задаче уже переписано на «закрыто» — второй раз не трогаем.
    tg_closed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)


class AppMigration(Base):
    """Отметка о выполненной разовой правке данных.

    Недостающие колонки досоздаются при каждом старте (это дёшево), а вот
    переписывание уже загруженных строк гонять на каждом запуске нельзя:
    оно читает таблицу продаж целиком. Отметка здесь означает «эта правка
    прошла» — и больше портал к ней не возвращается.
    """

    __tablename__ = "app_migrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    applied_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ImportLog(Base):
    """Журнал загрузок Excel — кто, когда и что импортировал."""

    __tablename__ = "import_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    added: Mapped[int] = mapped_column(Integer, default=0)
    skipped: Mapped[int] = mapped_column(Integer, default=0)
    errors_count: Mapped[int] = mapped_column(Integer, default=0)
    replace_period: Mapped[bool] = mapped_column(Boolean, default=False)
    # SHA-256 содержимого файла — автоприём не обрабатывает один файл дважды
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    # Заголовки колонок файла — заполняются для выгрузок, которые портал пока
    # не грузит. Без импортёра файл исчезает бесследно, и написать импортёр
    # не по чему: структуру видно только изнутри файла. Колонки в журнале
    # снимают эту слепоту, не сохраняя сам файл.
    columns: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship()


class ViolationAck(Base):
    """Принятые (закрытые) нарушения контроля."""

    __tablename__ = "violation_acks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    vhash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship()


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    direction: Mapped[Direction] = mapped_column(
        Enum(Direction), default=Direction.outgoing, nullable=False
    )
    status: Mapped[Status] = mapped_column(
        Enum(Status), default=Status.planned, nullable=False
    )
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    counterparty: Mapped[str | None] = mapped_column(String, nullable=True)
    category: Mapped[str | None] = mapped_column(String, nullable=True)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    # Счёт/касса, через который проходят деньги. Пусто — счёт не указан
    # (такой платёж попадает в прогноз, но не меняет остаток ни одного счёта).
    account_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    # Перевод между своими счетами — пара платежей (расход с одного счёта,
    # приход на другой) с общим transfer_id. Правка и удаление — парой.
    transfer_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    creator: Mapped["User"] = relationship(back_populates="payments")


class CashAccount(Base):
    """Счёт или касса для казначейства платёжного календаря.

    Остаток = начальный остаток на дату + оплаченные приходы − оплаченные
    расходы по этому счёту начиная с этой даты."""

    __tablename__ = "cash_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    kind: Mapped[str] = mapped_column(String(8), default="bank", nullable=False)  # bank|cash
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    opening_balance: Mapped[float] = mapped_column(Numeric(14, 2), default=0, nullable=False)
    opening_date: Mapped[date] = mapped_column(Date, nullable=False)
    # Курс к сому для «Итого» и прогноза. Пусто — примерный курс по
    # умолчанию (DEFAULT_RATES), на карточке это видно.
    rate: Mapped[float | None] = mapped_column(Numeric(12, 4), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ---------- Согласование платежей ----------
#
# Заявка на платёж проходит цепочку: черновик → проверка бухгалтера →
# согласование руководителя → утверждена (ждёт оплаты) → оплачена → сверена
# с фактом из 1С. Каждый шаг пишется в историю (PaymentRequestEvent), ничего
# не удаляется. Статус хранится строкой, а не Enum: список статусов будет
# расти, а менять тип Enum в Postgres на живой базе больно.


class RequestStatus(str, enum.Enum):
    draft = "draft"            # черновик
    review = "review"          # на проверке у бухгалтера
    approval = "approval"      # на согласовании
    approved = "approved"      # утверждена, ждёт оплаты
    paid = "paid"              # оплачена
    reconciled = "reconciled"  # оплата найдена в 1С
    rejected = "rejected"      # отклонена
    cancelled = "cancelled"    # отменена инициатором


class PaymentRequest(Base):
    __tablename__ = "payment_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, default=DEFAULT_ORG, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="KGS", nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    counterparty: Mapped[str] = mapped_column(String, nullable=False, index=True)
    counterparty_guid: Mapped[str | None] = mapped_column(String, nullable=True)
    article: Mapped[str | None] = mapped_column(String, nullable=True, index=True)  # статья ДДС
    method: Mapped[str] = mapped_column(String(8), default="bank", nullable=False)  # bank|cash|card
    basis: Mapped[str | None] = mapped_column(String, nullable=True)   # счёт/договор: номер и дата
    purpose: Mapped[str | None] = mapped_column(String, nullable=True)  # назначение платежа
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default=RequestStatus.draft.value,
                                        nullable=False, index=True)

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    checked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    paid_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    paid_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    paid_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    paid_doc: Mapped[str | None] = mapped_column(String, nullable=True)  # номер платёжки/РКО
    decision_comment: Mapped[str | None] = mapped_column(String, nullable=True)
    # Найденная в выгрузке 1С оплата — заявка «в учёте».
    expense_id: Mapped[int | None] = mapped_column(ForeignKey("expenses.id"), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    creator: Mapped["User"] = relationship(foreign_keys=[created_by])
    checker: Mapped["User | None"] = relationship(foreign_keys=[checked_by])
    approver: Mapped["User | None"] = relationship(foreign_keys=[approved_by])
    payer: Mapped["User | None"] = relationship(foreign_keys=[paid_by])
    events: Mapped[list["PaymentRequestEvent"]] = relationship(
        back_populates="request", cascade="all, delete-orphan",
        order_by="PaymentRequestEvent.id",
    )
    files: Mapped[list["PaymentRequestFile"]] = relationship(
        back_populates="request", cascade="all, delete-orphan",
        order_by="PaymentRequestFile.id",
    )


class PaymentRequestEvent(Base):
    """История заявки: кто, когда, что сделал и с каким комментарием."""

    __tablename__ = "payment_request_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_id: Mapped[int] = mapped_column(
        ForeignKey("payment_requests.id"), nullable=False, index=True
    )
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(24), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    request: Mapped["PaymentRequest"] = relationship(back_populates="events")
    user: Mapped["User | None"] = relationship()


class PaymentRequestFile(Base):
    """Вложение к заявке (счёт, договор, платёжка). Хранится в базе: диск на
    хостинге не переживает редеплой, а документы терять нельзя."""

    __tablename__ = "payment_request_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_id: Mapped[int] = mapped_column(
        ForeignKey("payment_requests.id"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String, nullable=False)
    content_type: Mapped[str] = mapped_column(String, default="application/octet-stream")
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), default="basis", nullable=False)  # basis|payment
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    request: Mapped["PaymentRequest"] = relationship(back_populates="files")


class ApprovalSettings(Base):
    """Правила согласования по фирме. Одна строка на организацию; 'all' —
    значения по умолчанию для фирм без своей строки."""

    __tablename__ = "approval_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    # До этой суммы бухгалтер может утвердить заявку сам, без руководителя.
    accountant_limit: Mapped[float] = mapped_column(Numeric(14, 2), default=0, nullable=False)
    # Неснижаемый остаток денег: если после оплаты остаток на счетах фирмы
    # падает ниже, заявка помечается предупреждением.
    cash_cushion: Mapped[float] = mapped_column(Numeric(14, 2), default=0, nullable=False)
    # Обязательно ли вложение (счёт/договор) для отправки на согласование.
    require_basis_file: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class TaskBotSettings(Base):
    """Настройки задач бухгалтерии в Telegram. Одна строка на портал.

    Бот пишет в группу бухгалтерии: присылает новые расхождения между
    управленкой и налоговой с кнопками и держит закреплённый список задач,
    в котором закрытые зачёркиваются. Закрывает задачу не кнопка, а
    следующая выгрузка: расхождение ушло — задача выполнена."""

    __tablename__ = "task_bot_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    chat_id: Mapped[str | None] = mapped_column(String, nullable=True)
    chat_title: Mapped[str | None] = mapped_column(String, nullable=True)
    # Код для команды /bind в группе: так бот узнаёт, какая группа наша.
    bind_code: Mapped[str | None] = mapped_column(String, nullable=True)
    bot_username: Mapped[str | None] = mapped_column(String, nullable=True)
    # Адрес портала для ссылок в сообщениях и для вебхука Telegram.
    portal_url: Mapped[str | None] = mapped_column(String, nullable=True)
    # Закреплённый список задач и день, на который он собран: с новым днём
    # бот заводит новый список, а вчерашний остаётся в истории чата.
    list_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    list_day: Mapped[date | None] = mapped_column(Date, nullable=True)
    list_text: Mapped[str | None] = mapped_column(String, nullable=True)
    # С какой даты документы и оплаты считаются задачами. Всё, что раньше, —
    # история, которую разбирают отдельно, а не поток уведомлений.
    control_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Фирмы через запятую, по каждой проверке отдельно: остатки Hygiene в
    # налоговой законно расходятся до проведения ККМ, оплаты — нет.
    stock_orgs: Mapped[str | None] = mapped_column(String, nullable=True)
    payment_orgs: Mapped[str | None] = mapped_column(String, nullable=True)
    doc_orgs: Mapped[str | None] = mapped_column(String, nullable=True)
    # Зарплата и подотчёт — не сверка двух баз, а срок внутри каждой: деньги
    # выданы, отчёта нет; выплачено без начисления. Поэтому своя галочка,
    # не завязанная на «Оплаты» и на налоговый журнал. Пусто (NULL) — все
    # фирмы: так проверка включается и на уже развёрнутой базе.
    staff_orgs: Mapped[str | None] = mapped_column(String, nullable=True)
    # Кто отвечает: за управленку, за налоговую, и кому эскалация.
    upr_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    nal_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    # Зарплату и подотчёт ведёт свой человек: выплаты без начисления и
    # подотчёт без отчёта — ему, а не ответственному за базу. Пусто —
    # ответственный той базы, где найдено.
    salary_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    # Склад Хайджин в Оше: перемещения под продажи Инновейва ошским магазинам.
    # Пусто — ответственный за управленку.
    osh_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    # QR-оплаты из отчёта банка, которых нет в налоговой. Пусто —
    # ответственный за налоговую.
    qr_tax_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    # Входящие оплаты в управленке (оплаты покупателей, QR, поступления по
    # выписке) ведёт свой человек — для фирм из upr_in_orgs. Пусто (NULL) —
    # все фирмы; человек не выбран — ответственный за управленку.
    upr_in_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    upr_in_orgs: Mapped[str | None] = mapped_column(String, nullable=True)
    owner_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    escalate_days: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    # Сколько дней документ может догонять вторую базу, прежде чем стать
    # задачей: «день в день» значит 1.
    grace_days: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # Соответствие названий товара в налоговой и управленке, по строке
    # «налоговое = управленческое».
    item_aliases: Mapped[str | None] = mapped_column(String, nullable=True)
    # Один покупатель — разные контрагенты в базах, по строке «в налоговой =
    # в управленке»: Байго в налоговой работает через ИП. NULL — связки по
    # умолчанию (reconcile.DEFAULT_PARTY_ALIASES), пустая строка — никаких.
    party_aliases: Mapped[str | None] = mapped_column(String, nullable=True)
    last_digest_day: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_scan_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class BankTxn(Base):
    """Операция из выписки банка (PDF «Выписка по счету …»).

    Третий источник для денег по счёту: каждая операция должна быть и в
    управленке, и в налоговой. Выписки загружают за период, периоды
    пересекаются — строка одна на ключ (счёт, документ банка, дата, суммы).
    """

    __tablename__ = "bank_txns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    organization: Mapped[str] = mapped_column(String, nullable=False, index=True)
    account: Mapped[str] = mapped_column(String, nullable=False)
    bank: Mapped[str | None] = mapped_column(String, nullable=True)
    currency: Mapped[str | None] = mapped_column(String, nullable=True)
    doc: Mapped[str | None] = mapped_column(String, nullable=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    # Ушло со счёта (оборот Дт) и пришло на счёт (оборот Кт).
    amount_out: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    amount_in: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    party: Mapped[str | None] = mapped_column(String, nullable=True)
    party_inn: Mapped[str | None] = mapped_column(String, nullable=True)
    purpose: Mapped[str | None] = mapped_column(String, nullable=True)
    is_qr: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class QrPayment(Base):
    """QR-оплата из отчёта банка (кабинет SHOP_OWNER, «Оплата прошла»).

    Две базы 1С сверяются между собой, и оплату, которой нет ни в одной, не
    видит никто: три QR вечера 26.10 на 7 182 сом не внесли ни управленка, ни
    налоговая, и сверка баз молчала. Отчёт банка — то, что пришло на счёт на
    самом деле, третий источник. Отчёты выгружают за период, периоды
    пересекаются — строка одна на транзакцию банка.
    """

    __tablename__ = "qr_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    organization: Mapped[str] = mapped_column(String, nullable=False, index=True)
    txn_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[str | None] = mapped_column(String, nullable=True)
    method: Mapped[str | None] = mapped_column(String, nullable=True)
    point: Mapped[str | None] = mapped_column(String, nullable=True)
    comment: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class BCProjectMark(Base):
    """Ручные отметки по проекту Blue Carbon: что в 1С не видно.

    Поставку 1С показывает реализацией, а монтаж — только расходами на
    объект: закончен ли он, не скажет ни одна проводка. Здесь это отмечает
    человек — «установлено такого-то», «монтаж не нужен», — и отметка
    перекрывает догадку по 1С. Ключ — имя проекта, как его отдаёт страница
    (покупатель или объект в 1С)."""

    __tablename__ = "bc_project_marks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    # done — поставлено; пусто — смотреть 1С.
    delivery: Mapped[str | None] = mapped_column(String, nullable=True)
    delivered_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    # done — установлено, progress — идёт, not_needed — не нужен; пусто — 1С.
    install: Mapped[str | None] = mapped_column(String, nullable=True)
    installed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    # Условия оплаты. Без них просрочка считается по общему правилу —
    # месяц после последней отгрузки; со сроком — от этой даты; с графиком
    # (рассрочка) — по каждому платежу графика. График — JSON-список
    # [{"date": "2027-01-15", "amount": 500000, "note": "2-й платёж"}]:
    # плановые оплаты покупателя нарастающим итогом против фактических.
    pay_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    pay_plan: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String, nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
