import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useI18n } from '../i18n/index.jsx'

export function usePublicConfig() {
  const [cfg, setCfg] = useState(null)
  const { setTz } = useI18n()
  useEffect(() => { api('/public/config').then((c) => { setCfg(c); setTz(c.timezone) }).catch(() => setCfg(false)) }, [setTz])
  return cfg
}

function LangSwitch() {
  const { lang, setLang, t } = useI18n()
  const { user } = useAuth()
  const pick = (l) => { setLang(l); if (user) api('/auth/me', { method: 'PATCH', body: { lang: l } }).catch(() => {}) }
  return (
    <div className="lang" role="group" aria-label={t('lang.label')}>
      {['fr', 'en'].map((l) => (
        <button key={l} className={lang === l ? 'on' : ''} aria-pressed={lang === l} lang={l} onClick={() => pick(l)} title={t(`lang.${l}`)}>{l.toUpperCase()}</button>
      ))}
    </div>
  )
}

function Bell() {
  const { t } = useI18n()
  const [n, setN] = useState(0)
  useEffect(() => {
    const load = () => api('/notifications?unread=true&limit=1').then((r) => setN(r.unread)).catch(() => {})
    load(); const id = setInterval(load, 30000); return () => clearInterval(id)
  }, [])
  return (
    <NavLink to="/notifications" className="bell" aria-label={t('nav.notifications') + (n ? ` (${t('notif.unread', { n })})` : '')}>
      <span aria-hidden="true">🔔</span>{n > 0 && <span className="count">{n}</span>}
    </NavLink>
  )
}

export default function Layout() {
  const { t } = useI18n()
  const { user, logout, can } = useAuth()
  const nav = useNavigate()
  const cfg = usePublicConfig()
  const staffLinks = []
  if (can('report.read') || can('report.read_masked')) staffLinks.push(['/queue', 'nav.queue'])
  if (can('mission.read')) staffLinks.push(['/missions', 'nav.missions'])
  if (can('map.read')) staffLinks.push(['/map', 'nav.map'])
  if (can('team.read')) staffLinks.push(['/teams', 'nav.teams'])
  if (can('dashboard.read')) staffLinks.push(['/dashboard', 'nav.dashboard'])
  if (user?.role === 'admin' || user?.role === 'auditor') staffLinks.push(['/admin', 'nav.admin'])

  return (
    <>
      <a className="skip" href="#main">{t('a11y.skip')}</a>
      <div className="emergency" role="region" aria-label={t('emergency.label')}>
        <strong>{t('emergency.title')}</strong>{' '}
        {(cfg?.emergency_numbers || []).map((n) => (
          <a key={n.number} href={`tel:${n.number}`} className="num">{n.number}<span className="sr-only"> – {n[`label_${t('lang.code')}`]}</span></a>
        ))}
        <span className="disc">{t('emergency.disclaimer')}</span>
      </div>
      <header className="top">
        <Link to="/" className="brand"><svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="11" fill="none" stroke="#5FD0D8" strokeWidth="6" /><path d="M16 5v6M16 21v6M5 16h6M21 16h6" stroke="#10242B" strokeWidth="6" /></svg> OpenRescue</Link>
        <nav className="main-nav" aria-label={t('nav.main')}>
          {!user && <><NavLink to="/report">{t('nav.report')}</NavLink><NavLink to="/track">{t('nav.track')}</NavLink></>}
          {staffLinks.map(([to, k]) => <NavLink key={to} to={to}>{t(k)}</NavLink>)}
        </nav>
        <div className="tools">
          <LangSwitch />
          {user ? (
            <>
              <Bell />
              <NavLink to="/profile" className="who">{user.display_name} <small>({t(`role.${user.role}`)})</small></NavLink>
              <button className="btn btn-ghost" onClick={async () => { await logout(); nav('/') }}>{t('nav.logout')}</button>
            </>
          ) : <NavLink to="/login" className="btn btn-ghost">{t('nav.login')}</NavLink>}
        </div>
      </header>
      <main id="main" tabIndex="-1"><Outlet /></main>
      <footer className="foot">
        <span>{t('footer.text')}</span> · <Link to="/status">{t('nav.status')}</Link> · <Link to="/privacy">{t('nav.privacy')}</Link>
      </footer>
    </>
  )
}
