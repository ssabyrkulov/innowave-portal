import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { formatMoney } from '../utils'

// Проекты Blue Carbon: каждый объект — строка диаграммы Ганта с этапами из
// журнала проводок управленки (предоплата, монтаж, отгрузки, ожидание
// оплаты) и деньги рядом. Всё считает бэкенд по 1С; вручную отмечаются
// поставка, монтаж и условия оплаты — срок или график рассрочки.

const STATUS = {
  overdue: { label: 'Оплата просрочена', cls: 'pj-st-bad' },
  nopay: { label: 'Не платили', cls: 'pj-st-bad' },
  waiting: { label: 'Ждём оплату', cls: 'pj-st-warn' },
  prepaid: { label: 'Аванс', cls: 'pj-st-info' },
  install: { label: 'Монтаж без продажи', cls: 'pj-st-info' },
  nocontract: { label: 'Расход без договора', cls: 'pj-st-bad' },
  tail: { label: 'Хвост оплаты', cls: 'pj-st-muted' },
  closed: { label: 'Закрыт', cls: 'pj-st-ok' },
}

const FILTERS = [
  { key: 'all', label: 'Все' },
  { key: 'bad', label: 'Просрочено', test: (p) => ['overdue', 'nopay'].includes(p.status) },
  { key: 'waiting', label: 'Ждём оплату', test: (p) => p.status === 'waiting' },
  { key: 'nocontract', label: 'Без договора', test: (p) => p.status === 'nocontract' },
  { key: 'notdelivered', label: 'Не поставлено', test: (p) => p.delivery.state === 'waiting' },
  { key: 'install', label: 'Монтаж не подтверждён',
    test: (p) => p.delivery.state === 'done' && ['likely', 'unknown', 'progress'].includes(p.install.state) },
  { key: 'open', label: 'В работе', test: (p) => !['closed', 'tail'].includes(p.status) },
  { key: 'closed', label: 'Закрытые', test: (p) => ['closed', 'tail'].includes(p.status) },
]

const STAGE_LABEL = {
  prepay: 'Предоплата → отгрузка',
  install: 'Монтаж и расходы по объекту',
  ship: 'Отгрузки / акты',
  installed: 'Установлено',
  wait: 'Ждём оплату',
  pay: 'Оплата после отгрузки',
}

const EVENT_LABEL = {
  sale: 'Отгрузка / акт', return: 'Возврат / сторно', payment: 'Оплата',
  refund: 'Возврат денег', cost: 'Расход по объекту',
}

const DELIVERY = {
  done: { icon: '✓', text: 'поставлено', cls: 'pj-ok' },
  waiting: { icon: '⏳', text: 'не отгружено', cls: 'pj-warn' },
  none: { icon: '', text: '—', cls: 'muted' },
}
const INSTALL = {
  done: { icon: '✓', text: 'установлено', cls: 'pj-ok' },
  progress: { icon: '🔧', text: 'идёт', cls: 'pj-warn' },
  likely: { icon: '?', text: 'подтвердить', cls: 'pj-ask' },
  unknown: { icon: '?', text: 'нет данных', cls: 'pj-ask' },
  not_needed: { icon: '', text: 'не нужен', cls: 'muted' },
}

function DeliveryCell({ d }) {
  const k = DELIVERY[d.state] || DELIVERY.none
  return (
    <div className={`pj-stat ${k.cls}`} title={d.source === 'manual' ? 'отмечено вручную' : 'по 1С'}>
      <b>{k.icon} {k.text}</b>
      {d.date && <span>{short(d.date)}{d.last && d.last !== d.date ? `–${short(d.last)}` : ''}{d.source === 'manual' ? ' ✎' : ''}</span>}
    </div>
  )
}

function InstallCell({ i }) {
  const k = INSTALL[i.state] || INSTALL.unknown
  let when = ''
  if (i.state === 'done' && i.date) when = short(i.date)
  else if (i.state === 'progress' && i.from) when = `с ${short(i.from)}`
  else if (i.state === 'likely' && i.date) when = `монтаж до ${short(i.date)}`
  return (
    <div className={`pj-stat ${k.cls}`} title={i.source === 'manual' ? 'отмечено вручную' : 'по 1С: расходы по объекту'}>
      <b>{k.icon} {k.text}</b>
      {(when || i.source === 'manual') && <span>{when}{i.source === 'manual' ? ' ✎' : ''}</span>}
    </div>
  )
}

function MarkForm({ p, onSaved }) {
  const [delivery, setDelivery] = useState(p.delivery.source === 'manual' ? 'done' : '')
  const [deliveredOn, setDeliveredOn] = useState(p.delivery.source === 'manual' ? (p.delivery.date || '') : '')
  const [install, setInstall] = useState(p.install.source === 'manual' ? p.install.state : '')
  const [installedOn, setInstalledOn] = useState(p.install.source === 'manual' ? (p.install.date || '') : '')
  const [note, setNote] = useState(p.note || '')
  const [busy, setBusy] = useState(false)

  async function save() {
    setBusy(true)
    try {
      await api.bcProjectMark({
        name: p.name,
        delivery: delivery || null, delivered_on: deliveredOn || null,
        install: install || null, installed_on: installedOn || null,
        note,
      })
      await onSaved()
    } catch (e) {
      alert('Ошибка: ' + e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="pj-mark">
      <label>
        <span>Поставка</span>
        <select value={delivery} onChange={(e) => setDelivery(e.target.value)}>
          <option value="">как в 1С</option>
          <option value="done">поставлено</option>
        </select>
        <input type="date" value={deliveredOn} disabled={!delivery}
          onChange={(e) => setDeliveredOn(e.target.value)} />
      </label>
      <label>
        <span>Монтаж</span>
        <select value={install} onChange={(e) => setInstall(e.target.value)}>
          <option value="">как в 1С</option>
          <option value="progress">идёт</option>
          <option value="done">установлено</option>
          <option value="not_needed">не нужен</option>
        </select>
        <input type="date" value={installedOn} disabled={install !== 'done'}
          onChange={(e) => setInstalledOn(e.target.value)} />
      </label>
      <label className="pj-mark-note">
        <span>Комментарий</span>
        <input value={note} placeholder="что осталось, кто отвечает…" onChange={(e) => setNote(e.target.value)} />
      </label>
      <button className="btn btn-primary btn-sm" disabled={busy} onClick={save}>
        {busy ? 'Сохраняю…' : 'Сохранить'}
      </button>
    </div>
  )
}

const PLAN_STATE = {
  paid: { text: 'оплачено', cls: 'pj-ok' },
  part: { text: 'частично', cls: 'pj-warn' },
  late: { text: 'просрочено', cls: 'pj-neg' },
  plan: { text: 'ожидается', cls: 'muted' },
}

// Ежемесячные даты от первой: 31.01 → 28.02 → 31.03, без перескока месяца.
function monthly(first, n) {
  const [y, m, d] = first.split('-').map(Number)
  const out = []
  for (let i = 0; i < n; i++) {
    const last = new Date(y, m - 1 + i + 1, 0).getDate()
    const dt = new Date(y, m - 1 + i, Math.min(d, last))
    out.push(`${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}-${String(dt.getDate()).padStart(2, '0')}`)
  }
  return out
}

// Условия оплаты: общее правило, срок или график. График — на всю сумму
// договора, включая уже полученную предоплату: портал сравнивает плановые
// платежи нарастающим итогом со всеми оплатами покупателя.
function TermsForm({ p, onSaved }) {
  const tr = p.terms || { kind: 'default' }
  const [mode, setMode] = useState(tr.kind)
  const [due, setDue] = useState(tr.kind === 'due' ? tr.due : '')
  const [rows, setRows] = useState(tr.kind === 'plan'
    ? tr.plan.map((r) => ({ date: r.date, amount: String(r.amount), note: r.note || '' })) : [])
  const [n, setN] = useState(3)
  const [from, setFrom] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)

  const total = rows.reduce((s, r) => s + (Number(r.amount) || 0), 0)
  const base = p.sold > 0 ? p.sold : 0

  function fill() {
    if (!from || n < 1) return
    const rest = Math.max(p.sold - Math.max(p.paid, 0), 0)
    const each = Math.floor((rest / n) * 100) / 100
    const dates = monthly(from, n)
    const list = []
    if (p.paid > 1) {
      const lastPay = p.last_payment || dates[0]
      list.push({ date: lastPay < dates[0] ? lastPay : dates[0], amount: String(Math.round(p.paid * 100) / 100), note: 'оплачено ранее' })
    }
    dates.forEach((d, i) => list.push({
      date: d,
      amount: String(i === n - 1 ? Math.round((rest - each * (n - 1)) * 100) / 100 : each),
      note: `${i + 1}-й платёж`,
    }))
    setRows(list)
  }

  async function save() {
    setBusy(true); setErr(null)
    try {
      const plan = mode === 'plan'
        ? rows.filter((r) => r.date && Number(r.amount) > 0)
          .map((r) => ({ date: r.date, amount: Number(r.amount), note: r.note || null }))
        : []
      if (mode === 'plan' && !plan.length) throw new Error('Добавьте хотя бы один платёж с датой и суммой')
      if (mode === 'due' && !due) throw new Error('Укажите срок оплаты')
      await api.bcProjectTerms({ name: p.name, pay_due: mode === 'due' ? due : null, plan })
      await onSaved()
    } catch (e) {
      setErr(e.message)
    } finally {
      setBusy(false)
    }
  }

  const setRow = (i, k, v) => setRows(rows.map((r, j) => (j === i ? { ...r, [k]: v } : r)))

  return (
    <div className="pj-terms">
      <div className="pj-terms-modes">
        {[['default', `Как обычно (${p.terms?.kind === 'default' && p.terms.due ? 'до ' + fdate(p.terms.due) : '30 дн. после отгрузки'})`],
          ['due', 'Срок оплаты'], ['plan', 'График / рассрочка']].map(([k, l]) => (
          <label key={k}><input type="radio" checked={mode === k} onChange={() => setMode(k)} /> {l}</label>
        ))}
      </div>
      {mode === 'due' && (
        <label className="pj-terms-due">Оплатить до <input type="date" value={due} onChange={(e) => setDue(e.target.value)} /></label>
      )}
      {mode === 'plan' && (
        <>
          <div className="pj-terms-fill">
            <span className="muted">Разбить остаток {money(Math.max(p.sold - Math.max(p.paid, 0), 0))} на</span>
            <input type="number" min="1" max="36" value={n} onChange={(e) => setN(Number(e.target.value))} />
            <span className="muted">платежей помесячно с</span>
            <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
            <button className="btn btn-ghost btn-sm" disabled={!from} onClick={fill}>Заполнить</button>
          </div>
          <table className="pj-terms-table">
            <thead><tr><th>Дата</th><th className="num">Сумма</th><th>Комментарий</th><th /></tr></thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i}>
                  <td><input type="date" value={r.date} onChange={(e) => setRow(i, 'date', e.target.value)} /></td>
                  <td><input type="number" min="0" step="0.01" value={r.amount} onChange={(e) => setRow(i, 'amount', e.target.value)} /></td>
                  <td><input value={r.note} placeholder="предоплата, 2-й платёж…" onChange={(e) => setRow(i, 'note', e.target.value)} /></td>
                  <td><button className="btn btn-ghost btn-sm" aria-label="Удалить строку" onClick={() => setRows(rows.filter((_, j) => j !== i))}>✕</button></td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="pj-terms-foot">
            <button className="btn btn-ghost btn-sm" onClick={() => setRows([...rows, { date: '', amount: '', note: '' }])}>+ платёж</button>
            <span className={base && Math.abs(total - base) > 1 ? 'pj-neg' : 'muted'}>
              Итого по графику {money(total)}{base ? ` из ${money(base)} продано` : ''}
              {base && total - base > 1 ? ' — больше суммы продаж' : ''}
              {base && base - total > 1 ? ` — без срока останется ${money(base - total)}` : ''}
            </span>
          </div>
          <p className="muted pj-terms-hint">График — на всю сумму договора, вместе с уже полученной предоплатой: портал сравнивает его со всеми оплатами покупателя нарастающим итогом.</p>
        </>
      )}
      {err && <p className="pj-neg">{err}</p>}
      <button className="btn btn-primary btn-sm" disabled={busy} onClick={save}>{busy ? 'Сохраняю…' : 'Сохранить условия'}</button>
    </div>
  )
}

// Подпись срока под названием проекта: просрочка — сколько дней и сколько
// денег; иначе ближайший платёж по сроку или графику.
function TermsBadge({ p, overdueDays }) {
  const tr = p.terms
  if (!tr || p.debt <= 1) return null
  if (tr.kind === 'default') {
    return p.days_waiting > 0
      ? <span className={p.days_waiting > overdueDays ? 'pj-neg' : 'muted'}>{p.days_waiting} дн.</span>
      : null
  }
  if (tr.overdue > 1) {
    return <span className="pj-neg">просрочка {tr.days_overdue} дн. · {money(tr.overdue)}</span>
  }
  if (tr.next) {
    return <span className="muted">{tr.kind === 'plan' ? 'платёж' : 'срок'} {short(tr.next.date)} · {money(tr.next.amount)}</span>
  }
  return null
}

const DAY = 86400000
const t = (iso) => new Date(iso + 'T00:00:00').getTime()
const fdate = (iso) => (iso ? iso.split('-').reverse().join('.') : '—')
const short = (iso) => (iso ? `${iso.slice(8, 10)}.${iso.slice(5, 7)}` : '—')
const money = (v) => formatMoney(Math.round(v || 0), '')
const RU_MONTHS = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг',
  'сен', 'окт', 'ноя', 'дек']

function Card({ p, onClose, overdueDays, onSaved }) {
  const st = STATUS[p.status] || STATUS.closed
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal pj-card" onClick={(e) => e.stopPropagation()}>
        <button className="pj-close" onClick={onClose} aria-label="Закрыть">✕</button>
        <h2>{p.name}</h2>
        <div className="pj-card-badges">
          <span className={`badge ${st.cls}`}>{st.label}</span>
          {p.no_contract && <span className="badge pj-st-bad">Без договора</span>}
          {p.terms?.kind === 'default' && p.days_waiting > 0 && (
            <span className="muted">ждём оплату {p.days_waiting} дн.
              {p.days_waiting > overdueDays ? ' — просрочка' : ''}</span>
          )}
          {p.terms?.kind !== 'default' && <TermsBadge p={p} overdueDays={overdueDays} />}
        </div>
        {p.objects.length > 0 && (
          <p className="muted pj-card-obj">Объект в 1С: {p.objects.join(' · ')}</p>
        )}
        <h3 className="pj-card-h">Поставка и монтаж</h3>
        <div className="pj-card-status">
          <div><span>Поставка</span><DeliveryCell d={p.delivery} /></div>
          <div><span>Монтаж</span><InstallCell i={p.install} /></div>
        </div>
        {p.note && <p className="pj-card-note">💬 {p.note}{p.mark_by ? <span className="muted"> — {p.mark_by}</span> : null}</p>}
        <MarkForm p={p} onSaved={onSaved} />
        <div className="pj-card-money">
          <div><span>Продано</span><b>{money(p.sold)}</b></div>
          <div><span>Оплачено</span><b>{money(p.paid)}</b>
            {p.paid_pct != null && <em>{p.paid_pct}%</em>}</div>
          <div><span>{p.debt < 0 ? 'Аванс' : 'Долг'}</span>
            <b className={p.debt > 1 ? 'pj-neg' : ''}>{money(Math.abs(p.debt))}</b></div>
          <div><span>Товар</span><b>{money(p.goods_cost)}</b></div>
          <div><span>Монтаж и расходы</span><b>{money(p.object_cost)}</b></div>
          <div><span>Маржа</span><b className={p.margin < 0 ? 'pj-neg' : ''}>{money(p.margin)}</b>
            {p.margin_pct != null && <em>{p.margin_pct}%</em>}</div>
        </div>
        <h3 className="pj-card-h">Условия оплаты</h3>
        {p.terms?.kind === 'plan' && (
          <div className="table-wrap">
            <table className="pj-plan">
              <thead><tr><th>Дата</th><th className="num">Сумма</th><th className="num">Нарастающим</th><th>Статус</th></tr></thead>
              <tbody>
                {p.terms.plan.map((r, i) => {
                  const k = PLAN_STATE[r.state] || PLAN_STATE.plan
                  return (
                    <tr key={i}>
                      <td>{fdate(r.date)}{r.note ? <div className="muted">{r.note}</div> : null}</td>
                      <td className="num">{money(r.amount)}</td>
                      <td className="num muted">{money(r.cum)}</td>
                      <td className={k.cls}>{k.text}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
            {p.terms.unplanned > 0 && <p className="pj-neg">Без срока: {money(p.terms.unplanned)} — график меньше суммы продаж.</p>}
          </div>
        )}
        {p.terms?.kind === 'due' && (
          <p className={p.terms.overdue > 1 ? 'pj-neg' : 'muted'}>
            Срок оплаты {fdate(p.terms.due)}{p.terms.overdue > 1 ? ` — просрочено ${p.terms.days_overdue} дн., ${money(p.terms.overdue)}` : ''}
          </p>
        )}
        <TermsForm key={`${p.name}-${p.terms?.kind}-${p.terms?.due}-${(p.terms?.plan || []).length}`} p={p} onSaved={onSaved} />
        <h3 className="pj-card-h">Этапы</h3>
        <ul className="pj-card-stages">
          {p.stages.map((s, i) => (
            <li key={i}>
              <i className={`pj-dot pj-s-${s.kind}${s.kind === 'wait' && ['overdue', 'nopay'].includes(p.status) ? ' pj-late' : ''}`} />
              {STAGE_LABEL[s.kind] || s.label}: {fdate(s.start)}
              {s.end !== s.start ? ` – ${s.open ? 'сейчас' : fdate(s.end)}` : ''}
            </li>
          ))}
        </ul>
        <h3 className="pj-card-h">История по 1С</h3>
        <div className="table-wrap pj-card-events">
          <table>
            <thead><tr><th>Дата</th><th>Что</th><th>Документ</th><th className="num">Сумма</th></tr></thead>
            <tbody>
              {p.events.map((e, i) => (
                <tr key={i}>
                  <td>{fdate(e.date)}</td>
                  <td>{EVENT_LABEL[e.kind] || e.kind}{e.note ? <div className="muted">{e.note}</div> : null}</td>
                  <td className="muted">{(e.doc || '').replace(/ от .*/, '')}</td>
                  <td className={`num ${['payment', 'refund'].includes(e.kind) ? 'pj-pos' : ''}`}>{money(e.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export default function ProjectsPage() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [filter, setFilter] = useState('all')
  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(null)

  function load() {
    return api.bcProjects().then((d) => {
      setData(d)
      // Открытая карточка — обновлённая версия того же проекта.
      setOpen((cur) => (cur ? d.projects.find((x) => x.name === cur.name) || null : cur))
    }).catch((e) => setError(e.message))
  }
  useEffect(() => { load() }, [])

  const rows = useMemo(() => {
    if (!data) return []
    const f = FILTERS.find((x) => x.key === filter)
    const q = query.trim().toLowerCase()
    return data.projects.filter((p) => (!f.test || f.test(p))
      && (!q || p.name.toLowerCase().includes(q)
        || p.objects.some((o) => o.toLowerCase().includes(q))))
  }, [data, filter, query])

  // Шкала: с первого месяца, где что-то было, до конца текущего месяца.
  const scale = useMemo(() => {
    if (!data || !data.projects.length) return null
    const starts = data.projects.map((p) => t(p.start))
    const s0 = new Date(Math.min(...starts))
    const from = new Date(s0.getFullYear(), s0.getMonth(), 1).getTime()
    const td = new Date(data.today + 'T00:00:00')
    const to = new Date(td.getFullYear(), td.getMonth() + 1, 1).getTime()
    const months = []
    for (let d = new Date(from); d.getTime() < to; d.setMonth(d.getMonth() + 1)) {
      const a = d.getTime()
      const b = new Date(d.getFullYear(), d.getMonth() + 1, 1).getTime()
      months.push({ label: `${RU_MONTHS[d.getMonth()]} ${String(d.getFullYear()).slice(2)}`,
        left: ((a - from) / (to - from)) * 100, width: ((b - a) / (to - from)) * 100 })
    }
    const pos = (iso) => ((t(iso) - from) / (to - from)) * 100
    return { from, to, months, pos, today: pos(data.today) }
  }, [data])

  if (error) return <div className="page"><p className="sc-diff">Ошибка: {error}</p></div>
  if (!data) return <div className="page"><p className="muted">Загрузка…</p></div>
  if (!data.available) {
    return (
      <div className="page">
        <div className="page-header"><h1>Проекты Blue Carbon</h1></div>
        <p className="muted">Журнал проводок управленки Blue Carbon ещё не загружен.</p>
      </div>
    )
  }

  const s = data.summary
  const overdueDays = data.overdue_days

  return (
    <div className="page pj-page">
      <div className="page-header">
        <h1>Проекты Blue Carbon</h1>
        <span className="muted">по управленке 1С, данные по {fdate(data.data_until)}</span>
      </div>

      <div className="pj-tiles">
        <div className="pj-tile"><span>В работе</span><b>{s.active}</b><em>из {s.projects} объектов</em></div>
        <div className="pj-tile"><span>Поставлено / установлено</span><b>{s.delivered} / {s.installed}</b>
          <em>не отгружено {s.not_delivered} · монтаж идёт {s.install_progress} · подтвердить {s.install_check}</em></div>
        <div className="pj-tile"><span>Продано</span><b>{money(s.sold)}</b><em>оплачено {money(s.paid)}</em></div>
        <div className="pj-tile pj-tile-warn"><span>Ждём оплату</span><b>{money(s.debt)}</b>
          <em>по срокам за 30 дн. {money(s.due_30)} · авансы {money(s.advances)}</em></div>
        <div className="pj-tile pj-tile-bad"><span>Просрочено</span><b>{money(s.overdue)}</b>
          <em>{s.no_contract ? `без договора: ${s.no_contract}` : 'все с договором'}</em></div>
        <div className="pj-tile"><span>Маржа</span><b>{money(s.margin)}</b>
          <em>{s.sold ? Math.round((s.margin / s.sold) * 100) : 0}% — товар и монтаж</em></div>
      </div>

      <div className="pj-tools">
        <div className="pj-filters">
          {FILTERS.map((f) => (
            <button key={f.key} className={`btn btn-sm ${filter === f.key ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => setFilter(f.key)}>
              {f.label}
              <span className="pj-count">{f.test ? data.projects.filter(f.test).length : data.projects.length}</span>
            </button>
          ))}
        </div>
        <input className="pj-search" placeholder="Клиент или объект…" value={query}
          onChange={(e) => setQuery(e.target.value)} />
      </div>

      <div className="pj-legend">
        <span><i className="pj-dot pj-s-prepay" />Предоплата → отгрузка</span>
        <span><i className="pj-dot pj-s-install" />Монтаж и расходы</span>
        <span><i className="pj-dot pj-s-ship" />Отгрузки / акты</span>
        <span><i className="pj-dot pj-s-wait" />Ждём оплату</span>
        <span><i className="pj-dot pj-s-wait pj-late" />Просрочка</span>
        <span><i className="pj-dot pj-s-pay" />Оплата после отгрузки</span>
        <span><i className="pj-mark-pay" />Оплата</span>
        <span><i className="pj-mark-due pj-due-plan" />Срок / платёж по графику</span>
        <span><b className="pj-ok">✓</b> Установлено</span>
      </div>

      <div className="pj-gantt-wrap">
        <div className="pj-gantt">
          <div className="pj-row pj-head">
            <div className="pj-name">Объект</div>
            <div className="pj-track">
              {scale.months.map((m) => (
                <div key={m.label} className="pj-month" style={{ left: `${m.left}%`, width: `${m.width}%` }}>{m.label}</div>
              ))}
            </div>
            <div className="pj-stats pj-stats-head"><span>Поставка</span><span>Монтаж</span></div>
            <div className="pj-money pj-money-head">
              <span>Продано</span><span>Оплачено</span><span>Долг</span><span>Маржа</span>
            </div>
          </div>
          {rows.map((p) => {
            const st = STATUS[p.status] || STATUS.closed
            const late = ['overdue', 'nopay'].includes(p.status)
            return (
              <div key={p.name} className="pj-row" onClick={() => setOpen(p)} role="button" tabIndex={0}
                onKeyDown={(e) => e.key === 'Enter' && setOpen(p)}>
                <div className="pj-name">
                  <div className="pj-title" title={p.name}>{p.name}</div>
                  <div className="pj-sub">
                    <span className={`badge ${st.cls}`}>{st.label}</span>
                    {p.no_contract && <span className="badge pj-st-bad">без договора</span>}
                    <TermsBadge p={p} overdueDays={overdueDays} />
                  </div>
                </div>
                <div className="pj-track">
                  {scale.months.map((m) => (
                    <div key={m.label} className="pj-grid" style={{ left: `${m.left}%` }} />
                  ))}
                  <div className="pj-today" style={{ left: `${scale.today}%` }} />
                  {p.stages.map((sg, i) => {
                    if (sg.kind === 'installed') {
                      return <b key={i} className="pj-mark-inst" style={{ left: `${scale.pos(sg.start)}%` }}
                        title={`Установлено ${fdate(sg.start)}`}>✓</b>
                    }
                    const left = scale.pos(sg.start)
                    const width = Math.max(scale.pos(sg.end) - left, 0.6)
                    return (
                      <div key={i}
                        className={`pj-bar pj-s-${sg.kind}${sg.kind === 'wait' && late ? ' pj-late' : ''}${sg.kind === 'ship' ? ' pj-thin' : ''}`}
                        style={{ left: `${left}%`, width: `${width}%` }}
                        title={`${STAGE_LABEL[sg.kind] || sg.label}: ${fdate(sg.start)}${sg.end !== sg.start ? ' – ' + (sg.open ? 'сейчас' : fdate(sg.end)) : ''}`} />
                    )
                  })}
                  {p.terms?.kind === 'plan' && p.terms.plan.map((r, i) => (
                    <i key={`d${i}`} className={`pj-mark-due pj-due-${r.state}`} style={{ left: `${scale.pos(r.date)}%` }}
                      title={`По графику ${fdate(r.date)}: ${money(r.amount)} — ${(PLAN_STATE[r.state] || PLAN_STATE.plan).text}`} />
                  ))}
                  {p.terms?.kind === 'due' && (
                    <i className={`pj-mark-due pj-due-${p.terms.overdue > 1 ? 'late' : p.debt > 1 ? 'plan' : 'paid'}`}
                      style={{ left: `${scale.pos(p.terms.due)}%` }} title={`Срок оплаты ${fdate(p.terms.due)}`} />
                  )}
                  {p.events.filter((e) => e.kind === 'payment').map((e, i) => (
                    <i key={i} className="pj-mark-pay" style={{ left: `${scale.pos(e.date)}%` }}
                      title={`Оплата ${fdate(e.date)}: ${money(e.amount)}`} />
                  ))}
                </div>
                <div className="pj-stats">
                  <DeliveryCell d={p.delivery} />
                  <InstallCell i={p.install} />
                </div>
                <div className="pj-money">
                  <span>{p.sold ? money(p.sold) : '—'}</span>
                  <span className="pj-paid">
                    {p.paid_pct != null ? (
                      <>
                        <b>{p.paid_pct}%</b>
                        <span className="pj-paid-bar"><i style={{ width: `${Math.min(p.paid_pct, 100)}%` }} /></span>
                      </>
                    ) : (p.paid ? money(p.paid) : '—')}
                  </span>
                  <span className={p.debt > 1 ? 'pj-neg' : p.debt < -1 ? 'pj-pos' : 'muted'}>
                    {p.debt > 1 ? money(p.debt) : p.debt < -1 ? `аванс ${money(-p.debt)}` : '0'}
                  </span>
                  <span className={p.margin < 0 ? 'pj-neg' : ''}>
                    {p.margin_pct != null ? `${p.margin_pct}%` : '—'}
                  </span>
                </div>
              </div>
            )
          })}
          {!rows.length && <p className="muted pj-empty">Ничего не найдено.</p>}
        </div>
      </div>
      <p className="muted pj-note">
        Проект — покупатель в 1С. Этапы собраны из журнала проводок: предоплата —
        оплаты до первой отгрузки, монтаж — расходы на счёте 7400.1 по объекту,
        отгрузка — реализации, «ждём оплату» — от последней отгрузки, пока есть
        долг. Просрочка — по сроку или графику оплаты из карточки, а без них —
        через {overdueDays} дн. после последней отгрузки. Маржа — продажи минус себестоимость товара и расходы по объекту.
        Сегодня — вертикальная линия. Нажмите на строку — откроется карточка.
      </p>
      {open && <Card p={open} onClose={() => setOpen(null)} overdueDays={overdueDays} onSaved={load} />}
    </div>
  )
}
