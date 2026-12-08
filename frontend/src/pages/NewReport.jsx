import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, Field, useFieldErrors } from '../components/ui.jsx'
import { LocationPicker } from '../components/MapView.jsx'
import { usePublicConfigShared } from '../components/shared.js'

const nowLocal = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16) }

export default function NewReport({ staff = false }) {
  const { t, lang, lbl } = useI18n()
  const nav = useNavigate()
  const cfg = usePublicConfigShared()
  const [f, setF] = useState({ category_id: '', description: '', occurred_at: nowLocal(), contact: '', consent: false })
  const [loc, setLoc] = useState({ address: '', latitude: null, longitude: null, loc_source: 'address', accuracy_m: null })
  const [file, setFile] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)
  const [key] = useState(() => crypto.randomUUID())
  const fe = useFieldErrors(error)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  const submit = async (e) => {
    e.preventDefault(); setError(null); setBusy(true)
    try {
      const body = { ...f, ...loc, lang, occurred_at: f.occurred_at ? new Date(f.occurred_at).toISOString() : null }
      const r = await api(staff ? '/reports?channel=phone' : '/public/reports', { method: 'POST', body, headers: staff ? {} : { 'Idempotency-Key': key } })
      let fileError = null
      if (file) {
        try {
          const form = new FormData(); form.append('file', file)
          if (staff) await api(`/reports/${r.id}/attachments`, { method: 'POST', form })
          else { form.append('reference', r.reference); form.append('code', r.tracking_code); await api('/public/track/attachment', { method: 'POST', form }) }
        } catch (x) { fileError = x }
      }
      // Confirmation affichée seulement après enregistrement serveur (US-01)
      setDone({ ...r, fileError })
    } catch (x) { setError(x) } finally { setBusy(false) }
  }

  if (done) return (
    <div className="page narrow">
      <h1>{t('report.sent_title')}</h1>
      <div className="alert alert-ok" role="status">
        <p>{t('report.sent_ref')} <strong className="mono big">{done.reference}</strong></p>
        <p>{t('report.sent_code')} <strong className="mono big">{done.tracking_code}</strong></p>
        <p>{t('report.sent_keep')}</p>
      </div>
      {done.fileError && <ErrorBox error={done.fileError} />}
      <p className="alert alert-warn">{t('home.warn')}</p>
      {staff ? <Link className="btn btn-primary" to={`/reports/${done.id}`}>{t('report.open')}</Link>
        : <Link className="btn btn-primary" to="/track" state={{ reference: done.reference, code: done.tracking_code }}>{t('home.cta_track')}</Link>}
    </div>
  )

  return (
    <form className="page narrow" onSubmit={submit} noValidate>
      <h1>{staff ? t('report.staff_title') : t('report.title')}</h1>
      <div className="alert alert-warn"><strong>{t('home.warn_title')}</strong> {t('home.warn')}</div>
      <ErrorBox error={error} />
      <Field id="cat" label={`${t('report.category')} *`} error={fe.category_id}>
        <select id="cat" required value={f.category_id} onChange={set('category_id')}>
          <option value="">{t('common.choose')}</option>
          {(cfg?.categories || []).map((c) => <option key={c.id} value={c.id}>{lbl(c)}</option>)}
        </select>
      </Field>
      <Field id="desc" label={`${t('report.description')} *`} hint={t('report.description_hint')} error={fe.description}>
        <textarea id="desc" required rows={5} maxLength={2000} value={f.description} onChange={set('description')} aria-describedby="desc-hint" />
        <small>{f.description.length}/2000</small>
      </Field>
      <fieldset><legend>{t('report.location')} *</legend>
        <LocationPicker value={loc} onChange={setLoc} center={cfg?.map_center} geocoderEnabled={cfg?.geocoder_enabled} />
      </fieldset>
      <Field id="when" label={t('report.when')}><input id="when" type="datetime-local" value={f.occurred_at} onChange={set('occurred_at')} /></Field>
      <Field id="file" label={t('report.attachment')} hint={t('report.attachment_hint', { mb: cfg?.max_upload_mb ?? 5 })}>
        <input id="file" type="file" accept={(cfg?.allowed_types || []).join(',')} onChange={(e) => setFile(e.target.files[0] || null)} />
      </Field>
      <Field id="contact" label={t('report.contact')} hint={t('report.contact_hint')} error={fe.contact}>
        <input id="contact" value={f.contact} maxLength={160} onChange={set('contact')} autoComplete="email" />
      </Field>
      {f.contact && (
        <label className="check"><input type="checkbox" checked={f.consent} onChange={set('consent')} /> {t('report.consent')}</label>
      )}
      <p className="hint">{t('report.privacy_info')} <Link to="/privacy">{t('nav.privacy')}</Link></p>
      <button className="btn btn-primary btn-lg" disabled={busy || !f.category_id || f.description.trim().length < 10}>{busy ? t('common.sending') : t('report.submit')}</button>
    </form>
  )
}
