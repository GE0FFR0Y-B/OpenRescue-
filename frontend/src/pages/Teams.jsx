import { useState } from 'react'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, Field, useFieldErrors } from '../components/ui.jsx'
import { usePoll } from '../components/shared.js'

const empty = { name: '', organisation: '', zone_id: '', skills: '', contact: '', availability: 'available', active: true }

export default function Teams() {
  const { t, name } = useI18n()
  const { can } = useAuth()
  const [teams, setTeams] = useState([])
  const [zones, setZones] = useState([])
  const [form, setForm] = useState(null)
  const [error, setError] = useState(null)
  const fe = useFieldErrors(error)
  const load = () => { api('/teams').then(setTeams).catch(setError); api('/admin/zones').then(setZones).catch(() => {}) }
  usePoll(load, [], 30000)
  const save = async (e) => {
    e.preventDefault(); setError(null)
    try {
      const body = { ...form, zone_id: form.zone_id || null }
      await api(form.id ? `/teams/${form.id}` : '/teams', { method: form.id ? 'PUT' : 'POST', body })
      setForm(null); load()
    } catch (x) { setError(x) }
  }
  const avail = async (id, a) => { try { await api(`/teams/${id}/availability`, { method: 'PATCH', body: { availability: a } }); load() } catch (x) { setError(x) } }
  const s = (k) => (e) => setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  return (
    <div className="page">
      <div className="titlebar"><h1>{t('teams.title')}</h1>{can('team.manage') && <button className="btn btn-primary" onClick={() => setForm(empty)}>{t('teams.new')}</button>}</div>
      <p className="hint">{t('teams.privacy')}</p>
      <ErrorBox error={error} />
      {form && (
        <form className="card" onSubmit={save}>
          <h2>{form.id ? t('teams.edit') : t('teams.new')}</h2>
          <Field id="tn" label={`${t('teams.name')} *`} error={fe.name}><input id="tn" value={form.name} onChange={s('name')} required /></Field>
          <Field id="to" label={`${t('teams.organisation')} *`} error={fe.organisation}><input id="to" value={form.organisation} onChange={s('organisation')} required /></Field>
          <Field id="tz" label={t('report.zone')}><select id="tz" value={form.zone_id || ''} onChange={s('zone_id')}><option value="">{t('common.none')}</option>{zones.map((z) => <option key={z.id} value={z.id}>{name(z)}</option>)}</select></Field>
          <Field id="tk" label={t('teams.skills')}><input id="tk" value={form.skills} onChange={s('skills')} /></Field>
          <Field id="tc" label={t('teams.contact')} hint={t('teams.contact_hint')}><input id="tc" value={form.contact} onChange={s('contact')} /></Field>
          <Field id="ta" label={t('teams.availability')}><select id="ta" value={form.availability} onChange={s('availability')}>{['available', 'busy', 'unavailable'].map((a) => <option key={a} value={a}>{t(`avail.${a}`)}</option>)}</select></Field>
          <label className="check"><input type="checkbox" checked={form.active} onChange={s('active')} /> {t('common.active')}</label>
          <div className="row"><button className="btn btn-primary">{t('common.save')}</button><button type="button" className="btn" onClick={() => setForm(null)}>{t('common.cancel')}</button></div>
        </form>
      )}
      <div className="tablewrap"><table>
        <caption className="sr-only">{t('teams.title')}</caption>
        <thead><tr><th>{t('teams.name')}</th><th>{t('teams.organisation')}</th><th>{t('report.zone')}</th><th>{t('teams.skills')}</th><th>{t('teams.availability')}</th><th>{t('teams.missions')}</th><th>{t('teams.contact')}</th>{can('team.manage') && <th><span className="sr-only">{t('common.actions')}</span></th>}</tr></thead>
        <tbody>{teams.map((x) => (
          <tr key={x.id} className={x.active ? '' : 'muted'}>
            <td>{x.name}{!x.active && ` (${t('common.inactive')})`}</td><td>{x.organisation}</td><td>{x.zone ? name(x.zone) : t('common.none')}</td><td>{x.skills}</td>
            <td>{can('team.manage') ? <select aria-label={t('teams.availability')} value={x.availability} onChange={(e) => avail(x.id, e.target.value)}>{['available', 'busy', 'unavailable'].map((a) => <option key={a} value={a}>{t(`avail.${a}`)}</option>)}</select> : t(`avail.${x.availability}`)}</td>
            <td>{x.active_missions}</td><td>{x.contact}</td>
            {can('team.manage') && <td><button className="btn" onClick={() => setForm({ ...x, zone_id: x.zone_id || '' })}>{t('common.edit')}</button></td>}
          </tr>))}</tbody>
      </table></div>
    </div>
  )
}
