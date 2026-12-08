import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, qs } from '../api.js'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, PriorityBadge, StatusBadge } from '../components/ui.jsx'
import { MapView, MapLegend } from '../components/MapView.jsx'
import { usePublicConfigShared, usePoll } from '../components/shared.js'

export default function MapPage() {
  const { t, lbl, fmt } = useI18n()
  const cfg = usePublicConfigShared()
  const [f, setF] = useState({ status: '', category: '' })
  const [items, setItems] = useState([])
  const [sel, setSel] = useState(null)
  const [down, setDown] = useState(false)
  const [view, setView] = useState('map')
  const [error, setError] = useState(null)
  usePoll(() => api(`/map/reports${qs(f)}`).then((d) => { setItems(d.items); setError(null) }).catch(setError), [f], 30000)
  const showList = view === 'list' || down

  return (
    <div className="page wide">
      <div className="titlebar"><h1>{t('map.title')}</h1>
        <div className="row" role="group" aria-label={t('map.view')}>
          <button className={`btn ${!showList ? 'on' : ''}`} aria-pressed={!showList} onClick={() => setView('map')} disabled={down}>{t('map.view_map')}</button>
          <button className={`btn ${showList ? 'on' : ''}`} aria-pressed={showList} onClick={() => setView('list')}>{t('map.view_list')}</button>
        </div>
      </div>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <select aria-label={t('report.status')} value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })}>
          <option value="">{t('queue.all_status')}</option>
          {['new', 'verifying', 'qualified', 'assigned', 'in_progress', 'awaiting_info', 'resolved', 'closed'].map((s) => <option key={s} value={s}>{t(`status.${s}`)}</option>)}
        </select>
        <select aria-label={t('report.category')} value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}>
          <option value="">{t('queue.all_categories')}</option>{(cfg?.categories || []).map((c) => <option key={c.id} value={c.id}>{lbl(c)}</option>)}
        </select>
      </form>
      <ErrorBox error={error} />
      {down && <p className="alert alert-warn" role="status">{t('map.unavailable')}</p>}
      <div className="mapgrid">
        {!showList ? <MapView items={items} center={cfg?.map_center} onSelect={setSel} onUnavailable={() => setDown(true)} /> : (
          <ul className="cards" aria-label={t('map.view_list')}>
            {items.length === 0 && <li className="empty">{t('queue.empty')}</li>}
            {items.map((r) => <li key={r.id} className="card"><Link className="mono" to={`/reports/${r.id}`}>{r.reference}</Link> <StatusBadge status={r.status} /> <PriorityBadge report={r} /><br />{lbl(r.category)} · {r.address || `${r.latitude?.toFixed(4)}, ${r.longitude?.toFixed(4)}`}</li>)}
          </ul>
        )}
        <aside className="card" aria-live="polite">
          <h2>{t('map.details')}</h2>
          {sel ? (<>
            <p><Link to={`/reports/${sel.id}`} className="mono">{sel.reference}</Link></p>
            <p>{lbl(sel.category)}</p><p><StatusBadge status={sel.status} /> <PriorityBadge report={sel} /></p>
            <p className="hint">{fmt(sel.received_at)} · {t(`precision.${sel.precision}`)}</p>
            {sel.coords_masked && <p className="hint">{t('report.masked_note')}</p>}
            <Link className="btn btn-primary" to={`/reports/${sel.id}`}>{t('report.open')}</Link>
          </>) : <p className="empty">{t('map.select')}</p>}
          <MapLegend />
          <p className="hint">{t('map.count', { n: items.length })}</p>
        </aside>
      </div>
    </div>
  )
}
