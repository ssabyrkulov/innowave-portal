import { useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../api'
import { STATUS_LABELS, formatDateRu, formatMoney, toISODate } from '../utils'

// Платёж с наступившей датой, который так и не отметили оплаченным, —
// фактически просрочен, даже если в базе у него статус «план».
export function effectiveStatus(p, todayISO) {
  if (p.status === 'planned' && p.due_date < todayISO) return 'overdue'
  return p.status
}

function addDays(iso, n) {
  const [y, m, d] = iso.split('-').map(Number)
  return toISODate(new Date(y, m - 1, d + n))
}

function readLocal(key, fallback) {
  try {
    const v = localStorage.getItem(key)
    return v == null ? fallback : v
  } catch {
    return fallback
  }
}

function writeLocal(key, value) {
  try {
    if (value == null) localStorage.removeItem(key)
    else localStorage.setItem(key, value)
  } catch {
    /* приватный режим — просто не запоминаем */
  }
}

const sign = (p) => (p.direction === 'incoming' ? 1 : -1)

export function addDaysISO(iso, n) {
  return addDays(iso, n)
}

// Прогноз остатка по дням. Оплаченные платежи уже сидят в стартовом остатке,
// поэтому берём только неоплаченные. Просроченные (дата прошла, не оплачены)
// по умолчанию считаем сегодняшними — они никуда не делись.
export function computeForecast(payments, start, horizon, withOverdue = true, rates = { KGS: 1 }) {
  const todayISO = toISODate(new Date())
  const endISO = addDays(todayISO, horizon - 1)
  const planned = payments.filter((p) => p.status !== 'paid')
  // Валютные платежи пересчитываем в сомы по курсу счёта той же валюты;
  // если такого счёта нет — курса не знаем и в прогноз не берём.
  const rateOf = (p) => rates[p.currency || 'KGS']
  const foreign = planned.filter((p) => rateOf(p) == null)
  const kgs = planned
    .filter((p) => rateOf(p) != null)
    .map((p) => ({ ...p, amountKgs: Number(p.amount) * rateOf(p), late: p.due_date < todayISO }))
  const overdue = kgs.filter((p) => p.due_date < todayISO)
  const inHorizon = kgs.filter((p) => p.due_date >= todayISO && p.due_date <= endISO)

  const byDay = {}
  const put = (iso, p) => (byDay[iso] ||= []).push(p)
  if (withOverdue) overdue.forEach((p) => put(todayISO, p))
  inHorizon.forEach((p) => put(p.due_date, p))

  const days = []
  let bal = start
  let min = { value: start, date: todayISO }
  let gap = null
  let totIn = 0
  let totOut = 0
  for (let i = 0; i < horizon; i++) {
    const iso = addDays(todayISO, i)
    const ops = byDay[iso] || []
    let dIn = 0
    let dOut = 0
    for (const p of ops) {
      if (p.direction === 'incoming') dIn += p.amountKgs
      else dOut += p.amountKgs
    }
    bal += dIn - dOut
    totIn += dIn
    totOut += dOut
    if (bal < min.value) min = { value: bal, date: iso }
    if (!gap && bal < 0) gap = { date: iso, value: bal }
    days.push({ iso, ops, dIn, dOut, bal })
  }
  const overdueSum = overdue.reduce((s, p) => s + sign(p) * p.amountKgs, 0)
  return { days, min, gap, totIn, totOut, end: bal, endISO, overdue, overdueSum, foreign }
}

// Итого в сомах: валютные счета — по курсу счёта (balance_kgs с сервера).
export function accountsTotal(accounts) {
  return accounts.reduce((s, a) => s + Number(a.balance_kgs ?? a.balance), 0)
}

export function ratesFromAccounts(accounts) {
  const rates = { KGS: 1 }
  for (const a of accounts) if (a.rate) rates[a.currency] = Number(a.rate)
  return rates
}

// ---------------------------------------------------------------- Список

const LIST_FILTERS = [
  { key: 'upcoming', label: 'Предстоящие' },
  { key: 'overdue', label: 'Просроченные' },
  { key: 'paid', label: 'Оплаченные' },
  { key: 'all', label: 'Все' },
]

export function PaymentsList({ payments, accounts = [], canEdit, onEdit, onDelete, onMarkPaid }) {
  const accName = Object.fromEntries(accounts.map((a) => [a.id, a.name]))
  const showAcc = accounts.length > 0
  const todayISO = toISODate(new Date())
  const [filter, setFilter] = useState('upcoming')
  const [direction, setDirection] = useState('all')
  const [query, setQuery] = useState('')

  const counts = useMemo(() => {
    const c = { upcoming: 0, overdue: 0, paid: 0, all: payments.length }
    for (const p of payments) {
      const st = effectiveStatus(p, todayISO)
      if (st === 'overdue') c.overdue++
      else if (st === 'paid') c.paid++
      else c.upcoming++
    }
    return c
  }, [payments, todayISO])

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase()
    const list = payments.filter((p) => {
      const st = effectiveStatus(p, todayISO)
      if (filter === 'upcoming' && st !== 'planned') return false
      if (filter === 'overdue' && st !== 'overdue') return false
      if (filter === 'paid' && st !== 'paid') return false
      if (direction !== 'all' && p.direction !== direction) return false
      if (q) {
        const hay = `${p.title} ${p.counterparty || ''} ${p.category || ''} ${p.note || ''}`
        if (!hay.toLowerCase().includes(q)) return false
      }
      return true
    })
    // Оплаченные интереснее с конца, остальные — по ближайшей дате.
    list.sort((a, b) =>
      filter === 'paid'
        ? b.due_date.localeCompare(a.due_date)
        : a.due_date.localeCompare(b.due_date)
    )
    return list
  }, [payments, filter, direction, query, todayISO])

  const totIn = rows.filter((p) => p.direction === 'incoming').reduce((s, p) => s + Number(p.amount), 0)
  const totOut = rows.filter((p) => p.direction === 'outgoing').reduce((s, p) => s + Number(p.amount), 0)

  return (
    <div className="pv">
      <div className="pv-toolbar">
        <div className="pv-seg">
          {LIST_FILTERS.map((f) => (
            <button
              key={f.key}
              className={`pv-seg-btn ${filter === f.key ? 'active' : ''} ${
                f.key === 'overdue' && counts.overdue ? 'pv-seg-alert' : ''
              }`}
              onClick={() => setFilter(f.key)}
            >
              {f.label} <span className="pv-count">{counts[f.key]}</span>
            </button>
          ))}
        </div>
        <select value={direction} onChange={(e) => setDirection(e.target.value)}>
          <option value="all">Приход и расход</option>
          <option value="incoming">Только приход</option>
          <option value="outgoing">Только расход</option>
        </select>
        <input
          className="pv-search"
          placeholder="Поиск: название, контрагент, статья"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Дата</th>
              <th>Платёж</th>
              <th>Статья</th>
              {showAcc && <th>Счёт</th>}
              <th className="num">Приход</th>
              <th className="num">Расход</th>
              <th>Статус</th>
              {canEdit && <th />}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr>
                <td colSpan={(canEdit ? 7 : 6) + (showAcc ? 1 : 0)} className="muted center">
                  Платежей нет
                </td>
              </tr>
            )}
            {rows.map((p) => {
              const st = effectiveStatus(p, todayISO)
              const cur = p.currency === 'KGS' ? false : p.currency
              return (
                <tr key={p.id} className={st === 'overdue' ? 'pv-row-overdue' : ''}>
                  <td className="nowrap">{formatDateRu(p.due_date)}</td>
                  <td>
                    <div className="pv-title">{p.title}</div>
                    {(p.counterparty || p.note) && (
                      <div className="pv-sub">
                        {[p.counterparty, p.note].filter(Boolean).join(' · ')}
                      </div>
                    )}
                  </td>
                  <td className="pv-sub">{p.category || '—'}</td>
                  {showAcc && <td className="pv-sub">{accName[p.account_id] || '—'}</td>}
                  <td className="num pos">
                    {p.direction === 'incoming' ? formatMoney(p.amount, cur) : ''}
                  </td>
                  <td className="num neg">
                    {p.direction === 'outgoing' ? formatMoney(p.amount, cur) : ''}
                  </td>
                  <td>
                    <span className={`badge badge-${st}`}>{STATUS_LABELS[st]}</span>
                  </td>
                  {canEdit && (
                    <td className="nowrap pv-actions">
                      {st !== 'paid' && (
                        <button
                          className="btn btn-sm"
                          title="Отметить оплаченным"
                          onClick={() => onMarkPaid(p)}
                        >
                          ✓ Оплачен
                        </button>
                      )}
                      <button className="btn btn-sm" title="Изменить" onClick={() => onEdit(p)}>
                        ✎
                      </button>
                      <button
                        className="btn btn-sm btn-danger"
                        title="Удалить"
                        onClick={() => onDelete(p)}
                      >
                        🗑
                      </button>
                    </td>
                  )}
                </tr>
              )
            })}
          </tbody>
          {rows.length > 0 && (
            <tfoot>
              <tr>
                <td colSpan={showAcc ? 4 : 3}>Итого: {rows.length}</td>
                <td className="num pos">{formatMoney(totIn, false)}</td>
                <td className="num neg">{formatMoney(totOut, false)}</td>
                <td colSpan={canEdit ? 2 : 1}>
                  Сальдо: <b>{formatMoney(totIn - totOut, false)}</b>
                </td>
              </tr>
            </tfoot>
          )}
        </table>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------- Прогноз

const HORIZONS = [30, 60, 90, 180]
const START_KEY = 'cash-forecast-start'
const HORIZON_KEY = 'cash-forecast-horizon'

export function CashForecast({ payments, accounts = [], canEdit = false, onMarkPaid, onEdit, onDelete }) {
  const todayISO = toISODate(new Date())
  const [snapshot, setSnapshot] = useState(null)
  const [manualStart, setManualStart] = useState(() => readLocal(START_KEY, ''))
  const [horizon, setHorizon] = useState(() => Number(readLocal(HORIZON_KEY, 60)) || 60)
  const [withOverdue, setWithOverdue] = useState(true)
  const [accountId, setAccountId] = useState('all')

  useEffect(() => {
    api.cashBalances().then(setSnapshot).catch(() => setSnapshot(null))
  }, [])

  const account = accounts.find((a) => String(a.id) === String(accountId))
  const manual = !account && manualStart !== '' && !Number.isNaN(Number(manualStart))
  const fromAccounts = !account && !manual && accounts.length > 0
  const start = account
    ? Number(account.balance_kgs ?? account.balance)
    : manual
      ? Number(manualStart)
      : fromAccounts
        ? accountsTotal(accounts)
        : Number(snapshot?.total || 0)
  const scoped = account ? payments.filter((p) => p.account_id === account.id) : payments
  const endISO = addDays(todayISO, horizon - 1)

  const model = useMemo(
    () => computeForecast(scoped, start, horizon, withOverdue, ratesFromAccounts(accounts)),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [scoped, start, horizon, withOverdue, accounts]
  )


  function changeStart(v) {
    setManualStart(v)
    writeLocal(START_KEY, v === '' ? null : v)
  }
  function changeHorizon(v) {
    setHorizon(v)
    writeLocal(HORIZON_KEY, String(v))
  }

  const opDays = model.days.filter((d) => d.ops.length)

  return (
    <div className="pv">
      <div className="pv-toolbar">
        {accounts.length > 0 && (
          <select value={accountId} onChange={(e) => setAccountId(e.target.value)}>
            <option value="all">Все счета</option>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
        )}
        {!account && (
          <label className="pv-start">
            Остаток на сегодня, сом
            <input
              type="number"
              step="any"
              placeholder={String(Math.round(fromAccounts ? accountsTotal(accounts) : snapshot?.total || 0))}
              value={manualStart}
              onChange={(e) => changeStart(e.target.value)}
            />
          </label>
        )}
        <span className="pv-sub">
          {account ? (
            (account.currency !== 'KGS'
              ? `${formatMoney(account.balance, account.currency)} по курсу ${account.rate} = ${formatMoney(account.balance_kgs, 'сом')}; `
              : '') +
            `остаток счёта: начальный ${formatMoney(account.opening_balance, false)} на ${formatDateRu(
              account.opening_date
            )} + оплаченные платежи; в прогнозе только платежи этого счёта`
          ) : manual ? (
            <>
              введён вручную ·{' '}
              <button className="link-btn" onClick={() => changeStart('')}>
                {accounts.length ? 'взять по счетам' : 'взять из 1С'}
              </button>
            </>
          ) : fromAccounts ? (
            `сумма остатков по счетам (${accounts.length} шт.)` +
            accounts
              .filter((a) => a.currency !== 'KGS')
              .map((a) => `; ${a.name} в сомах по курсу ${a.rate}`)
              .join('')
          ) : snapshot?.updated_at ? (
            `деньги на счетах и в кассах по 1С на ${formatDateRu(snapshot.updated_at)}`
          ) : (
            'остатков из 1С нет — введите сумму вручную'
          )}
        </span>
        <div className="pv-seg pv-right">
          {HORIZONS.map((h) => (
            <button
              key={h}
              className={`pv-seg-btn ${horizon === h ? 'active' : ''}`}
              onClick={() => changeHorizon(h)}
            >
              {h} дн.
            </button>
          ))}
        </div>
      </div>

      <div className="summary-bar pv-kpis">
        <Kpi label="Старт" value={formatMoney(Math.round(start), false)} />
        <Kpi label={`Поступит за ${horizon} дн.`} value={formatMoney(model.totIn, false)} cls="summary-in" />
        <Kpi label={`Спишется за ${horizon} дн.`} value={formatMoney(model.totOut, false)} cls="summary-out" />
        <Kpi
          label={`Остаток на ${formatDateRu(endISO)}`}
          value={formatMoney(Math.round(model.end), false)}
          cls={model.end < 0 ? 'summary-out' : ''}
        />
        <Kpi
          label="Минимальный остаток"
          value={formatMoney(Math.round(model.min.value), false)}
          sub={formatDateRu(model.min.date)}
          cls={model.min.value < 0 ? 'summary-out' : ''}
        />
        <Kpi
          label="Первый кассовый разрыв"
          value={model.gap ? formatDateRu(model.gap.date) : 'нет'}
          sub={model.gap ? `не хватит ${formatMoney(Math.round(-model.gap.value), false)} сом` : 'денег хватает'}
          cls={model.gap ? 'summary-out pv-kpi-alert' : 'summary-in'}
        />
      </div>

      {model.overdue.length > 0 && (
        <div className="pv-note">
          <label>
            <input
              type="checkbox"
              checked={withOverdue}
              onChange={(e) => setWithOverdue(e.target.checked)}
            />{' '}
            Учитывать просроченные ({model.overdue.length} шт., сальдо{' '}
            {formatMoney(model.overdueSum)}) как сегодняшние
          </label>
          <span className="pv-sub">
            Платежи с прошедшей датой, которые не отмечены оплаченными. Прошёл — «✓ Оплачен». Ещё
            предстоит — ✎ и новая дата. Тестовый или ошибочный — 🗑.
          </span>
          <div className="pv-overdue">
            {[...model.overdue]
              .sort((a, b) => a.due_date.localeCompare(b.due_date))
              .map((p) => (
                <div key={p.id} className="tr-li">
                  <span className="tr-li-date neg">{formatDateRu(p.due_date)}</span>
                  <span className="tr-li-title">
                    {p.title}
                    {p.counterparty ? <span className="pv-sub"> · {p.counterparty}</span> : null}
                  </span>
                  <span className={`tr-li-amt ${p.direction === 'incoming' ? 'pos' : 'neg'}`}>
                    {p.direction === 'incoming' ? '+' : '−'}
                    {formatMoney(p.amount, p.currency === 'KGS' ? false : p.currency)}
                  </span>
                  {canEdit && (
                    <span className="nowrap pv-actions">
                      <button className="btn btn-sm" onClick={() => onMarkPaid(p)}>
                        ✓ Оплачен
                      </button>
                      <button className="btn btn-sm" title="Изменить дату или сумму" onClick={() => onEdit(p)}>
                        ✎
                      </button>
                      <button className="btn btn-sm btn-danger" title="Удалить" onClick={() => onDelete(p)}>
                        🗑
                      </button>
                    </span>
                  )}
                </div>
              ))}
          </div>
        </div>
      )}
      {model.foreign.length > 0 && (
        <div className="pv-note pv-sub">
          Не учтены {model.foreign.length} плановых платежей в валюте без счёта в этой валюте — для
          них не известен курс. Заведите счёт в этой валюте с курсом, и они попадут в прогноз.
        </div>
      )}

      <ForecastChart days={model.days} />

      <h3 className="pv-h">Движение по дням</h3>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Дата</th>
              <th>Платежи</th>
              <th className="num">Приход</th>
              <th className="num">Расход</th>
              <th className="num">Остаток на конец дня</th>
            </tr>
          </thead>
          <tbody>
            {opDays.length === 0 && (
              <tr>
                <td colSpan={5} className="muted center">
                  В горизонте нет запланированных платежей
                </td>
              </tr>
            )}
            {opDays.map((d) => (
              <tr key={d.iso} className={d.bal < 0 ? 'pv-row-overdue' : ''}>
                <td className="nowrap">{formatDateRu(d.iso)}</td>
                <td>
                  {d.ops.map((p) => (
                    <div key={p.id} className="pv-op">
                      <span className={p.direction === 'incoming' ? 'pos' : 'neg'}>
                        {p.direction === 'incoming' ? '▲' : '▼'}
                      </span>{' '}
                      {p.title}
                      {p.due_date < todayISO && (
                        <span className="pv-late"> · просрочен с {formatDateRu(p.due_date)}</span>
                      )}
                      <span className="pv-op-amt">
                        {p.currency && p.currency !== 'KGS'
                          ? `${formatMoney(p.amount, p.currency)} ≈ ${formatMoney(p.amountKgs, false)}`
                          : formatMoney(p.amount, false)}
                      </span>
                    </div>
                  ))}
                </td>
                <td className="num pos">{d.dIn ? formatMoney(d.dIn, false) : ''}</td>
                <td className="num neg">{d.dOut ? formatMoney(d.dOut, false) : ''}</td>
                <td className={`num ${d.bal < 0 ? 'neg' : ''}`}>
                  <b>{formatMoney(Math.round(d.bal), false)}</b>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function Kpi({ label, value, sub, cls = '' }) {
  return (
    <div className={`summary-card ${cls}`}>
      <span className="summary-label">{label}</span>
      <span className="summary-value">{value}</span>
      {sub && <span className="pv-sub">{sub}</span>}
    </div>
  )
}

function shortMoney(v) {
  const a = Math.abs(v)
  if (a < 0.5) return '0'
  if (a >= 1e6) return `${(v / 1e6).toFixed(a >= 1e7 ? 0 : 1)} млн`
  if (a >= 1e3) return `${Math.round(v / 1e3)} тыс`
  return String(Math.round(v))
}

// Ступенчатый график остатка: каждый день — горизонтальная полка.
// Рисуем в реальных пикселях контейнера (а не растягиваем viewBox), чтобы
// на широком мониторе подписи не раздувались, а высота оставалась прежней.
function ForecastChart({ days }) {
  const wrapRef = useRef(null)
  const [W, setW] = useState(900)
  const [hover, setHover] = useState(null)

  useEffect(() => {
    const el = wrapRef.current
    if (!el) return undefined
    // Ширина без полей карточки: SVG рисуется ровно по ней.
    const update = () => setW(Math.max(300, Math.round(el.clientWidth)))
    update()
    if (typeof ResizeObserver === 'undefined') return undefined
    const ro = new ResizeObserver(update)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  if (!days.length) return null

  const H = W < 600 ? 220 : 300
  const padL = W < 600 ? 52 : 70
  const padR = W < 600 ? 10 : 16
  const padT = 22
  const padB = 26
  const vals = days.map((d) => d.bal)
  let lo = Math.min(0, ...vals)
  let hi = Math.max(0, ...vals)
  if (hi === lo) hi = lo + 1
  const span = hi - lo
  lo -= span * 0.08
  hi += span * 0.12
  const n = days.length
  const x = (i) => padL + ((W - padL - padR) * i) / n
  const y = (v) => padT + ((H - padT - padB) * (hi - v)) / (hi - lo)
  const y0 = y(0)

  let line = `M ${x(0)} ${y(days[0].bal)}`
  days.forEach((d, i) => {
    if (i > 0) line += ` L ${x(i)} ${y(d.bal)}`
    line += ` L ${x(i + 1)} ${y(d.bal)}`
  })
  const area = `${line} L ${x(n)} ${y0} L ${x(0)} ${y0} Z`

  // «Круглый» шаг сетки (1/2/5 × 10^n), чтобы ноль и подписи были ровными.
  const raw = (hi - lo) / 5
  const mag = 10 ** Math.floor(Math.log10(raw))
  const tickStep = [1, 2, 5, 10].map((k) => k * mag).find((v) => v >= raw)
  const ticks = []
  for (let t = Math.ceil(lo / tickStep) * tickStep; t <= hi; t += tickStep) ticks.push(t)
  const maxTicks = Math.max(3, Math.floor((W - padL) / 70))
  const step = Math.max(1, Math.ceil(n / maxTicks))
  const dateTicks = days.map((d, i) => ({ d, i })).filter(({ i }) => i % step === 0)

  // Подписи прямо на графике: старт, минимум и конец периода.
  let minI = 0
  days.forEach((d, i) => {
    if (d.bal < days[minI].bal) minI = i
  })
  const marks = [
    { i: 0, label: 'сегодня', v: days[0].bal },
    { i: minI, label: 'минимум', v: days[minI].bal },
    { i: n - 1, label: 'конец', v: days[n - 1].bal },
  ].filter((m, k, arr) => arr.findIndex((o) => o.i === m.i) === k)

  function move(e) {
    const r = e.currentTarget.getBoundingClientRect()
    const i = Math.floor(((e.clientX - r.left - padL) / (W - padL - padR)) * n)
    setHover(i >= 0 && i < n ? i : null)
  }

  const h = hover != null ? days[hover] : null

  return (
    <div className="pv-chart">
      <div className="pv-chart-tip">
        {h ? (
          <>
            <div>
              <b>{formatDateRu(h.iso)}</b> · остаток на конец дня{' '}
              <b className={h.bal < 0 ? 'neg' : ''}>{formatMoney(Math.round(h.bal), 'сом')}</b>
            </div>
            {h.ops.length ? (
              <div className="pv-tip-ops">
                {h.ops.map((p) => (
                  <span key={p.id} className={p.direction === 'incoming' ? 'pos' : 'neg'}>
                    {p.direction === 'incoming' ? '+' : '−'}
                    {formatMoney(Math.round(p.amountKgs ?? p.amount), false)} {p.title}
                    {p.late ? ` (просрочен с ${formatDateRu(p.due_date)})` : ''}
                  </span>
                ))}
              </div>
            ) : (
              <div className="pv-sub">платежей в этот день нет</div>
            )}
          </>
        ) : (
          <span className="pv-sub">Наведите на график, чтобы увидеть остаток и платежи дня</span>
        )}
      </div>
      <div ref={wrapRef} className="pv-chart-canvas">
      <svg
        width={W}
        height={H}
        onMouseMove={move}
        onMouseLeave={() => setHover(null)}
        role="img"
        aria-label="Прогноз остатка денег по дням"
      >
        <defs>
          <clipPath id="pv-above">
            <rect x="0" y="0" width={W} height={Math.max(0, y0)} />
          </clipPath>
          <clipPath id="pv-below">
            <rect x="0" y={y0} width={W} height={Math.max(0, H - y0)} />
          </clipPath>
        </defs>
        {ticks.map((t, k) => (
          <g key={k}>
            <line x1={padL} x2={W - padR} y1={y(t)} y2={y(t)} className="pv-grid" />
            <text x={padL - 8} y={y(t) + 4} className="pv-axis" textAnchor="end">
              {shortMoney(t)}
            </text>
          </g>
        ))}
        <path d={area} className="pv-area" clipPath="url(#pv-above)" />
        <path d={area} className="pv-area-neg" clipPath="url(#pv-below)" />
        <path d={line} className="pv-line" fill="none" />
        <line x1={padL} x2={W - padR} y1={y0} y2={y0} className="pv-zero" />
        {dateTicks.map(({ d, i }) => (
          <text key={d.iso} x={x(i)} y={H - 8} className="pv-axis" textAnchor="start">
            {d.iso.slice(8, 10)}.{d.iso.slice(5, 7)}
          </text>
        ))}
        {marks.map((m) => {
          const cx = x(m.i + 0.5)
          const cy = y(m.v)
          const anchor = m.i === 0 ? 'start' : m.i === n - 1 ? 'end' : 'middle'
          const below = m.label === 'минимум'
          return (
            <g key={m.label}>
              <circle cx={cx} cy={cy} r="3.5" className={m.v < 0 ? 'pv-dot-neg' : 'pv-dot'} />
              <text
                x={cx}
                y={below ? Math.min(cy + 16, H - padB - 2) : Math.max(cy - 8, 12)}
                className={`pv-mark ${m.v < 0 ? 'neg' : ''}`}
                textAnchor={anchor}
              >
                {m.label}: {shortMoney(m.v)}
              </text>
            </g>
          )
        })}
        {h && (
          <line x1={x(hover + 0.5)} x2={x(hover + 0.5)} y1={padT} y2={H - padB} className="pv-cursor" />
        )}
      </svg>
      </div>
    </div>
  )
}
