import { useEffect, useState } from 'react'
import { api, qs } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, Field, useFieldErrors } from '../components/ui.jsx'
import { invalidatePublicConfig } from '../components/shared.js'

const ROLES = ['operator', 'supervisor', 'team_leader', 'team_member', 'admin', 'auditor']

function Users() {
  const { t } = useI18n()
  const [users, setUsers] = useState([])
  const [teams, setTeams] = useState([])
  const [form, setForm] = useState(null)
  const [pw, setPw] = useState('')
  const [error, setError] = useState(null)
  const fe = useFieldErrors(error)
  const load = () => { api('/admin/users').then(setUsers).catch(setError); api('/teams').then(setTeams).catch(() => {}) }
  useEffect(load, [])
  const ask = () => window.prompt(t('admin.confirm_pw')) // re-confirmation de mot de passe (US-09)
  const patch = async (u, body) => { const c = ask(); if (!c) return; try { await api(`/admin/users/${u.id}`, { method: 'PATCH', body: { ...body, confirm_password: c } }); load() } catch (x) { setError(x) } }
  const post = async (u, path) => { const c = ask(); if (!c) return; try { await api(`/admin/users/${u.id}/${path}`, { method: 'POST', body: { confirm_password: c } }); load() } catch (x) { setError(x) } }
  const create = async (e) => {
    e.preventDefault(); setError(null)
    try { await api('/admin/users', { method: 'POST', body: { ...form, team_id: form.team_id || null, confirm_password: pw } }); setForm(null); setPw(''); load() } catch (x) { setError(x) }
  }
  const s = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  return (
    <>
      <div className="titlebar"><h2>{t('admin.users')}</h2><button className="btn btn-primary" onClick={() => setForm({ username: '', display_name: '', role: 'operator', team_id: '', password: '', lang: 'fr' })}>{t('admin.new_user')}</button></div>
      <ErrorBox error={error} />
      {form && (
        <form className="card" onSubmit={create}>
          <Field id="nu" label={t('login.username')} error={fe.username}><input id="nu" value={form.username} onChange={s('username')} required /></Field>
          <Field id="nd" label={t('admin.display_name')}><input id="nd" value={form.display_name} onChange={s('display_name')} required /></Field>
          <Field id="nr" label={t('admin.role')}><select id="nr" value={form.role} onChange={s('role')}>{ROLES.map((r) => <option key={r} value={r}>{t(`role.${r}`)}</option>)}</select></Field>
          {['team_leader', 'team_member'].includes(form.role) && <Field id="nt" label={t('teams.name')}><select id="nt" value={form.team_id} onChange={s('team_id')} required><option value="">{t('common.choose')}</option>{teams.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></Field>}
          <Field id="np" label={t('admin.temp_password')} hint={`${t('profile.password_policy')} ${t('admin.must_change')}`}><input id="np" type="password" value={form.password} onChange={s('password')} required autoComplete="new-password" /></Field>
          <Field id="nl" label={t('profile.language')}><select id="nl" value={form.lang} onChange={s('lang')}><option value="fr">Français</option><option value="en">English</option></select></Field>
          <Field id="nc" label={t('admin.your_password')}><input id="nc" type="password" value={pw} onChange={(e) => setPw(e.target.value)} required autoComplete="current-password" /></Field>
          <div className="row"><button className="btn btn-primary">{t('common.save')}</button><button type="button" className="btn" onClick={() => setForm(null)}>{t('common.cancel')}</button></div>
        </form>
      )}
      <div className="tablewrap"><table>
        <thead><tr><th>{t('login.username')}</th><th>{t('admin.role')}</th><th>{t('teams.name')}</th><th>MFA</th><th>{t('common.status')}</th><th><span className="sr-only">{t('common.actions')}</span></th></tr></thead>
        <tbody>{users.map((u) => (
          <tr key={u.id} className={u.active ? '' : 'muted'}>
            <td>{u.username}<br /><small>{u.display_name}</small></td>
            <td><select aria-label={t('admin.role')} value={u.role} onChange={(e) => patch(u, { role: e.target.value })}>{ROLES.map((r) => <option key={r} value={r}>{t(`role.${r}`)}</option>)}</select></td>
            <td>{u.team_name || t('common.none')}</td><td>{u.mfa_enabled ? '✔' : '✕'}</td>
            <td>{u.locked ? `🔒 ${t('admin.locked')}` : u.active ? t('common.active') : t('common.inactive')}</td>
            <td className="row wrap">
              <button className="btn" onClick={() => patch(u, { active: !u.active })}>{u.active ? t('admin.deactivate') : t('admin.activate')}</button>
              {u.locked && <button className="btn" onClick={() => post(u, 'unlock')}>{t('admin.unlock')}</button>}
              <button className="btn" onClick={() => post(u, 'revoke-sessions')}>{t('admin.revoke')}</button>
              {u.mfa_enabled && <button className="btn" onClick={() => post(u, 'reset-mfa')}>{t('admin.reset_mfa')}</button>}
            </td>
          </tr>))}</tbody>
      </table></div>
    </>
  )
}

function Categories() {
  const { t, lbl } = useI18n()
  const [rows, setRows] = useState([])
  const [form, setForm] = useState(null)
  const [error, setError] = useState(null)
  const load = () => api('/admin/categories').then(setRows).catch(setError)
  useEffect(() => { load() }, [])
  const save = async (e) => {
    e.preventDefault(); setError(null)
    try { await api(form.id ? `/admin/categories/${form.id}` : '/admin/categories', { method: form.id ? 'PUT' : 'POST', body: form }); invalidatePublicConfig(); setForm(null); load() } catch (x) { setError(x) }
  }
  const s = (k) => (e) => setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  return (
    <>
      <div className="titlebar"><h2>{t('admin.categories')}</h2><button className="btn btn-primary" onClick={() => setForm({ code: '', label_fr: '', label_en: '', default_priority: 'P3', active: true })}>{t('common.new')}</button></div>
      <p className="hint">{t('admin.priority_note')}</p>
      <ErrorBox error={error} />
      {form && (
        <form className="card" onSubmit={save}>
          <Field id="cc" label="Code"><input id="cc" value={form.code} onChange={s('code')} pattern="[a-z0-9_]{2,40}" required disabled={!!form.id} /></Field>
          <Field id="cf" label="Libellé FR"><input id="cf" value={form.label_fr} onChange={s('label_fr')} required /></Field>
          <Field id="ce" label="Label EN"><input id="ce" value={form.label_en} onChange={s('label_en')} required /></Field>
          <Field id="cp" label={t('admin.default_priority')}><select id="cp" value={form.default_priority} onChange={s('default_priority')}>{['P1', 'P2', 'P3', 'P4'].map((p) => <option key={p}>{p}</option>)}</select></Field>
          <label className="check"><input type="checkbox" checked={form.active} onChange={s('active')} /> {t('common.active')}</label>
          <div className="row"><button className="btn btn-primary">{t('common.save')}</button><button type="button" className="btn" onClick={() => setForm(null)}>{t('common.cancel')}</button></div>
        </form>
      )}
      <ul className="cards">{rows.map((c) => <li key={c.id} className={`card ${c.active ? '' : 'muted'}`}><strong>{lbl(c)}</strong> <span className="mono">{c.code}</span> · {c.default_priority} <button className="btn" onClick={() => setForm(c)}>{t('common.edit')}</button></li>)}</ul>
    </>
  )
}

function Zones() {
  const { t, name } = useI18n()
  const [rows, setRows] = useState([])
  const [form, setForm] = useState(null)
  const [error, setError] = useState(null)
  const load = () => api('/admin/zones').then(setRows).catch(setError)
  useEffect(() => { load() }, [])
  const save = async (e) => {
    e.preventDefault(); setError(null)
    try {
      const body = { ...form }; ['min_lat', 'max_lat', 'min_lon', 'max_lon'].forEach((k) => { body[k] = parseFloat(body[k]) })
      await api(form.id ? `/admin/zones/${form.id}` : '/admin/zones', { method: form.id ? 'PUT' : 'POST', body }); setForm(null); load()
    } catch (x) { setError(x) }
  }
  const s = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  return (
    <>
      <div className="titlebar"><h2>{t('admin.zones')}</h2><button className="btn btn-primary" onClick={() => setForm({ code: '', name_fr: '', name_en: '', min_lat: '', max_lat: '', min_lon: '', max_lon: '', active: true })}>{t('common.new')}</button></div>
      <p className="hint">{t('admin.zone_note')}</p>
      <ErrorBox error={error} />
      {form && (
        <form className="card" onSubmit={save}>
          <Field id="zc" label="Code"><input id="zc" value={form.code} onChange={s('code')} pattern="[a-z0-9_]{2,40}" required disabled={!!form.id} /></Field>
          <Field id="zf" label="Nom FR"><input id="zf" value={form.name_fr} onChange={s('name_fr')} required /></Field>
          <Field id="ze" label="Name EN"><input id="ze" value={form.name_en} onChange={s('name_en')} required /></Field>
          <div className="row wrap">{['min_lat', 'max_lat', 'min_lon', 'max_lon'].map((k) => <Field key={k} id={`z-${k}`} label={k}><input id={`z-${k}`} type="number" step="any" value={form[k]} onChange={s(k)} required /></Field>)}</div>
          <div className="row"><button className="btn btn-primary">{t('common.save')}</button><button type="button" className="btn" onClick={() => setForm(null)}>{t('common.cancel')}</button></div>
        </form>
      )}
      <ul className="cards">{rows.map((z) => <li key={z.id} className="card"><strong>{name(z)}</strong> <span className="mono">{z.code}</span> <small>[{z.min_lat}, {z.min_lon}] → [{z.max_lat}, {z.max_lon}]</small> <button className="btn" onClick={() => setForm(z)}>{t('common.edit')}</button></li>)}</ul>
    </>
  )
}

const TYPES = ['image/jpeg', 'image/png', 'image/webp', 'application/pdf']
function SettingsTab() {
  const { t } = useI18n()
  const [s, setS] = useState(null)
  const [error, setError] = useState(null)
  const [saved, setSaved] = useState(false)
  const [numbers, setNumbers] = useState('')
  const { user } = useAuth()
  useEffect(() => { api('/admin/settings').then((d) => { setS(d); setNumbers(JSON.stringify(d.emergency_numbers, null, 2)) }).catch(setError) }, [])
  if (!s) return <ErrorBox error={error} />
  const save = async (e) => {
    e.preventDefault(); setError(null); setSaved(false)
    try {
      const body = { max_upload_mb: Number(s.max_upload_mb), allowed_types: s.allowed_types, retention_days: Number(s.retention_days), timezone: s.timezone,
        notify_email_enabled: s.notify_email_enabled, duplicate_radius_m: Number(s.duplicate_radius_m), duplicate_window_h: Number(s.duplicate_window_h), emergency_numbers: JSON.parse(numbers) }
      setS(await api('/admin/settings', { method: 'PUT', body })); invalidatePublicConfig(); setSaved(true)
    } catch (x) { setError(x.code ? x : { code: 'invalid_setting', params: { key: 'emergency_numbers' } }) }
  }
  const retention = async () => {
    const c = window.prompt(t('admin.confirm_pw')); if (!c) return
    try { const r = await api('/admin/retention/run', { method: 'POST', body: { confirm_password: c } }); window.alert(t('admin.retention_done', { n: r.anonymized })) } catch (x) { setError(x) }
  }
  const ch = (k) => (e) => setS({ ...s, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  return (
    <form onSubmit={save}>
      <h2>{t('admin.settings')}</h2><ErrorBox error={error} />
      <Field id="s1" label={t('admin.max_upload')}><input id="s1" type="number" min="1" max="25" value={s.max_upload_mb} onChange={ch('max_upload_mb')} /></Field>
      <fieldset><legend>{t('admin.allowed_types')}</legend>{TYPES.map((m) => <label key={m} className="check"><input type="checkbox" checked={s.allowed_types.includes(m)} onChange={(e) => setS({ ...s, allowed_types: e.target.checked ? [...s.allowed_types, m] : s.allowed_types.filter((x) => x !== m) })} /> {m}</label>)}</fieldset>
      <Field id="s2" label={t('admin.retention')} hint={t('admin.retention_hint')}><input id="s2" type="number" min="30" value={s.retention_days} onChange={ch('retention_days')} /></Field>
      <Field id="s3" label={t('admin.timezone')}><input id="s3" value={s.timezone} onChange={ch('timezone')} /></Field>
      <div className="row wrap"><Field id="s4" label={t('admin.dup_radius')}><input id="s4" type="number" min="50" value={s.duplicate_radius_m} onChange={ch('duplicate_radius_m')} /></Field><Field id="s5" label={t('admin.dup_window')}><input id="s5" type="number" min="1" value={s.duplicate_window_h} onChange={ch('duplicate_window_h')} /></Field></div>
      <label className="check"><input type="checkbox" checked={s.notify_email_enabled} onChange={ch('notify_email_enabled')} /> {t('admin.email_enabled')}</label>
      <Field id="s6" label={t('admin.emergency_numbers')} hint={t('admin.emergency_hint')}><textarea id="s6" rows={8} className="mono" value={numbers} onChange={(e) => setNumbers(e.target.value)} /></Field>
      <div className="row"><button className="btn btn-primary">{t('common.save')}</button>{saved && <span role="status" className="ok-inline">{t('common.saved')}</span>}
        {user.role === 'admin' && <button type="button" className="btn" onClick={retention}>{t('admin.run_retention')}</button>}</div>
    </form>
  )
}

function Audit() {
  const { t, fmt } = useI18n()
  const [rows, setRows] = useState([])
  const [f, setF] = useState({ action: '', username: '' })
  const [chain, setChain] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => { api(`/admin/audit${qs(f)}`).then(setRows).catch(setError) }, [f])
  return (
    <>
      <div className="titlebar"><h2>{t('admin.audit')}</h2><button className="btn" onClick={() => api('/admin/audit/verify').then(setChain).catch(setError)}>{t('admin.verify_chain')}</button></div>
      {chain && <p className={`alert ${chain.ok ? 'alert-ok' : 'alert-error'}`} role="status">{chain.ok ? t('admin.chain_ok', { n: chain.checked }) : t('admin.chain_broken', { id: chain.broken_at })}</p>}
      <ErrorBox error={error} />
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <input aria-label={t('admin.action')} placeholder={t('admin.action')} value={f.action} onChange={(e) => setF({ ...f, action: e.target.value })} />
        <input aria-label={t('login.username')} placeholder={t('login.username')} value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} />
      </form>
      <div className="tablewrap"><table>
        <thead><tr><th>{t('admin.when')}</th><th>{t('login.username')}</th><th>{t('admin.action')}</th><th>{t('admin.resource')}</th><th>{t('admin.result')}</th><th>IP</th></tr></thead>
        <tbody>{rows.map((e) => <tr key={e.id}><td>{fmt(e.created_at, { dateStyle: 'short', timeStyle: 'medium' })}</td><td>{e.username}</td><td className="mono">{e.action}</td><td className="mono">{e.resource}</td><td>{e.result}</td><td>{e.ip}</td></tr>)}</tbody>
      </table></div>
    </>
  )
}

export default function Admin() {
  const { t } = useI18n()
  const { can } = useAuth()
  const tabs = [...(can('admin.users') ? [['users', Users], ['categories', Categories], ['zones', Zones], ['settings', SettingsTab]] : []), ...(can('audit.read') ? [['audit', Audit]] : [])]
  const [tab, setTab] = useState(tabs[0][0])
  const Cur = tabs.find(([k]) => k === tab)[1]
  return (
    <div className="page wide">
      <h1>{t('admin.title')}</h1>
      <div role="tablist" className="tabs" aria-label={t('admin.title')}>
        {tabs.map(([k]) => <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? 'on' : ''} onClick={() => setTab(k)}>{t(`admin.tab.${k}`)}</button>)}
      </div>
      <div role="tabpanel"><Cur /></div>
    </div>
  )
}
