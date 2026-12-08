import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { Empty, ErrorBox } from '../components/ui.jsx'
import { usePoll } from '../components/shared.js'

export default function Notifications() {
  const { t, fmt } = useI18n()
  const { user, refresh } = useAuth()
  const [d, setD] = useState({ items: [], unread: 0 })
  const [error, setError] = useState(null)
  const load = () => api('/notifications').then(setD).catch(setError)
  usePoll(load, [], 20000)
  const read = async (id) => { await api(`/notifications/${id}/read`, { method: 'POST' }); load() }
  const all = async () => { await api('/notifications/read-all', { method: 'POST' }); load() }
  const toggleMail = async (e) => { await api('/auth/me', { method: 'PATCH', body: { notify_email: e.target.checked } }); refresh() }
  const link = (n) => (n.report_id && user.role !== 'admin' ? `/reports/${n.report_id}` : null)
  return (
    <div className="page narrow">
      <div className="titlebar"><h1>{t('notif.title')}</h1><button className="btn" onClick={all} disabled={!d.unread}>{t('notif.read_all')}</button></div>
      <ErrorBox error={error} />
      <p className="hint">{t('notif.neutral')}</p>
      <ul className="notifs">
        {d.items.length === 0 && <Empty>{t('notif.empty')}</Empty>}
        {d.items.map((n) => (
          <li key={n.id} className={n.read ? 'read' : 'unread'}>
            <span>{!n.read && <span className="dot" aria-label={t('notif.unread_one')}>●</span>} {t(`notif.t.${n.template}`)} {n.report_reference && <span className="mono">{n.report_reference}</span>}</span>
            <small>{fmt(n.created_at)}</small>
            {link(n) && <Link to={link(n)} onClick={() => !n.read && read(n.id)}>{t('report.open')}</Link>}
            {!n.read && <button className="linklike" onClick={() => read(n.id)}>{t('notif.mark_read')}</button>}
          </li>
        ))}
      </ul>
      <h2>{t('notif.prefs')}</h2>
      <label className="check"><input type="checkbox" checked={!!user.notify_email} onChange={toggleMail} /> {t('notif.pref_email')}</label>
      <p className="hint">{t('notif.pref_hint')}</p>
    </div>
  )
}
