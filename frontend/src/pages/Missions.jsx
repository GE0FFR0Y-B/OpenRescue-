import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { Empty, ErrorBox, PriorityBadge } from '../components/ui.jsx'
import { usePoll } from '../components/shared.js'

export default function Missions() {
  const { t, lbl, fmt } = useI18n()
  const { can } = useAuth()
  const [items, setItems] = useState([])
  const [team, setTeam] = useState(null)
  const [error, setError] = useState(null)
  const load = () => { api('/missions').then(setItems).catch(setError); api('/teams').then((l) => setTeam(l[0] || null)).catch(() => {}) }
  const setAvail = async (a) => { try { await api(`/teams/${team.id}/availability`, { method: 'PATCH', body: { availability: a } }); load() } catch (x) { setError(x) } }
  usePoll(load, [], 15000)
  const post = async (aid, path, body) => { try { await api(`/assignments/${aid}/${path}`, { method: 'POST', body }); load() } catch (x) { setError(x) } }
  return (
    <div className="page">
      <h1>{t('missions.title')}</h1>
      <p className="hint">{t('missions.hint')}</p>
      <ErrorBox error={error} />
      {team && (
        <div className="card row wrap"><strong>{team.name}</strong>
          {can('mission.update') ? (<label>{t('teams.availability')} <select value={team.availability} onChange={(e) => setAvail(e.target.value)}>{['available', 'busy', 'unavailable'].map((a) => <option key={a} value={a}>{t(`avail.${a}`)}</option>)}</select></label>) : <span>{t(`avail.${team.availability}`)}</span>}
        </div>
      )}
      {items.length === 0 ? <Empty>{t('missions.empty')}</Empty> : (
        <ul className="cards">{items.map(({ assignment: a, report: r }) => (
          <li key={a.id} className="card">
            <h2><Link to={`/reports/${r.id}`} className="mono">{r.reference}</Link> <PriorityBadge report={r} /></h2>
            <p>{lbl(r.category)} — {r.address || t('common.none')}</p>
            <p className="pre">{r.description}</p>
            {a.instructions && <p><strong>{t('team.instructions')}:</strong> {a.instructions}</p>}
            <p className="hint">{t(`astate.${a.state}`)}{a.progress && ` · ${t(`progress.${a.progress}`)}`} · {fmt(a.sent_at)}</p>
            {can('mission.update') && (
              <div className="row wrap">
                {a.state === 'sent' && <>
                  <button className="btn btn-primary" onClick={() => post(a.id, 'respond', { action: 'accept' })}>{t('mission.accept')}</button>
                  <button className="btn" onClick={() => { const x = window.prompt(t('mission.refuse_reason')); if (x) post(a.id, 'respond', { action: 'refuse', reason: x }) }}>{t('mission.refuse')}</button>
                </>}
                {['received', 'en_route', 'on_site', 'done', 'unavailable'].map((p) => <button key={p} className={`btn ${a.progress === p ? 'on' : ''}`} aria-pressed={a.progress === p} onClick={() => post(a.id, 'progress', { progress: p })}>{t(`progress.${p}`)}</button>)}
              </div>
            )}
          </li>))}</ul>
      )}
    </div>
  )
}
