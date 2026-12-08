import { useState } from 'react'
import { useLocation, useNavigate, useSearchParams, Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'
import { ErrorBox, Field } from '../components/ui.jsx'

export function Login() {
  const { t } = useI18n()
  const { login, notice } = useAuth()
  const nav = useNavigate()
  const { state } = useLocation()
  const [u, setU] = useState('')
  const [p, setP] = useState('')
  const [otp, setOtp] = useState('')
  const [mfa, setMfa] = useState(false)
  const [error, setError] = useState(null)
  const [forgot, setForgot] = useState(false)
  const [info, setInfo] = useState(null)

  const submit = async (e) => {
    e.preventDefault(); setError(null)
    try {
      const r = await login(u, p, otp)
      if (r.mfa) return setMfa(true)
      nav(state?.from || '/', { replace: true })
    } catch (x) { setError(x) }
  }
  const sendForgot = async (e) => {
    e.preventDefault(); setError(null)
    try { await api('/auth/forgot', { method: 'POST', body: { username: u } }); setInfo(t('login.forgot_sent')) } catch (x) { setError(x) }
  }
  return (
    <div className="page narrow">
      <h1>{forgot ? t('login.forgot_title') : t('login.title')}</h1>
      {notice === 'session_expired' && <p className="alert alert-warn" role="status">{t('err.session_expired')}</p>}
      <p className="hint">{t('login.security_info')}</p>
      <ErrorBox error={error} />
      {info && <p className="alert alert-ok" role="status">{info}</p>}
      {forgot ? (
        <form onSubmit={sendForgot}>
          <Field id="u" label={t('login.username')}><input id="u" value={u} onChange={(e) => setU(e.target.value)} required autoComplete="username" /></Field>
          <button className="btn btn-primary">{t('login.forgot_send')}</button>{' '}
          <button type="button" className="btn" onClick={() => setForgot(false)}>{t('common.back')}</button>
        </form>
      ) : (
        <form onSubmit={submit}>
          <Field id="u" label={t('login.username')}><input id="u" value={u} onChange={(e) => setU(e.target.value)} required autoComplete="username" disabled={mfa} /></Field>
          <Field id="p" label={t('login.password')}><input id="p" type="password" value={p} onChange={(e) => setP(e.target.value)} required autoComplete="current-password" disabled={mfa} /></Field>
          {mfa && <Field id="otp" label={t('login.otp')} hint={t('login.otp_hint')}><input id="otp" inputMode="numeric" autoFocus value={otp} onChange={(e) => setOtp(e.target.value)} autoComplete="one-time-code" /></Field>}
          <button className="btn btn-primary">{t('login.submit')}</button>{' '}
          <button type="button" className="linklike" onClick={() => setForgot(true)}>{t('login.forgot')}</button>
        </form>
      )}
    </div>
  )
}

export function Reset() {
  const { t } = useI18n()
  const [sp] = useSearchParams()
  const [pw, setPw] = useState('')
  const [ok, setOk] = useState(false)
  const [error, setError] = useState(null)
  const submit = async (e) => {
    e.preventDefault(); setError(null)
    try { await api('/auth/reset', { method: 'POST', body: { token: sp.get('token') || '', new_password: pw } }); setOk(true) } catch (x) { setError(x) }
  }
  return (
    <div className="page narrow">
      <h1>{t('reset.title')}</h1>
      <ErrorBox error={error} />
      {ok ? <p className="alert alert-ok" role="status">{t('reset.done')} <Link to="/login">{t('nav.login')}</Link></p> : (
        <form onSubmit={submit}>
          <Field id="np" label={t('profile.new_password')} hint={t('profile.password_policy')}><input id="np" type="password" value={pw} onChange={(e) => setPw(e.target.value)} required autoComplete="new-password" /></Field>
          <button className="btn btn-primary">{t('reset.submit')}</button>
        </form>
      )}
    </div>
  )
}
