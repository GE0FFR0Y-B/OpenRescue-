import { Link } from 'react-router-dom'
import { useI18n } from '../i18n/index.jsx'

export default function Home() {
  const { t } = useI18n()
  return (
    <div className="page narrow">
      <h1>{t('home.title')}</h1>
      <p className="lead">{t('home.lead')}</p>
      <div className="alert alert-warn"><strong>{t('home.warn_title')}</strong> {t('home.warn')}</div>
      <div className="cta-row">
        <Link to="/report" className="btn btn-primary btn-lg">{t('home.cta_report')}</Link>
        <Link to="/track" className="btn btn-lg">{t('home.cta_track')}</Link>
      </div>
      <h2>{t('home.how_title')}</h2>
      <ol className="steps">
        {[1, 2, 3, 4].map((i) => <li key={i}>{t(`home.step${i}`)}</li>)}
      </ol>
      <h2>{t('home.tips_title')}</h2>
      <ul>{[1, 2, 3].map((i) => <li key={i}>{t(`home.tip${i}`)}</li>)}</ul>
    </div>
  )
}
