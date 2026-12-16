import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { formatDateRu, formatMoney, toISODate } from '../utils'
import { accountsTotal, addDaysISO, computeForecast, effectiveStatus } from './PaymentsViews'

export const ORG_LABELS = { hygiene: 'Hygiene', innowave: 'Innowave', bluecarbon: 'Blue Carbon' }
const KIND_ICON = { bank: '🏦', cash: '💵' }

const isTransfer = (p) => Boolean(p.transfer_id)
const money = (v) => formatMoney(v, false)

// ---------------------------------------------------------------- Счета

export function AccountCards({ accounts, onManage, canEdit }) {
  if (!accounts.length) {
    return (
      <div className="tr-empty">
        <div>
          <b>Счета и кассы не заведены.</b> Добавьте банковские счета и кассы с начальным
          остатком. Тогда портал будет считать текущий остаток по каждому счёту и строить прогноз
          от реальных денег.
        </div>
        {canEdit && (
          <button className="btn btn-primary" onClick={onManage}>
            Добавить счета
          </button>
        )}
      </div>
    )
  }
  const total = accountsTotal(accounts)
  return (
    <div className="tr-accounts">
      {accounts.map((a) => (
        <div key={a.id} className="tr-acc">
          <div className="tr-acc-name">
            <span>{KIND_ICON[a.kind] || '🏦'}</span> {a.name}
            <span className="tr-org">{ORG_LABELS[a.organization] || a.organization}</span>
          </div>
          <div className={`tr-acc-bal ${a.balance < 0 ? 'neg' : ''}`}>
            {formatMoney(a.balance, a.currency === 'KGS' ? 'сом' : a.currency)}
          </div>
          {a.currency !== 'KGS' && (
            <div className="tr-acc-sub">
              ≈ {formatMoney(Math.round(a.balance_kgs), 'сом')} по курсу {a.rate}
              {a.rate_source === 'примерный' && <span className="neg"> (примерный — укажите курс)</span>}
            </div>
          )}
          <div className="tr-acc-sub">
            нач. {money(a.opening_balance)} на {formatDateRu(a.opening_date)}
            {a.paid_in ? <span className="pos"> · +{money(a.paid_in)}</span> : null}
            {a.paid_out ? <span className="neg"> · −{money(a.paid_out)}</span> : null}
          </div>
        </div>
      ))}
      <div className="tr-acc tr-acc-total">
        <div className="tr-acc-name">Итого на счетах</div>
        <div className={`tr-acc-bal ${total < 0 ? 'neg' : ''}`}>{formatMoney(Math.round(total), 'сом')}</div>
        {accounts.some((a) => a.currency !== 'KGS') && (
          <div className="tr-acc-sub">валютные счета — в сомах по курсу</div>
        )}
        {canEdit && (
          <button className="link-btn tr-acc-sub" onClick={onManage}>
            Счета и начальные остатки
          </button>
        )}
      </div>
    </div>
  )
}

const NEW_ACCOUNT = {
  name: '',
  organization: 'hygiene',
  kind: 'bank',
  currency: 'KGS',
  opening_balance: '',
  opening_date: toISODate(new Date()),
  rate: '',
}

export function AccountsModal({ onClose, onChanged }) {
  const [list, setList] = useState(null)
  const [form, setForm] = useState(null) // редактируемый/новый счёт
  const [error, setError] = useState(null)

  async function load() {
    try {
      setList(await api.treasuryAccounts(true))
    } catch (err) {
      setError(err.message)
    }
  }
  useEffect(() => {
    load()
  }, [])

  async function save(e) {
    e.preventDefault()
    setError(null)
    if (!form.name.trim()) return setError('Укажите название счёта')
    if (!form.opening_date) return setError('Укажите дату начального остатка')
    const body = {
      name: form.name.trim(),
      organization: form.organization,
      kind: form.kind,
      currency: form.currency,
      opening_balance: String(form.opening_balance || 0),
      opening_date: form.opening_date,
      rate: form.currency !== 'KGS' && form.rate ? String(form.rate) : null,
    }
    try {
      if (form.id) await api.updateAccount(form.id, body)
      else await api.createAccount(body)
      setForm(null)
      await load()
      onChanged()
    } catch (err) {
      setError(err.message)
    }
  }

  async function toggle(a) {
    try {
      if (a.is_active) await api.deleteAccount(a.id)
      else await api.updateAccount(a.id, { is_active: true })
      await load()
      onChanged()
    } catch (err) {
      setError(err.message)
    }
  }

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }))

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal modal-wide" onClick={(e) => e.stopPropagation()}>
        <div className="day-modal-header">
          <h2>Счета и кассы</h2>
          {!form && (
            <button className="btn btn-primary btn-sm" onClick={() => setForm({ ...NEW_ACCOUNT })}>
              + Счёт
            </button>
          )}
        </div>
        <p className="pv-sub">
          Начальный остаток — сколько денег было на счёте на указанную дату (по выписке или
          кассовой книге). Дальше остаток меняют платежи календаря со статусом «Оплачен» и этим
          счётом. Оплаченные платежи до этой даты уже входят в начальный остаток.
        </p>

        {form && (
          <form onSubmit={save} className="tr-form">
            <div className="row">
              <label>
                Название
                <input
                  value={form.name}
                  onChange={(e) => set('name', e.target.value)}
                  placeholder="Банк Hyg, Касса Inno…"
                  autoFocus
                />
              </label>
              <label>
                Фирма
                <select value={form.organization} onChange={(e) => set('organization', e.target.value)}>
                  {Object.entries(ORG_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="row">
              <label>
                Тип
                <select value={form.kind} onChange={(e) => set('kind', e.target.value)}>
                  <option value="bank">Банковский счёт</option>
                  <option value="cash">Касса</option>
                </select>
              </label>
              <label>
                Валюта
                <select value={form.currency} onChange={(e) => set('currency', e.target.value)}>
                  {['KGS', 'USD', 'EUR', 'RUB', 'KZT', 'CNY'].map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
            </div>
            <div className="row">
              <label>
                Начальный остаток
                <input
                  type="number"
                  step="0.01"
                  value={form.opening_balance}
                  onChange={(e) => set('opening_balance', e.target.value)}
                />
              </label>
              <label>
                На дату
                <input
                  type="date"
                  value={form.opening_date}
                  onChange={(e) => set('opening_date', e.target.value)}
                />
              </label>
            </div>
            {form.currency !== 'KGS' && (
              <label>
                Курс к сому (для «Итого» и прогноза)
                <input
                  type="number"
                  step="0.0001"
                  value={form.rate}
                  onChange={(e) => set('rate', e.target.value)}
                  placeholder="например, 87.45"
                />
              </label>
            )}
            <div className="modal-actions">
              <button type="button" className="btn btn-ghost" onClick={() => setForm(null)}>
                Отмена
              </button>
              <button type="submit" className="btn btn-primary">
                Сохранить
              </button>
            </div>
          </form>
        )}

        {error && <div className="error">{error}</div>}

        {list && list.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Счёт</th>
                  <th>Фирма</th>
                  <th className="num">Начальный</th>
                  <th>На дату</th>
                  <th className="num">Сейчас</th>
                  <th className="num">В сомах</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {list.map((a) => (
                  <tr key={a.id} className={a.is_active ? '' : 'tr-inactive'}>
                    <td>
                      {KIND_ICON[a.kind]} {a.name} {a.currency !== 'KGS' && <span className="pv-sub">{a.currency}</span>}
                    </td>
                    <td>{ORG_LABELS[a.organization] || a.organization}</td>
                    <td className="num">{money(a.opening_balance)}</td>
                    <td>{formatDateRu(a.opening_date)}</td>
                    <td className="num">
                      <b>{money(a.balance)}</b>
                    </td>
                    <td className="num">
                      {a.currency === 'KGS' ? '' : (
                        <>
                          {money(a.balance_kgs)}
                          <div className="pv-sub">курс {a.rate} · {a.rate_source}</div>
                        </>
                      )}
                    </td>
                    <td className="nowrap pv-actions">
                      <button
                        className="btn btn-sm"
                        onClick={() =>
                          setForm({
                            ...a,
                            opening_balance: String(a.opening_balance),
                            rate: a.manual_rate != null ? String(a.manual_rate) : '',
                          })
                        }
                      >
                        ✎
                      </button>
                      <button className="btn btn-sm" onClick={() => toggle(a)}>
                        {a.is_active ? 'Скрыть' : 'Вернуть'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="modal-actions">
          <button className="btn btn-ghost" onClick={onClose}>
            Закрыть
          </button>
        </div>
      </div>
    </div>
  )
}

export function TransferModal({ accounts, onClose, onSaved }) {
  const [form, setForm] = useState({
    from_account_id: accounts[0]?.id || '',
    to_account_id: accounts[1]?.id || '',
    amount: '',
    due_date: toISODate(new Date()),
    status: 'paid',
    note: '',
  })
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }))

  async function submit(e) {
    e.preventDefault()
    setError(null)
    if (!form.amount || Number(form.amount) <= 0) return setError('Сумма должна быть больше нуля')
    if (String(form.from_account_id) === String(form.to_account_id))
      return setError('Выберите разные счета')
    setSaving(true)
    try {
      await api.createTransfer({
        ...form,
        from_account_id: Number(form.from_account_id),
        to_account_id: Number(form.to_account_id),
        amount: String(form.amount),
        note: form.note || null,
      })
      onSaved()
      onClose()
    } catch (err) {
      setError(err.message)
      setSaving(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>Перевод между счетами</h2>
        {accounts.length < 2 ? (
          <p className="pv-sub">Для перевода нужно минимум два счёта — добавьте их в «Счета».</p>
        ) : (
          <form onSubmit={submit}>
            <div className="row">
              <label>
                Откуда
                <select value={form.from_account_id} onChange={(e) => set('from_account_id', e.target.value)}>
                  {accounts.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name} ({money(a.balance)})
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Куда
                <select value={form.to_account_id} onChange={(e) => set('to_account_id', e.target.value)}>
                  {accounts.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="row">
              <label>
                Сумма
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={form.amount}
                  onChange={(e) => set('amount', e.target.value)}
                  autoFocus
                />
              </label>
              <label>
                Дата
                <input type="date" value={form.due_date} onChange={(e) => set('due_date', e.target.value)} />
              </label>
            </div>
            <label>
              Статус
              <select value={form.status} onChange={(e) => set('status', e.target.value)}>
                <option value="paid">Проведён</option>
                <option value="planned">Запланирован</option>
              </select>
            </label>
            <label>
              Комментарий
              <input value={form.note} onChange={(e) => set('note', e.target.value)} placeholder="Необязательно" />
            </label>
            {error && <div className="error">{error}</div>}
            <div className="modal-actions">
              <button type="button" className="btn btn-ghost" onClick={onClose}>
                Отмена
              </button>
              <button type="submit" className="btn btn-primary" disabled={saving}>
                {saving ? 'Сохранение…' : 'Перевести'}
              </button>
            </div>
          </form>
        )}
        {accounts.length < 2 && (
          <div className="modal-actions">
            <button className="btn btn-ghost" onClick={onClose}>
              Закрыть
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------- Обзор

export function Overview({ payments, accounts, canEdit, onMarkPaid, onOpen }) {
  const todayISO = toISODate(new Date())
  const weekISO = addDaysISO(todayISO, 6)
  const monthStart = todayISO.slice(0, 8) + '01'
  const monthKey = todayISO.slice(0, 7)

  const data = useMemo(() => {
    const real = payments.filter((p) => !isTransfer(p))
    const overdue = real
      .filter((p) => effectiveStatus(p, todayISO) === 'overdue')
      .sort((a, b) => a.due_date.localeCompare(b.due_date))
    const week = real
      .filter((p) => p.status !== 'paid' && p.due_date >= todayISO && p.due_date <= weekISO)
      .sort((a, b) => a.due_date.localeCompare(b.due_date))
    const month = real.filter((p) => p.due_date.slice(0, 7) === monthKey)
    const sum = (list, dir) =>
      list.filter((p) => p.direction === dir).reduce((s, p) => s + Number(p.amount), 0)
    const paidMonth = month.filter((p) => p.status === 'paid')
    const start = accounts.length ? accountsTotal(accounts) : null
    const fc = start != null ? computeForecast(payments, start, 60) : null
    return {
      overdue,
      week,
      oIn: sum(overdue, 'incoming'),
      oOut: sum(overdue, 'outgoing'),
      wIn: sum(week, 'incoming'),
      wOut: sum(week, 'outgoing'),
      mPlanIn: sum(month, 'incoming'),
      mPlanOut: sum(month, 'outgoing'),
      mFactIn: sum(paidMonth, 'incoming'),
      mFactOut: sum(paidMonth, 'outgoing'),
      start,
      fc,
    }
  }, [payments, accounts, todayISO, weekISO, monthKey])

  const d = data
  return (
    <div className="pv">
      <div className="summary-bar pv-kpis">
        <div className="summary-card">
          <span className="summary-label">Деньги сейчас</span>
          <span className="summary-value">{d.start != null ? money(Math.round(d.start)) : '—'}</span>
          <span className="pv-sub">{d.start != null ? 'по счетам и кассам' : 'заведите счета'}</span>
        </div>
        <button className={`summary-card tr-kpi-btn ${d.overdue.length ? 'pv-kpi-alert' : ''}`} onClick={() => onOpen('list')}>
          <span className="summary-label">Просрочено: {d.overdue.length}</span>
          <span className="summary-value neg">−{money(d.oOut)}</span>
          <span className="pv-sub">ждём прихода {money(d.oIn)}</span>
        </button>
        <div className="summary-card">
          <span className="summary-label">Ближайшие 7 дней</span>
          <span className="summary-value">
            <span className="pos">+{money(d.wIn)}</span>
          </span>
          <span className="summary-value neg tr-kpi-second">−{money(d.wOut)}</span>
        </div>
        <button
          className={`summary-card tr-kpi-btn ${d.fc?.gap ? 'pv-kpi-alert' : ''}`}
          onClick={() => onOpen('forecast')}
        >
          <span className="summary-label">Кассовый разрыв (60 дн.)</span>
          <span className={`summary-value ${d.fc?.gap ? 'neg' : 'pos'}`}>
            {d.fc ? (d.fc.gap ? formatDateRu(d.fc.gap.date) : 'нет') : '—'}
          </span>
          <span className="pv-sub">
            {d.fc
              ? d.fc.gap
                ? `не хватит ${money(-d.fc.gap.value)}; минимум ${money(d.fc.min.value)} ${formatDateRu(d.fc.min.date)}`
                : `минимум ${money(d.fc.min.value)} ${formatDateRu(d.fc.min.date)}`
              : 'нужны остатки по счетам'}
          </span>
        </button>
      </div>

      <div className="tr-cols">
        <div className="tr-panel">
          <h3 className="pv-h">Этот месяц: план и факт</h3>
          <table>
            <thead>
              <tr>
                <th />
                <th className="num">План</th>
                <th className="num">Факт</th>
              </tr>
            </thead>
            <tbody>
              <PlanFactRow label="Поступления" plan={d.mPlanIn} fact={d.mFactIn} cls="pos" />
              <PlanFactRow label="Платежи" plan={d.mPlanOut} fact={d.mFactOut} cls="neg" />
              <tr>
                <td>
                  <b>Сальдо</b>
                </td>
                <td className="num">
                  <b>{money(d.mPlanIn - d.mPlanOut)}</b>
                </td>
                <td className="num">
                  <b>{money(d.mFactIn - d.mFactOut)}</b>
                </td>
              </tr>
            </tbody>
          </table>
          <div className="pv-sub">
            С {formatDateRu(monthStart)}. План — все платежи месяца, факт — отмеченные оплаченными.
            Переводы между своими счетами не учитываются.
          </div>
        </div>

        <ShortList
          title="Просрочено"
          empty="Просроченных платежей нет"
          items={d.overdue}
          canEdit={canEdit}
          onMarkPaid={onMarkPaid}
          late
        />
        <ShortList
          title="Ближайшие 7 дней"
          empty="На неделю платежей нет"
          items={d.week}
          canEdit={canEdit}
          onMarkPaid={onMarkPaid}
        />
      </div>
    </div>
  )
}

function PlanFactRow({ label, plan, fact, cls }) {
  const pct = plan ? Math.round((fact / plan) * 100) : null
  return (
    <tr>
      <td>{label}</td>
      <td className={`num ${cls}`}>{money(plan)}</td>
      <td className={`num ${cls}`}>
        {money(fact)}
        {pct != null && <div className="pv-sub">{pct}% плана</div>}
      </td>
    </tr>
  )
}

function ShortList({ title, empty, items, canEdit, onMarkPaid, late }) {
  const shown = items.slice(0, 8)
  return (
    <div className="tr-panel">
      <h3 className="pv-h">
        {title} {items.length > 0 && <span className="pv-count">{items.length}</span>}
      </h3>
      {shown.length === 0 && <div className="pv-sub">{empty}</div>}
      {shown.map((p) => (
        <div key={p.id} className="tr-li">
          <span className={`tr-li-date ${late ? 'neg' : ''}`}>{formatDateRu(p.due_date).slice(0, 5)}</span>
          <span className="tr-li-title">{p.title}</span>
          <span className={`tr-li-amt ${p.direction === 'incoming' ? 'pos' : 'neg'}`}>
            {p.direction === 'incoming' ? '+' : '−'}
            {money(p.amount)}
          </span>
          {canEdit && (
            <button className="btn btn-sm" title="Отметить оплаченным" onClick={() => onMarkPaid(p)}>
              ✓
            </button>
          )}
        </div>
      ))}
      {items.length > shown.length && (
        <div className="pv-sub">и ещё {items.length - shown.length} — во вкладке «Список»</div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------- Бюджет

function monthLabel(key) {
  const names = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь',
    'Октябрь', 'Ноябрь', 'Декабрь']
  const [y, m] = key.split('-')
  return `${names[Number(m) - 1]} ${y}`
}

function shiftMonth(key, delta) {
  let [y, m] = key.split('-').map(Number)
  m += delta
  while (m < 1) { m += 12; y-- }
  while (m > 12) { m -= 12; y++ }
  return `${y}-${String(m).padStart(2, '0')}`
}

export function BudgetView({ payments }) {
  const [month, setMonth] = useState(() => toISODate(new Date()).slice(0, 7))

  const rows = useMemo(() => {
    const by = {}
    for (const p of payments) {
      if (isTransfer(p) || p.due_date.slice(0, 7) !== month) continue
      const key = `${p.direction}|${(p.category || 'Без статьи').trim()}`
      const r = (by[key] ||= { dir: p.direction, cat: (p.category || 'Без статьи').trim(), plan: 0, fact: 0, n: 0 })
      r.plan += Number(p.amount)
      if (p.status === 'paid') r.fact += Number(p.amount)
      r.n++
    }
    return Object.values(by).sort((a, b) => b.plan - a.plan)
  }, [payments, month])

  const section = (dir) => rows.filter((r) => r.dir === dir)
  const tot = (list, k) => list.reduce((s, r) => s + r[k], 0)

  return (
    <div className="pv">
      <div className="pv-toolbar">
        <button className="btn btn-ghost" onClick={() => setMonth((m) => shiftMonth(m, -1))}>
          ‹
        </button>
        <h3 className="pv-h tr-month">{monthLabel(month)}</h3>
        <button className="btn btn-ghost" onClick={() => setMonth((m) => shiftMonth(m, 1))}>
          ›
        </button>
        <span className="pv-sub">
          План — все платежи месяца по статьям, факт — оплаченные. Остаток к исполнению — то, что
          ещё предстоит заплатить или получить.
        </span>
      </div>
      {[
        ['incoming', 'Поступления', 'pos'],
        ['outgoing', 'Платежи', 'neg'],
      ].map(([dir, label, cls]) => {
        const list = section(dir)
        return (
          <div key={dir} className="table-wrap tr-budget">
            <table>
              <thead>
                <tr>
                  <th>{label} по статьям</th>
                  <th className="num">План</th>
                  <th className="num">Факт</th>
                  <th className="num">Осталось</th>
                  <th className="num">Исполнено</th>
                </tr>
              </thead>
              <tbody>
                {list.length === 0 && (
                  <tr>
                    <td colSpan={5} className="muted center">
                      Нет платежей
                    </td>
                  </tr>
                )}
                {list.map((r) => {
                  const pct = r.plan ? Math.round((r.fact / r.plan) * 100) : 0
                  return (
                    <tr key={r.cat}>
                      <td>
                        {r.cat} <span className="pv-sub">· {r.n}</span>
                      </td>
                      <td className={`num ${cls}`}>{money(r.plan)}</td>
                      <td className={`num ${cls}`}>{money(r.fact)}</td>
                      <td className="num">{money(r.plan - r.fact)}</td>
                      <td className="num">
                        <span className="tr-bar">
                          <span style={{ width: `${Math.min(pct, 100)}%` }} />
                          <em>{pct}%</em>
                        </span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
              {list.length > 0 && (
                <tfoot>
                  <tr>
                    <td>Итого</td>
                    <td className={`num ${cls}`}>{money(tot(list, 'plan'))}</td>
                    <td className={`num ${cls}`}>{money(tot(list, 'fact'))}</td>
                    <td className="num">{money(tot(list, 'plan') - tot(list, 'fact'))}</td>
                    <td />
                  </tr>
                </tfoot>
              )}
            </table>
          </div>
        )
      })}
    </div>
  )
}

// ---------------------------------------------------------------- История

export function HistoryView({ payments, accounts }) {
  const [accountId, setAccountId] = useState('all')
  const [month, setMonth] = useState('all')
  const accName = Object.fromEntries(accounts.map((a) => [a.id, a.name]))

  const months = useMemo(() => {
    const set = new Set(payments.filter((p) => p.status === 'paid').map((p) => p.due_date.slice(0, 7)))
    return [...set].sort().reverse()
  }, [payments])

  const rows = useMemo(
    () =>
      payments
        .filter(
          (p) =>
            p.status === 'paid' &&
            (accountId === 'all' || String(p.account_id) === accountId) &&
            (month === 'all' || p.due_date.slice(0, 7) === month)
        )
        .sort((a, b) => b.due_date.localeCompare(a.due_date) || b.id - a.id),
    [payments, accountId, month]
  )

  // Для одного счёта показываем остаток после каждой операции.
  const account = accounts.find((a) => String(a.id) === accountId)
  const running = useMemo(() => {
    if (!account) return null
    const map = {}
    let bal = Number(account.balance)
    const all = payments
      .filter((p) => p.status === 'paid' && p.account_id === account.id && p.due_date >= account.opening_date)
      .sort((a, b) => b.due_date.localeCompare(a.due_date) || b.id - a.id)
    for (const p of all) {
      map[p.id] = bal
      bal -= (p.direction === 'incoming' ? 1 : -1) * Number(p.amount)
    }
    return map
  }, [account, payments])

  const totIn = rows.filter((p) => p.direction === 'incoming').reduce((s, p) => s + Number(p.amount), 0)
  const totOut = rows.filter((p) => p.direction === 'outgoing').reduce((s, p) => s + Number(p.amount), 0)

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
        <select value={month} onChange={(e) => setMonth(e.target.value)}>
          <option value="all">За всё время</option>
          {months.map((m) => (
            <option key={m} value={m}>
              {monthLabel(m)}
            </option>
          ))}
        </select>
        <span className="pv-sub">Проведённые операции: платежи со статусом «Оплачен» и переводы.</span>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Дата</th>
              <th>Операция</th>
              {accounts.length > 0 && <th>Счёт</th>}
              <th className="num">Приход</th>
              <th className="num">Расход</th>
              {running && <th className="num">Остаток</th>}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr>
                <td colSpan={6} className="muted center">
                  Проведённых операций нет. Отметьте платежи «Оплачен» в «Списке» или «Обзоре».
                </td>
              </tr>
            )}
            {rows.map((p) => (
              <tr key={p.id}>
                <td className="nowrap">{formatDateRu(p.due_date)}</td>
                <td>
                  <div className="pv-title">
                    {isTransfer(p) && '⇄ '}
                    {p.title}
                  </div>
                  {(p.category || p.counterparty) && (
                    <div className="pv-sub">{[p.category, p.counterparty].filter(Boolean).join(' · ')}</div>
                  )}
                </td>
                {accounts.length > 0 && <td className="pv-sub">{accName[p.account_id] || '—'}</td>}
                <td className="num pos">{p.direction === 'incoming' ? money(p.amount) : ''}</td>
                <td className="num neg">{p.direction === 'outgoing' ? money(p.amount) : ''}</td>
                {running && <td className="num">{running[p.id] != null ? money(running[p.id]) : ''}</td>}
              </tr>
            ))}
          </tbody>
          {rows.length > 0 && (
            <tfoot>
              <tr>
                <td colSpan={accounts.length > 0 ? 3 : 2}>Итого: {rows.length}</td>
                <td className="num pos">{money(totIn)}</td>
                <td className="num neg">{money(totOut)}</td>
                {running && <td />}
              </tr>
            </tfoot>
          )}
        </table>
      </div>
    </div>
  )
}
