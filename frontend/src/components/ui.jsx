import { useI18n } from '../i18n/index.jsx'

const STATUS_ICON = { new: '●', verifying: '◔', qualified: '◑', assigned: '➤', in_progress: '▶', awaiting_info: '?', resolved: '✓', closed: '■', cancelled: '✕' }

// Les couleurs ne sont jamais seules : toujours une icône + un libellé (WCAG 1.4.1)
export function StatusBadge({ status }) {
  const { t } = useI18n()
  return <span className={`badge st-${status}`}><span aria-hidden="true">{STATUS_ICON[status]}</span> {t(`status.${status}`)}</span>
}

export function PriorityBadge({ report }) {
  const { t } = useI18n()
  const p = report.validated_priority || report.suggested_priority
  const validated = !!report.validated_priority
  return (
    <span className={`badge pr-${p}`} title={validated ? t('priority.validated') : t('priority.suggested')}>
      {p} {validated ? '✔' : '≈'}<span className="sr-only"> {validated ? t('priority.validated') : t('priority.suggested')}</span>
    </span>
  )
}

export function ErrorBox({ error }) {
  const { err } = useI18n()
  if (!error) return null
  return <div className="alert alert-error" role="alert">{err(error)}</div>
}

export function Field({ label, hint, error, children, id }) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {hint && <p className="hint" id={`${id}-hint`}>{hint}</p>}
      {children}
      {error && <p className="field-error" role="alert">{error}</p>}
    </div>
  )
}

export function Pagination({ page, pageSize, total, onChange }) {
  const { t } = useI18n()
  const pages = Math.max(1, Math.ceil(total / pageSize))
  return (
    <nav className="pager" aria-label={t('common.pagination')}>
      <button className="btn" disabled={page <= 1} onClick={() => onChange(page - 1)}>{t('common.prev')}</button>
      <span>{t('common.page_of', { page, pages })} · {t('common.total', { total })}</span>
      <button className="btn" disabled={page >= pages} onClick={() => onChange(page + 1)}>{t('common.next')}</button>
    </nav>
  )
}

export function Empty({ children }) { return <p className="empty">{children}</p> }

export function useFieldErrors(error) {
  const { t } = useI18n()
  const map = {}
  ;(error?.fields || []).forEach((f) => { map[f.field] = t(`val.${f.type}`) !== `val.${f.type}` ? t(`val.${f.type}`) : t('val.invalid') })
  return map
}
