import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import { useAuth } from './auth'
import Login from './pages/Login'
import AnalyticsPage from './pages/AnalyticsPage'
import DashboardPage from './pages/DashboardPage'
import AgentsPage from './pages/AgentsPage'
import DebtPage from './pages/DebtPage'
import CalendarPage from './pages/CalendarPage'
import ChecksPage from './pages/ChecksPage'
import ContoursPage from './pages/ContoursPage'
import PaymentsPage from './pages/PaymentsPage'
import ApprovalsPage from './pages/ApprovalsPage'
import UsersPage from './pages/UsersPage'
import UnitEconomicsPage from './pages/UnitEconomicsPage'
import BudgetPage from './pages/BudgetPage'
import StockPage from './pages/StockPage'
import AccountingPage from './pages/AccountingPage'
import WorkPage from './pages/WorkPage'
import OperationsPage from './pages/OperationsPage'
import SalesDocPage from './pages/SalesDocPage'
import IdMatchPage from './pages/IdMatchPage'
import TaxPage from './pages/TaxPage'
import ProjectsPage from './pages/ProjectsPage'

function Protected({ children, adminOnly = false }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="center muted">Загрузка…</div>
  if (!user) return <Navigate to="/login" replace />
  if (adminOnly && user.role !== 'admin') return <Navigate to="/" replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="calendar" element={<CalendarPage />} />
        <Route path="payments" element={<PaymentsPage />} />
        <Route path="approvals" element={<ApprovalsPage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="checks" element={<ChecksPage />} />
        <Route path="debt" element={<DebtPage />} />
        <Route path="agents" element={<AgentsPage />} />
        <Route path="budget" element={<BudgetPage />} />
        <Route path="stock" element={<StockPage />} />
        <Route path="operations" element={<OperationsPage />} />
        <Route path="salesdoc" element={<SalesDocPage />} />
        <Route path="id-match" element={<IdMatchPage />} />
        <Route path="tax" element={<TaxPage />} />
        <Route path="contours" element={<ContoursPage />} />
        <Route path="projects" element={<ProjectsPage />} />
        <Route path="accounting" element={<AccountingPage />} />
        <Route path="work" element={<WorkPage />} />
        <Route
          path="tools/unit-economics"
          element={
            <Protected adminOnly>
              <UnitEconomicsPage />
            </Protected>
          }
        />
        <Route
          path="users"
          element={
            <Protected adminOnly>
              <UsersPage />
            </Protected>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
