import { useEffect, useRef, useState } from 'react'
import Calendar from '../components/Calendar'
import PaymentModal from '../components/PaymentModal'
import { CashForecast, PaymentsList } from '../components/PaymentsViews'
import {
  AccountCards,
  AccountsModal,
  BudgetView,
  HistoryView,
  Overview,
  TransferModal,
} from '../components/TreasuryViews'
import { api } from '../api'
import { useAuth } from '../auth'
import { DIRECTION_LABELS, STATUS_LABELS, formatMoney, toISODate } from '../utils'

const VIEWS = [
  ['overview', 'Обзор'],
  ['calendar', 'Календарь'],
  ['list', 'Список'],
  ['forecast', 'Прогноз'],
  ['budget', 'Бюджет'],
  ['history', 'История'],
]

export default function CalendarPage() {
  const { can } = useAuth()
  const now = new Date()
  const [year, setYear] = useState(now.getFullYear())
  const [month, setMonth] = useState(now.getMonth())
  const [allPayments, setAllPayments] = useState(null)
  const [accounts, setAccounts] = useState([])
  const [error, setError] = useState(null)
  // {type:'day', date} — платежи дня; {type:'form', date, payment} — форма;
  // {type:'accounts'} — счета; {type:'transfer'} — перевод
  const [modal, setModal] = useState(null)
  const [notice, setNotice] = useState(null)
  const fileRef = useRef(null)
  const [view, setView] = useState(() => {
    try {
      const v = localStorage.getItem('payments-view')
      return VIEWS.some(([k]) => k === v) ? v : 'overview'
    } catch {
      return 'overview'
    }
  })

  function switchView(v) {
    setView(v)
    try {
      localStorage.setItem('payments-view', v)
    } catch {
      /* не запоминаем */
    }
  }

  // Платежей в календаре сотни, не сотни тысяч: грузим все разом, а месяц,
  // список, прогноз и бюджет считаем из одного набора.
  async function load() {
    setError(null)
    try {
      const [p, a] = await Promise.all([api.listPayments(), api.treasuryAccounts()])
      setAllPayments(p)
      setAccounts(a)
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const dateFrom = toISODate(new Date(year, month, 1))
  const dateTo = toISODate(new Date(year, month + 1, 0))
  const payments = (allPayments || []).filter((p) => p.due_date >= dateFrom && p.due_date <= dateTo)
  const monthIn = payments
    .filter((p) => p.direction === 'incoming' && !p.transfer_id)
    .reduce((s, p) => s + Number(p.amount), 0)
  const monthOut = payments
    .filter((p) => p.direction === 'outgoing' && !p.transfer_id)
    .reduce((s, p) => s + Number(p.amount), 0)

  function prev() {
    if (month === 0) {
      setMonth(11)
      setYear((y) => y - 1)
    } else setMonth((m) => m - 1)
  }
  function next() {
    if (month === 11) {
      setMonth(0)
      setYear((y) => y + 1)
    } else setMonth((m) => m + 1)
  }
  function today() {
    setYear(now.getFullYear())
    setMonth(now.getMonth())
  }

  function onDayClick(iso) {
    setModal({ type: 'day', date: iso })
  }

  async function save(data) {
    if (modal?.payment?.id) await api.updatePayment(modal.payment.id, data)
    else await api.createPayment(data)
    await load()
  }

  async function markPaid(p) {
    try {
      await api.updatePayment(p.id, { status: 'paid' })
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  // Excel в формате «Движение денег по дням»: Дата, Кому / за что, Приход,
  // Расход, Статья. Повторная загрузка того же файла дублей не создаёт.
  async function importFile(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setError(null)
    setNotice(null)
    try {
      const r = await api.importPayments(file)
      setNotice(`Добавлено платежей: ${r.added}` +
        (r.duplicates ? `, уже были в календаре: ${r.duplicates}` : '') +
        (r.skipped ? `, строк без даты пропущено: ${r.skipped}` : ''))
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  async function removePayment(p) {
    const what = p.transfer_id ? `перевод «${p.title}» (обе половины)` : `платёж «${p.title}»`
    if (!confirm(`Удалить ${what}?`)) return
    try {
      await api.deletePayment(p.id)
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const newPayment = (direction) =>
    setModal({ type: 'form', date: toISODate(new Date()), direction })

  return (
    <div>
      <AccountCards
        accounts={accounts}
        canEdit={can.editPayments}
        onManage={() => setModal({ type: 'accounts' })}
      />

      <div className="tr-bar-row">
        <div className="ops-tabs tr-tabs">
          {VIEWS.map(([key, label]) => (
            <button
              key={key}
              className={`ops-tab ${view === key ? 'active' : ''}`}
              onClick={() => switchView(key)}
            >
              {label}
            </button>
          ))}
        </div>
        {can.editPayments && (
          <div className="summary-actions">
            <input ref={fileRef} type="file" accept=".xlsx,.xlsm" hidden onChange={importFile} />
            <button className="btn" onClick={() => fileRef.current?.click()} title="Импорт платёжного календаря из Excel">
              Импорт
            </button>
            <button className="btn" onClick={() => setModal({ type: 'transfer' })}>
              ⇄ Перевод
            </button>
            <button className="btn" onClick={() => newPayment('outgoing')}>
              − Расход
            </button>
            <button className="btn btn-primary" onClick={() => newPayment('incoming')}>
              + Приход
            </button>
          </div>
        )}
      </div>

      {error && <div className="error">{error}</div>}
      {notice && <div className="notice">{notice}</div>}
      {!allPayments && !error && <div className="muted center">Загрузка…</div>}

      {allPayments && view === 'overview' && (
        <Overview
          payments={allPayments}
          accounts={accounts}
          canEdit={can.editPayments}
          onMarkPaid={markPaid}
          onOpen={switchView}
        />
      )}

      {allPayments && view === 'calendar' && (
        <>
          <div className="summary-bar">
            <div className="summary-card summary-in">
              <span className="summary-label">Поступления за месяц</span>
              <span className="summary-value">{formatMoney(monthIn)}</span>
            </div>
            <div className="summary-card summary-out">
              <span className="summary-label">Списания за месяц</span>
              <span className="summary-value">{formatMoney(monthOut)}</span>
            </div>
            <div className="summary-card summary-balance">
              <span className="summary-label">Сальдо месяца</span>
              <span className="summary-value">{formatMoney(monthIn - monthOut)}</span>
            </div>
            <div className="summary-card">
              <span className="summary-label">Платежей</span>
              <span className="summary-value">{payments.length}</span>
            </div>
          </div>
          <Calendar
            year={year}
            month={month}
            payments={payments}
            onPrev={prev}
            onNext={next}
            onToday={today}
            onDayClick={onDayClick}
          />
        </>
      )}

      {allPayments && view === 'list' && (
        <PaymentsList
          payments={allPayments}
          accounts={accounts}
          canEdit={can.editPayments}
          onEdit={(p) => setModal({ type: 'form', date: p.due_date, payment: p })}
          onDelete={removePayment}
          onMarkPaid={markPaid}
        />
      )}

      {allPayments && view === 'forecast' && (
        <CashForecast
          payments={allPayments}
          accounts={accounts}
          canEdit={can.editPayments}
          onMarkPaid={markPaid}
          onEdit={(p) => setModal({ type: 'form', date: p.due_date, payment: p })}
          onDelete={removePayment}
        />
      )}
      {allPayments && view === 'budget' && <BudgetView payments={allPayments} />}
      {allPayments && view === 'history' && <HistoryView payments={allPayments} accounts={accounts} />}

      {modal?.type === 'day' && (
        <DayModal
          date={modal.date}
          payments={payments.filter((p) => p.due_date === modal.date)}
          canEdit={can.editPayments}
          onClose={() => setModal(null)}
          onAdd={() => setModal({ type: 'form', date: modal.date })}
          onEdit={(p) => setModal({ type: 'form', date: modal.date, payment: p })}
          onDelete={removePayment}
        />
      )}

      {modal?.type === 'form' && (
        <PaymentModal
          initial={modal.payment || { due_date: modal.date, direction: modal.direction || 'outgoing' }}
          accounts={accounts}
          onClose={() => setModal(null)}
          onSave={save}
        />
      )}

      {modal?.type === 'accounts' && (
        <AccountsModal onClose={() => setModal(null)} onChanged={load} />
      )}

      {modal?.type === 'transfer' && (
        <TransferModal accounts={accounts} onClose={() => setModal(null)} onSaved={load} />
      )}
    </div>
  )
}

function formatDayTitle(iso) {
  const [y, m, d] = iso.split('-')
  return `${d}.${m}.${y}`
}

function DayModal({ date, payments, canEdit, onClose, onAdd, onEdit, onDelete }) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="day-modal-header">
          <h2>{formatDayTitle(date)}</h2>
          {canEdit && (
            <button className="btn btn-primary btn-sm" onClick={onAdd}>
              + Добавить платёж
            </button>
          )}
        </div>

        {payments.length === 0 ? (
          <div className="muted center">На этот день платежей нет</div>
        ) : (
          <div className="day-list">
            {payments.map((p) => (
              <div key={p.id} className="day-item">
                <div className="day-item-main">
                  <div className="day-item-title">{p.title}</div>
                  <div className="day-item-sub">
                    {DIRECTION_LABELS[p.direction]}
                    {p.counterparty ? ` · ${p.counterparty}` : ''}
                  </div>
                </div>
                <div className="day-item-right">
                  <div
                    className={`day-item-amount ${
                      p.direction === 'incoming' ? 'pos' : 'neg'
                    }`}
                  >
                    {p.direction === 'incoming' ? '+' : '−'}
                    {formatMoney(p.amount, p.currency)}
                  </div>
                  <span className={`badge badge-${p.status}`}>
                    {STATUS_LABELS[p.status]}
                  </span>
                </div>
                {canEdit && (
                  <div className="day-item-actions">
                    <button className="btn btn-sm" onClick={() => onEdit(p)}>
                      ✎
                    </button>
                    <button
                      className="btn btn-sm btn-danger"
                      onClick={() => onDelete(p)}
                    >
                      🗑
                    </button>
                  </div>
                )}
              </div>
            ))}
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
