import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { api } from '../api.js'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, Field } from '../components/ui.jsx'

export default function Track() {
  const { t, fmt, lbl } = useI18n()
  const { state } = useLocation()
  const [ref, setRef] = useState(state?.reference || '')
  const [code, setCode] = useState(state?.code || '')
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [msg, setMsg] = useState('')
  const [sent, setSent] = useState(false)

  const load = async (e) => {
    e?.preventDefault(); setError(null)
    try { setData(await api('/public/track', { method: 'POST', body: { reference: ref, code } })) } catch (x) { setData(null); setError(x) }
  }
  useEffect(() => { if (state?.reference && state?.code) load() }, []) // eslint-disable-line react-hooks/exhaustive-deps
  const reply = async (e) => {
    e.preventDefault(); setError(null)
    try { setData(await api('/public/track/message', { method: 'POST', body: { reference: ref, code, body: msg } })); setMsg(''); setSent(true) } catch (x) { setError(x) }
  }
  return (
    <div className="page narrow">
      <h1>{t('track.title')}</h1>
      <p>{t('track.intro')}</p>
      <form onSubmit={load}>
        <Field id="ref" label={t('track.reference')}><input id="ref" value={ref} onChange={(e) => setRef(e.target.value)} className="mono" required /></Field>
        <Field id="code" label={t('track.code')}><input id="code" value={code} onChange={(e) => setCode(e.target.value)} className="mono" required autoComplete="off" /></Field>
        <button className="btn btn-primary">{t('track.submit')}</button>
      </form>
      <ErrorBox error={error} />
      {data && (
        <section className="card" aria-live="polite">
          <h2>{data.reference}</h2>
          <p>{lbl(data.category)}</p>
          <p><span className={`badge pub-${data.status}`}>{t(`pub.${data.status}`)}</span></p>
          <p className="hint">{t('track.received')} {fmt(data.received_at)} · {t('track.updated')} {fmt(data.updated_at)}</p>
          <p className="alert alert-warn">{t('track.disclaimer')}</p>
          <h3>{t('track.messages')}</h3>
          {data.messages.length === 0 ? <p className="empty">{t('track.no_messages')}</p> : (
            <ul className="thread">{data.messages.map((m, i) => (
              <li key={i} className={m.author_type}><small>{t(`track.from_${m.author_type}`)} · {fmt(m.created_at)}</small><p>{m.body}</p></li>
            ))}</ul>
          )}
          {!['closed', 'not_confirmed'].includes(data.status) && (
            <form onSubmit={reply}>
              <Field id="reply" label={t('track.reply')} hint={t('track.reply_hint')}>
                <textarea id="reply" rows={3} maxLength={1000} value={msg} onChange={(e) => setMsg(e.target.value)} required />
              </Field>
              <button className="btn" disabled={!msg.trim()}>{t('track.send')}</button>
              {sent && <span role="status" className="ok-inline"> {t('track.sent')}</span>}
            </form>
          )}
        </section>
      )}
    </div>
  )
}
