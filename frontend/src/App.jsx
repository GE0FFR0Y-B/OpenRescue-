import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import { useAuth } from './auth.jsx'
import { useI18n } from './i18n/index.jsx'
import Home from './pages/Home.jsx'
import NewReport from './pages/NewReport.jsx'
import Track from './pages/Track.jsx'
import { Login, Reset } from './pages/Login.jsx'
import Queue from './pages/Queue.jsx'
import ReportDetail from './pages/ReportDetail.jsx'
import MapPage from './pages/MapPage.jsx'
import Teams from './pages/Teams.jsx'
import Missions from './pages/Missions.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Notifications from './pages/Notifications.jsx'
import Admin from './pages/Admin.jsx'
import Profile from './pages/Profile.jsx'
import { Status, Privacy, NotFound } from './pages/Misc.jsx'

function Private({ perms, children }) {
  const { user, ready, can } = useAuth()
  const { t } = useI18n()
  const loc = useLocation()
  if (!ready) return <p className="page">{t('common.loading')}</p>
  if (!user) return <Navigate to="/login" state={{ from: loc.pathname }} replace />
  if (user.must_change_password && loc.pathname !== '/profile') return <Navigate to="/profile" replace />
  if (user.mfa_setup_required && loc.pathname !== '/profile') return <Navigate to="/profile" replace />
  if (perms && !perms.some(can)) return <div className="page"><p className="alert alert-error">{t('err.forbidden')}</p></div>
  return children
}

export default function App() {
  const { user } = useAuth()
  const home = user ? (user.role === 'admin' ? '/admin' : user.role.startsWith('team') ? '/missions' : user.role === 'auditor' ? '/dashboard' : '/queue') : null
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={home ? <Navigate to={home} replace /> : <Home />} />
        <Route path="report" element={<NewReport />} />
        <Route path="track" element={<Track />} />
        <Route path="login" element={<Login />} />
        <Route path="reset" element={<Reset />} />
        <Route path="status" element={<Status />} />
        <Route path="privacy" element={<Privacy />} />
        <Route path="queue" element={<Private perms={['report.read', 'report.read_masked']}><Queue /></Private>} />
        <Route path="reports/new" element={<Private perms={['report.create']}><NewReport staff /></Private>} />
        <Route path="reports/:id" element={<Private perms={['report.read', 'report.read_masked', 'mission.read']}><ReportDetail /></Private>} />
        <Route path="map" element={<Private perms={['map.read']}><MapPage /></Private>} />
        <Route path="teams" element={<Private perms={['team.read']}><Teams /></Private>} />
        <Route path="missions" element={<Private perms={['mission.read']}><Missions /></Private>} />
        <Route path="dashboard" element={<Private perms={['dashboard.read']}><Dashboard /></Private>} />
        <Route path="notifications" element={<Private><Notifications /></Private>} />
        <Route path="admin" element={<Private perms={['admin.users', 'audit.read']}><Admin /></Private>} />
        <Route path="profile" element={<Private><Profile /></Private>} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
