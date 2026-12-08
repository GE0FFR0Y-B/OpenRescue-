import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, setToken } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, Field } from '../components/ui.jsx'

export default function Profile() {
  const { t, fmt, lang, setLang } = useI18n()
  const { user, refresh, logout } = useAuth()
  const nav = useNavigate()
  const [pw, setPw] = useState({ current_password: '', new_password: '' })
  const [error, setError] = useState(null)
  const [msg, setMsg] = useState(null)
  const [mfa, setMfa] = useState(null)
  const [otp, setOtp] = useState('')
  const [off, setOff] = useState({ password: '', otp: '' })
  const [sessions, setSessions] = useState([])
  const loadSessions = () => api('/auth/sessions').then(setSessions).catch(() => {})
  useEffect(() => { loadSessions() }, [])

  const changePw = async (e) => {
    e.preventDefault(); setError(null)
    try { await api('/auth/password', { method: 'POST', body: pw }); setToken(null); await logout(); nav('/login') } catch (x) { setError(x) }
  }
  const startMfa = async () => { setError(null); try { setMfa(await api('/auth/mfa/setup', { method: 'POST' })) } catch (x) { setError(x) } }
  const enableMfa = async (e) => { e.preventDefault(); setError(null); try { await api('/auth/mfa/enable', { method: 'POST', body: { otp } }); setMfa(null); setOtp(''); setMsg(t('profile.mfa_on')); refresh() } catch (x) { setError(x) } }
  const disableMfa = async (e) => { e.preventDefault(); setError(null); try { await api('/auth/mfa/disable', { method: 'POST', body: off }); setMsg(t('profile.mfa_off')); refresh() } catch (x) { setError(x) } }
  const setL = async (l) => { setLang(l); await api('/auth/me', { method: 'PATCH', body: { lang: l } }); refresh() }
  const revoke = async (id) => { await api(`/auth/sessions/${id}`, { method: 'DELETE' }); loadSessions() }

  return (
    <div className="page narrow">
      <h1>{t('profile.title')}</h1>
      <ErrorBox error={error} />
      {msg && <p className="alert alert-ok" role="status">{msg}</p>}
      {user.must_change_password && <p className="alert alert-warn" role="alert">{t('err.password_change_required')}</p>}
      {user.mfa_setup_required && <p className="alert alert-warn" role="alert">{t('profile.mfa_required')}</p>}
      <section className="card"><h2>{t('profile.language')}</h2>
        <div className="row"><button className={`btn ${lang === 'fr' ? 'on' : ''}`} aria-pressed={lang === 'fr'} onClick={() => setL('fr')}>Français</button><button className={`btn ${lang === 'en' ? 'on' : ''}`} aria-pressed={lang === 'en'} onClick={() => setL('en')}>English</button></div></section>
      <section className="card"><h2>{t('profile.password')}</h2>
        <form onSubmit={changePw}>
          <Field id="cp" label={t('profile.current_password')}><input id="cp" type="password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} required autoComplete="current-password" /></Field>
          <Field id="nw" label={t('profile.new_password')} hint={t('profile.password_policy')}><input id="nw" type="password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} required autoComplete="new-password" /></Field>
          <button className="btn btn-primary">{t('profile.change_password')}</button><p className="hint">{t('profile.relogin')}</p>
        </form></section>
      <section className="card"><h2>{t('profile.mfa')}</h2>
        {user.mfa_enabled ? (
          <form onSubmit={disableMfa}><p className="ok-inline">✔ {t('profile.mfa_enabled')}</p>
            <Field id="dp" label={t('login.password')}><input id="dp" type="password" value={off.password} onChange={(e) => setOff({ ...off, password: e.target.value })} required /></Field>
            <Field id="do" label={t('login.otp')}><input id="do" inputMode="numeric" value={off.otp} onChange={(e) => setOff({ ...off, otp: e.target.value })} required /></Field>
            <button className="btn">{t('profile.mfa_disable')}</button></form>
        ) : mfa ? (
          <form onSubmit={enableMfa}>
            <p>{t('profile.mfa_scan')}</p><p><strong className="mono big">{mfa.secret}</strong></p><p className="hint mono">{mfa.otpauth_uri}</p>
            <Field id="mo" label={t('login.otp')}><input id="mo" inputMode="numeric" value={otp} onChange={(e) => setOtp(e.target.value)} required autoComplete="one-time-code" /></Field>
            <button className="btn btn-primary">{t('profile.mfa_activate')}</button>
          </form>
        ) : <><p className="hint">{t('profile.mfa_hint')}</p><button className="btn btn-primary" onClick={startMfa}>{t('profile.mfa_enable')}</button></>}
      </section>
      <section className="card"><h2>{t('profile.sessions')}</h2>
        <ul>{sessions.map((s) => <li key={s.id}>{fmt(s.last_seen)} · {s.ip} {s.current ? <strong>({t('profile.current')})</strong> : <button className="linklike" onClick={() => revoke(s.id)}>{t('profile.revoke')}</button>}</li>)}</ul></section>
    </div>
  )
}
