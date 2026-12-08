import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useI18n } from '../i18n/index.jsx'

export function Status() {
  const { t } = useI18n()
  const [s, setS] = useState(null)
  useEffect(() => { fetch('/health').then((r) => r.json()).then(setS).catch(() => setS({ status: 'down' })) }, [])
  return (
    <div className="page narrow"><h1>{t('status.page_title')}</h1>
      <p className={`alert ${s?.status === 'ok' ? 'alert-ok' : 'alert-error'}`} role="status">{s ? t(`status.page.${s.status}`) : t('common.loading')}</p>
      <p>{t('status.page_fallback')}</p></div>
  )
}

export function Privacy() {
  const { t } = useI18n()
  return (
    <div className="page narrow"><h1>{t('privacy.title')}</h1>
      <p className="alert alert-warn">{t('privacy.draft')}</p>
      {[1, 2, 3, 4, 5].map((i) => <p key={i}>{t(`privacy.p${i}`)}</p>)}</div>
  )
}

export function NotFound() {
  const { t } = useI18n()
  return <div className="page narrow"><h1>404</h1><p>{t('err.not_found')}</p><Link to="/">{t('common.home')}</Link></div>
}
