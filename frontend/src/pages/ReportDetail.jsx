import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, download } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, PriorityBadge, StatusBadge, Field } from '../components/ui.jsx'
import { usePublicConfigShared } from '../components/shared.js'

const NEEDS_REASON = ['cancelled', 'resolved', 'closed']

function eventText(e, t) {
  const v = (x) => (['new', 'verifying', 'qualified', 'assigned', 'in_progress', 'awaiting_info', 'resolved', 'closed', 'cancelled'].includes(x) ? t(`status.${x}`) : x)
  if (e.type === 'created') return ''
  if (e.type === 'assignment_progress') return `${e.old} → ${t(`progress.${e.new}`)}`
  if (e.type === 'status_changed') return `${v(e.old)} → ${v(e.new)}`
  return [e.old && e.new ? `${e.old} → ${e.new}` : e.new || e.old].filter(Boolean).join('')
}

export default function ReportDetail() {
  const { id } = useParams()
  const { t, fmt, lbl, name } = useI18n()
  const { can, user } = useAuth()
  const cfg = usePublicConfigShared()
  const [r, setR] = useState(null)
  const [dups, setDups] = useState([])
  const [teams, setTeams] = useState([])
  const [error, setError] = useState(null)
  const [reason, setReason] = useState('')
  const [target, setTarget] = useState('')
  const [msg, setMsg] = useState({ visibility: 'internal', body: '' })
  const [team, setTeam] = useState({ id: '', instructions: '' })
  const [mergeReason, setMergeReason] = useState({})
  const staff = can('report.read')

  const load = useCallback(async () => {
    try {
      const d = await api(`/reports/${id}`); setR(d)
      if (can('report.read')) api(`/reports/${id}/duplicates`).then(setDups).catch(() => {})
      if (can('assign.propose')) api('/teams').then(setTeams).catch(() => {})
    } catch (x) { setError(x) }
  }, [id, can])
  useEffect(() => { load() }, [load])

  const act = (fn) => async (e) => { e?.preventDefault?.(); setError(null); try { await fn(); await load() } catch (x) { setError(x) } }
  if (!r) return <div className="page"><ErrorBox error={error} /></div>

  const changeStatus = act(async () => { await api(`/reports/${id}/status`, { method: 'PATCH', body: { status: target, reason } }); setReason(''); setTarget('') })
  const setPriority = (p) => act(() => api(`/reports/${id}/priority`, { method: 'PATCH', body: { priority: p } }))()
  const toggle = (k) => act(() => api(`/reports/${id}`, { method: 'PATCH', body: { [k]: !r[k] } }))()
  const sendMsg = act(async () => { await api(`/reports/${id}/messages`, { method: 'POST', body: msg }); setMsg({ ...msg, body: '' }) })
  const propose = (confirm) => act(() => api(`/reports/${id}/assignments`, { method: 'POST', body: { team_id: team.id, instructions: team.instructions, confirm }, headers: { 'Idempotency-Key': crypto.randomUUID() } }))()
  const aAct = (aid, path, body) => act(() => api(`/assignments/${aid}/${path}`, { method: 'POST', body: body || {} }))()
  const link = (o, kind) => act(() => api(`/reports/${id}/links`, { method: 'POST', body: { linked_id: o.id, kind, reason: mergeReason[o.id] || '' } }))()
  const onFile = async (e) => { const form = new FormData(); form.append('file', e.target.files[0]); await act(() => api(`/reports/${id}/attachments`, { method: 'POST', form }))() }

  return (
    <div className="page">
      <p><Link to={staff || can('report.read_masked') ? '/queue' : '/missions'}>← {t('common.back')}</Link></p>
      <div className="titlebar">
        <h1><span className="mono">{r.reference}</span> <StatusBadge status={r.status} /> <PriorityBadge report={r} /></h1>
      </div>
      <ErrorBox error={error} />
      {r.uncertain && <p className="alert alert-warn">{t('report.uncertain_note')}</p>}
      {r.coords_masked && <p className="alert alert-warn">{t('report.masked_note')}</p>}
      <div className="grid2">
        <section className="card">
          <h2>{t('report.info')}</h2>
          <dl>
            <dt>{t('report.category')}</dt><dd>{lbl(r.category)}</dd>
            <dt>{t('report.description')}</dt><dd className="pre">{r.description}</dd>
            <dt>{t('report.received')}</dt><dd>{fmt(r.received_at)}</dd>
            <dt>{t('report.when')}</dt><dd>{fmt(r.occurred_at)}</dd>
            <dt>{t('report.location')}</dt><dd>{r.address || t('common.none')}{r.latitude != null && <><br /><span className="mono">{r.latitude.toFixed(5)}, {r.longitude.toFixed(5)}</span></>}<br /><small>{t('loc.precision')}: {t(`precision.${r.precision}`)}</small></dd>
            <dt>{t('report.zone')}</dt><dd>{r.zone ? name(r.zone) : t('common.none')}</dd>
            {staff && <><dt>{t('report.contact_staff')}</dt><dd>{r.contact || t('common.none')}</dd><dt>{t('report.channel')}</dt><dd>{t(`channel.${r.channel}`)}</dd></>}
            {r.closed_reason && <><dt>{t('report.closed_reason')}</dt><dd>{r.closed_reason}</dd></>}
          </dl>
          {can('report.qualify') && (
            <div className="row wrap">
              <button className="btn" onClick={() => toggle('vulnerable')} aria-pressed={r.vulnerable}>{r.vulnerable ? '☑' : '☐'} {t('report.vulnerable')}</button>
              <button className="btn" onClick={() => toggle('uncertain')} aria-pressed={r.uncertain}>{r.uncertain ? '☑' : '☐'} {t('report.uncertain')}</button>
              <span>{t('report.validate_priority')}:</span>
              {['P1', 'P2', 'P3', 'P4'].map((p) => <button key={p} className={`btn pr-${p}`} onClick={() => setPriority(p)}>{p}</button>)}
            </div>
          )}
        </section>

        <section className="card">
          <h2>{t('report.attachments')}</h2>
          {r.attachments?.length ? (
            <ul>{r.attachments.map((a) => (
              <li key={a.id}><button className="linklike" onClick={() => download(`/attachments/${a.id}`, a.name).catch(setError)}>{a.name}</button> <small>({Math.round(a.size / 1024)} Ko · {t(`scan.${a.scan_status}`)})</small></li>
            ))}</ul>
          ) : <p className="empty">{t('report.no_attachments')}</p>}
          {can('report.message') && <Field id="up" label={t('report.add_attachment')} hint={t('report.attachment_hint', { mb: cfg?.max_upload_mb ?? 5 })}><input id="up" type="file" onChange={onFile} /></Field>}
        </section>
      </div>

      {r.allowed_transitions?.length > 0 && can('report.status') && (
        <section className="card">
          <h2>{t('report.change_status')}</h2>
          <form className="row wrap" onSubmit={changeStatus}>
            <select aria-label={t('report.status')} value={target} onChange={(e) => setTarget(e.target.value)} required>
              <option value="">{t('common.choose')}</option>
              {r.allowed_transitions.map((s) => <option key={s} value={s}>{t(`status.${s}`)}</option>)}
            </select>
            <input aria-label={t('report.reason')} placeholder={NEEDS_REASON.includes(target) || ['resolved', 'closed', 'cancelled'].includes(r.status) ? `${t('report.reason')} *` : t('report.reason')} value={reason} onChange={(e) => setReason(e.target.value)} className="grow" />
            <button className="btn btn-primary" disabled={!target}>{t('common.confirm')}</button>
          </form>
        </section>
      )}

      {staff && dups.length > 0 && (
        <section className="card">
          <h2>{t('report.duplicates')}</h2>
          <p className="hint">{t('report.duplicates_hint')}</p>
          <ul>{dups.map((d) => (
            <li key={d.id} className="row wrap">
              <Link to={`/reports/${d.id}`} className="mono">{d.reference}</Link> <span>{d.distance_m} m · {t(`status.${d.status}`)}</span>
              {can('report.qualify') && <>
                <button className="btn" onClick={() => link(d, 'related')}>{t('report.link')}</button>
                <input aria-label={t('report.reason')} placeholder={t('report.merge_reason')} value={mergeReason[d.id] || ''} onChange={(e) => setMergeReason({ ...mergeReason, [d.id]: e.target.value })} />
                <button className="btn" disabled={!mergeReason[d.id]} onClick={() => link(d, 'merged')}>{t('report.merge')}</button>
              </>}
            </li>
          ))}</ul>
        </section>
      )}
      {r.links?.length > 0 && <section className="card"><h2>{t('report.links')}</h2><ul>{r.links.map((l) => <li key={l.id}><Link className="mono" to={`/reports/${l.other_id}`}>{l.other_reference}</Link> — {t(`link.${l.kind}.${l.direction}`)}</li>)}</ul></section>}

      <section className="card">
        <h2>{t('report.assignments')}</h2>
        {r.assignments?.length ? (
          <ul className="assigns">{r.assignments.map((a) => (
            <li key={a.id}>
              <strong>{a.team_name}</strong> — {t(`astate.${a.state}`)}{a.progress && ` · ${t(`progress.${a.progress}`)}`}
              {a.instructions && <p className="hint">{t('team.instructions')}: {a.instructions}</p>}
              {a.reason && <p className="hint">{t('report.reason')}: {a.reason}</p>}
              <div className="row wrap">
                {a.state === 'proposed' && can('assign.confirm') && <button className="btn btn-primary" onClick={() => aAct(a.id, 'confirm')}>{t('assign.confirm')}</button>}
                {['proposed', 'sent', 'accepted'].includes(a.state) && can('assign.confirm') && <button className="btn" onClick={() => aAct(a.id, 'cancel', { reason: '' })}>{t('assign.cancel')}</button>}
                {['sent', 'accepted'].includes(a.state) && can('assign.reassign') && teams.length > 1 && (
                  <ReassignForm teams={teams.filter((x) => x.id !== a.team_id)} onSubmit={(b) => aAct(a.id, 'reassign', b)} t={t} />
                )}
                {a.state === 'sent' && can('mission.update') && user.team_id === a.team_id && <>
                  <button className="btn btn-primary" onClick={() => aAct(a.id, 'respond', { action: 'accept' })}>{t('mission.accept')}</button>
                  <button className="btn" onClick={() => { const x = window.prompt(t('mission.refuse_reason')); if (x) aAct(a.id, 'respond', { action: 'refuse', reason: x }) }}>{t('mission.refuse')}</button>
                </>}
                {['sent', 'accepted'].includes(a.state) && can('mission.update') && user.team_id === a.team_id && ['received', 'en_route', 'on_site', 'done', 'unavailable'].map((p) => (
                  <button key={p} className={`btn ${a.progress === p ? 'on' : ''}`} onClick={() => aAct(a.id, 'progress', { progress: p })}>{t(`progress.${p}`)}</button>
                ))}
              </div>
            </li>
          ))}</ul>
        ) : <p className="empty">{t('report.no_assignments')}</p>}
        {can('assign.propose') && ['qualified', 'assigned', 'in_progress'].includes(r.status) && (
          <form className="row wrap" onSubmit={(e) => e.preventDefault()}>
            <select aria-label={t('assign.team')} value={team.id} onChange={(e) => setTeam({ ...team, id: e.target.value })}>
              <option value="">{t('assign.choose_team')}</option>
              {teams.filter((x) => x.active).map((x) => <option key={x.id} value={x.id}>{x.name} ({t(`avail.${x.availability}`)})</option>)}
            </select>
            <input className="grow" aria-label={t('team.instructions')} placeholder={t('team.instructions')} value={team.instructions} onChange={(e) => setTeam({ ...team, instructions: e.target.value })} />
            <button className="btn" disabled={!team.id} onClick={() => propose(false)}>{t('assign.propose')}</button>
            {can('assign.confirm') && <button className="btn btn-primary" disabled={!team.id} onClick={() => propose(true)}>{t('assign.propose_confirm')}</button>}
          </form>
        )}
        {can('assign.propose') && r.status === 'qualified' && <p className="hint">{t('assign.human_note')}</p>}
      </section>

      {staff && (
        <section className="card">
          <h2>{t('report.messages')}</h2>
          <ul className="thread">{r.messages.map((m) => (
            <li key={m.id} className={`${m.author_type} vis-${m.visibility}`}>
              <small>{m.visibility === 'internal' ? `🔒 ${t('msg.internal')}` : `✉ ${t('msg.declarant')}`} · {m.author} · {fmt(m.created_at)}</small><p>{m.body}</p>
            </li>
          ))}</ul>
          {can('report.message') && (
            <form onSubmit={sendMsg}>
              <div className="row wrap">
                <label className="check"><input type="radio" name="vis" checked={msg.visibility === 'internal'} onChange={() => setMsg({ ...msg, visibility: 'internal' })} /> {t('msg.internal')}</label>
                <label className="check"><input type="radio" name="vis" checked={msg.visibility === 'declarant'} onChange={() => setMsg({ ...msg, visibility: 'declarant' })} /> {t('msg.declarant')}</label>
              </div>
              {msg.visibility === 'declarant' && <p className="hint">{t('msg.declarant_hint')}</p>}
              <textarea aria-label={t('report.messages')} rows={3} maxLength={2000} value={msg.body} onChange={(e) => setMsg({ ...msg, body: e.target.value })} required />
              <button className="btn" disabled={!msg.body.trim()}>{t('track.send')}</button>
            </form>
          )}
        </section>
      )}

      {r.events && (
        <section className="card">
          <h2>{t('report.history')}</h2>
          <ol className="timeline">{[...r.events].reverse().map((e) => (
            <li key={e.id}><time>{fmt(e.created_at)}</time> <strong>{t(`event.${e.type}`)}</strong> {eventText(e, t)} {e.reason && <em>— {e.reason}</em>} <small>({e.author === 'declarant' ? t('event.declarant') : e.author})</small></li>
          ))}</ol>
        </section>
      )}
    </div>
  )
}

function ReassignForm({ teams, onSubmit, t }) {
  const [open, setOpen] = useState(false)
  const [b, setB] = useState({ team_id: '', reason: '' })
  if (!open) return <button className="btn" onClick={() => setOpen(true)}>{t('assign.reassign')}</button>
  return (
    <span className="row wrap">
      <select aria-label={t('assign.team')} value={b.team_id} onChange={(e) => setB({ ...b, team_id: e.target.value })}><option value="">{t('assign.choose_team')}</option>{teams.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select>
      <input aria-label={t('report.reason')} placeholder={`${t('report.reason')} *`} value={b.reason} onChange={(e) => setB({ ...b, reason: e.target.value })} />
      <button className="btn btn-primary" disabled={!b.team_id || b.reason.trim().length < 3} onClick={() => onSubmit(b)}>{t('common.confirm')}</button>
    </span>
  )
}
