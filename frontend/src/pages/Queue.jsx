import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, qs } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { Empty, ErrorBox, Pagination, PriorityBadge, StatusBadge } from '../components/ui.jsx'
import { usePublicConfigShared, usePoll } from '../components/shared.js'

const STATUSES = ['new', 'verifying', 'qualified', 'assigned', 'in_progress', 'awaiting_info', 'resolved', 'closed', 'cancelled']

export default function Queue() {
  const { t, fmt, lbl, name } = useI18n()
  const { can } = useAuth()
  const cfg = usePublicConfigShared()
  const [f, setF] = useState({ q: '', status: '', category: '', priority: '', zone: '', sort: 'priority' })
  const [page, setPage] = useState(1)
  const [data, setData] = useState({ items: [], total: 0 })
  const [zones, setZones] = useState([])
  const [error, setError] = useState(null)
  const [auto, setAuto] = useState(true)

  usePoll(() => api('/admin/zones').then(setZones).catch(() => {}), [], 600000)
  usePoll(() => {
    api(`/reports${qs({ ...f, page, page_size: 20 })}`).then((d) => { setData(d); setError(null) }).catch(setError)
  }, [f, page, auto], auto ? 20000 : 3600000)
  const set = (k) => (e) => { setF({ ...f, [k]: e.target.value }); setPage(1) }

  return (
    <div className="page">
      <div className="titlebar">
        <h1>{t('queue.title')}</h1>
        <div className="row">
          <label className="check"><input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} /> {t('queue.auto')}</label>
          {can('report.create') && <Link className="btn btn-primary" to="/reports/new">{t('queue.new_phone')}</Link>}
        </div>
      </div>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <input aria-label={t('queue.search')} placeholder={t('queue.search')} value={f.q} onChange={set('q')} />
        <select aria-label={t('report.status')} value={f.status} onChange={set('status')}><option value="">{t('queue.all_status')}</option>{STATUSES.map((s) => <option key={s} value={s}>{t(`status.${s}`)}</option>)}</select>
        <select aria-label={t('report.category')} value={f.category} onChange={set('category')}><option value="">{t('queue.all_categories')}</option>{(cfg?.categories || []).map((c) => <option key={c.id} value={c.id}>{lbl(c)}</option>)}</select>
        <select aria-label={t('report.priority')} value={f.priority} onChange={set('priority')}><option value="">{t('queue.all_priorities')}</option>{['P1', 'P2', 'P3', 'P4'].map((p) => <option key={p}>{p}</option>)}</select>
        <select aria-label={t('report.zone')} value={f.zone} onChange={set('zone')}><option value="">{t('queue.all_zones')}</option>{zones.map((z) => <option key={z.id} value={z.id}>{name(z)}</option>)}</select>
        <select aria-label={t('queue.sort')} value={f.sort} onChange={set('sort')}><option value="priority">{t('queue.sort_priority')}</option><option value="received_desc">{t('queue.sort_recent')}</option><option value="received_asc">{t('queue.sort_oldest')}</option></select>
      </form>
      <ErrorBox error={error} />
      {data.items.length === 0 ? <Empty>{t('queue.empty')}</Empty> : (
        <div className="tablewrap">
          <table>
            <caption className="sr-only">{t('queue.title')}</caption>
            <thead><tr><th>{t('report.reference')}</th><th>{t('report.category')}</th><th>{t('report.priority')}</th><th>{t('report.status')}</th><th>{t('report.received')}</th><th>{t('report.zone')}</th></tr></thead>
            <tbody>
              {data.items.map((r) => (
                <tr key={r.id}>
                  <td><Link to={`/reports/${r.id}`} className="mono">{r.reference}</Link>{r.vulnerable && <span className="badge vuln" title={t('report.vulnerable')}>⚠ {t('report.vulnerable_short')}</span>}</td>
                  <td>{lbl(r.category)}</td><td><PriorityBadge report={r} /></td><td><StatusBadge status={r.status} /></td>
                  <td>{fmt(r.received_at)}</td><td>{r.zone ? name(r.zone) : t('common.none')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pagination page={page} pageSize={20} total={data.total} onChange={setPage} />
    </div>
  )
}
