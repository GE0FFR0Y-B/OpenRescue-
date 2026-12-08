import { useState } from 'react'
import { api, download, qs } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox } from '../components/ui.jsx'
import { usePoll, usePublicConfigShared } from '../components/shared.js'

function Bars({ data, label }) {
  const max = Math.max(1, ...Object.values(data))
  return (
    <table className="bars"><caption className="sr-only">{label}</caption><tbody>
      {Object.entries(data).map(([k, v]) => (<tr key={k}><th scope="row">{k}</th><td><span className="bar" style={{ width: `${(v / max) * 100}%` }} /></td><td>{v}</td></tr>))}
    </tbody></table>
  )
}

export default function Dashboard() {
  const { t, lbl, lang } = useI18n()
  const { can } = useAuth()
  const cfg = usePublicConfigShared()
  const [f, setF] = useState({ date_from: '', date_to: '', category: '' })
  const [s, setS] = useState(null)
  const [error, setError] = useState(null)
  const params = () => qs({ ...f, date_from: f.date_from ? new Date(f.date_from).toISOString() : '', date_to: f.date_to ? new Date(f.date_to + 'T23:59:59').toISOString() : '' })
  usePoll(() => api(`/dashboard/summary${params()}`).then(setS).catch(setError), [f], 30000)
  const mins = (v) => (v == null ? '—' : v >= 120 ? `${(v / 60).toFixed(1)} h` : `${Math.round(v)} min`)
  const statusData = s ? Object.fromEntries(Object.entries(s.by_status).map(([k, v]) => [t(`status.${k}`), v])) : {}
  const catName = (code) => { const c = cfg?.categories.find((x) => x.code === code); return c ? lbl(c) : code }
  return (
    <div className="page">
      <div className="titlebar"><h1>{t('dash.title')}</h1>
        {can('export') && <div className="row">
          <button className="btn" onClick={() => download(`/dashboard/export.csv${params()}`, 'openrescue-export.csv').catch(setError)}>{t('dash.export_csv')}</button>
          <button className="btn" onClick={() => download(`/dashboard/export.pdf${params()}${params() ? '&' : '?'}lang=${lang}`, 'openrescue-report.pdf').catch(setError)}>{t('dash.export_pdf')}</button>
        </div>}
      </div>
      <p className="hint">{t('dash.aggregated')}</p>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <label>{t('dash.from')} <input type="date" value={f.date_from} onChange={(e) => setF({ ...f, date_from: e.target.value })} /></label>
        <label>{t('dash.to')} <input type="date" value={f.date_to} onChange={(e) => setF({ ...f, date_to: e.target.value })} /></label>
        <select aria-label={t('report.category')} value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}><option value="">{t('queue.all_categories')}</option>{(cfg?.categories || []).map((c) => <option key={c.id} value={c.id}>{lbl(c)}</option>)}</select>
      </form>
      <ErrorBox error={error} />
      {s && (<>
        <div className="kpis">
          <div className="kpi"><b>{s.total}</b><span>{t('dash.total')}</span></div>
          <div className="kpi"><b>{s.pending}</b><span>{t('dash.pending')}</span></div>
          <div className="kpi"><b>{mins(s.avg_first_handling_min)}</b><span>{t('dash.first_handling')}</span></div>
          <div className="kpi"><b>{mins(s.avg_resolution_min)}</b><span>{t('dash.resolution')}</span></div>
        </div>
        <p className="hint">{t('dash.definitions')}</p>
        <div className="grid2">
          <section className="card"><h2>{t('dash.by_status')}</h2><Bars data={statusData} label={t('dash.by_status')} /></section>
          <section className="card"><h2>{t('dash.by_category')}</h2><Bars data={Object.fromEntries(Object.entries(s.by_category).map(([k, v]) => [catName(k), v]))} label={t('dash.by_category')} /></section>
          <section className="card"><h2>{t('dash.by_zone')}</h2><Bars data={s.by_zone} label={t('dash.by_zone')} /></section>
          <section className="card"><h2>{t('dash.team_load')}</h2>{Object.keys(s.team_load).length ? <Bars data={s.team_load} label={t('dash.team_load')} /> : <p className="empty">{t('common.none')}</p>}</section>
          <section className="card"><h2>{t('dash.by_day')}</h2><Bars data={s.by_day} label={t('dash.by_day')} /></section>
        </div>
      </>)}
    </div>
  )
}
