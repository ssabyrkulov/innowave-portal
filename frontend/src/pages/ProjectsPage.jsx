import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'
import { formatMoney } from '../utils'

// Проекты Blue Carbon: каждый объект — строка диаграммы Ганта с этапами из
// журнала проводок управленки (предоплата, монтаж, отгрузки, ожидание
// оплаты) и деньги рядом. Всё считает бэкенд по 1С, ручных полей пока нет.

const STATUS = {
  overdue: { label: 'Оплата просрочена', cls: 'pj-st-bad' },
  nopay: { label: 'Не платили', cls: 'pj-st-bad' },
  waiting: { label: 'Ждём оплату', cls: 'pj-st-warn' },
  prepaid: { label: 'Аванс', cls: 'pj-st-info' },
  install: { label: 'Монтаж без продажи', cls: 'pj-st-info' },
  tail: { label: 'Хвост оплаты', cls: 'pj-st-muted' },
  closed: { label: 'Закрыт', cls: 'pj-st-ok' },
}

const FILTERS = [
  { key: 'all', label: 'Все' },
  { key: 'bad', label: 'Просрочено', test: (p) => ['overdue', 'nopay'].includes(p.status) },
  { key: 'waiting', label: 'Ждём оплату', test: (p) => p.status === 'waiting' },
  { key: 'open', label: 'В работе', test: (p) => !['closed', 'tail'].includes(p.status) },
  { key: 'closed', label: 'Закрытые', test: (p) => ['closed', 'tail'].includes(p.status) },
]

const STAGE_LABEL = {
  prepay: 'Предоплата → отгрузка',
  install: 'Монтаж и расходы по объекту',
  ship: 'Отгрузки / акты',
  wait: 'Ждём оплату',
  pay: 'Оплата после отгрузки',
}

const EVENT_LABEL = {
  sale: 'Отгрузка / акт', return: 'Возврат / сторно', payment: 'Оплата',
  refund: 'Возврат денег', cost: 'Расход по объекту',
}

const DAY = 86400000
const t = (iso) => new Date(iso + 'T00:00:00').getTime()
const fdate = (iso) => (iso ? iso.split('-').reverse().join('.') : '—')
const short = (iso) => (iso ? `${iso.slice(8, 10)}.${iso.slice(5, 7)}` : '—')
const money = (v) => formatMoney(Math.round(v || 0), '')
const RU_MONTHS = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг',
  'сен', 'окт', 'ноя', 'дек']

function Card({ p, onClose, overdueDays }) {
  const st = STATUS[p.status] || STATUS.closed
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal pj-card" onClick={(e) => e.stopPropagation()}>
        <button className="pj-close" onClick={onClose} aria-label="Закрыть">✕</button>
        <h2>{p.name}</h2>
        <div className="pj-card-badges">
          <span className={`badge ${st.cls}`}>{st.label}</span>
          {p.no_contract && <span className="badge pj-st-bad">Без договора</span>}
          {p.days_waiting > 0 && (
            <span className="muted">ждём оплату {p.days_waiting} дн.
              {p.days_waiting > overdueDays ? ' — просрочка' : ''}</span>
          )}
        </div>
        {p.objects.length > 0 && (
          <p className="muted pj-card-obj">Объект в 1С: {p.objects.join(' · ')}</p>
        )}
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
        <h3 className="pj-card-h">Этапы</h3>
        <ul className="pj-card-stages">
          {p.stages.map((s, i) => (
            <li key={i}>
              <i className={`pj-dot pj-s-${s.kind}${s.kind === 'wait' && p.days_waiting > overdueDays ? ' pj-late' : ''}`} />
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

  useEffect(() => {
    api.bcProjects().then(setData).catch((e) => setError(e.message))
  }, [])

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
        <div className="pj-tile"><span>Продано</span><b>{money(s.sold)}</b><em>оплачено {money(s.paid)}</em></div>
        <div className="pj-tile pj-tile-warn"><span>Ждём оплату</span><b>{money(s.debt)}</b>
          <em>авансы покупателей {money(s.advances)}</em></div>
        <div className="pj-tile pj-tile-bad"><span>Просрочено (&gt; {overdueDays} дн.)</span><b>{money(s.overdue)}</b>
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
            <div className="pj-money pj-money-head">
              <span>Продано</span><span>Оплачено</span><span>Долг</span><span>Маржа</span>
            </div>
          </div>
          {rows.map((p) => {
            const st = STATUS[p.status] || STATUS.closed
            const late = p.days_waiting > overdueDays
            return (
              <div key={p.name} className="pj-row" onClick={() => setOpen(p)} role="button" tabIndex={0}
                onKeyDown={(e) => e.key === 'Enter' && setOpen(p)}>
                <div className="pj-name">
                  <div className="pj-title" title={p.name}>{p.name}</div>
                  <div className="pj-sub">
                    <span className={`badge ${st.cls}`}>{st.label}</span>
                    {p.no_contract && <span className="badge pj-st-bad">без договора</span>}
                    {p.days_waiting > 0 && <span className={late ? 'pj-neg' : 'muted'}>{p.days_waiting} дн.</span>}
                  </div>
                </div>
                <div className="pj-track">
                  {scale.months.map((m) => (
                    <div key={m.label} className="pj-grid" style={{ left: `${m.left}%` }} />
                  ))}
                  <div className="pj-today" style={{ left: `${scale.today}%` }} />
                  {p.stages.map((sg, i) => {
                    const left = scale.pos(sg.start)
                    const width = Math.max(scale.pos(sg.end) - left, 0.6)
                    return (
                      <div key={i}
                        className={`pj-bar pj-s-${sg.kind}${sg.kind === 'wait' && late ? ' pj-late' : ''}${sg.kind === 'ship' ? ' pj-thin' : ''}`}
                        style={{ left: `${left}%`, width: `${width}%` }}
                        title={`${STAGE_LABEL[sg.kind] || sg.label}: ${fdate(sg.start)}${sg.end !== sg.start ? ' – ' + (sg.open ? 'сейчас' : fdate(sg.end)) : ''}`} />
                    )
                  })}
                  {p.events.filter((e) => e.kind === 'payment').map((e, i) => (
                    <i key={i} className="pj-mark-pay" style={{ left: `${scale.pos(e.date)}%` }}
                      title={`Оплата ${fdate(e.date)}: ${money(e.amount)}`} />
                  ))}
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
                    {p.margin_pct != null ? `${p.margin_pct}%` : money(-p.object_cost)}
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
        долг. Маржа — продажи минус себестоимость товара и расходы по объекту.
        Сегодня — вертикальная линия. Нажмите на строку — откроется карточка.
      </p>
      {open && <Card p={open} onClose={() => setOpen(null)} overdueDays={overdueDays} />}
    </div>
  )
}
