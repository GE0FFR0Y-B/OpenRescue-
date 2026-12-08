import { createContext, useContext, useState, useCallback, useEffect, useMemo } from 'react'
import fr from './fr.js'
import en from './en.js'

const DICTS = { fr, en }
const Ctx = createContext(null)

function detect() {
  const saved = localStorage.getItem('or_lang')
  if (saved === 'fr' || saved === 'en') return saved
  return (navigator.language || 'fr').toLowerCase().startsWith('fr') ? 'fr' : 'en'
}

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(detect)
  const [tz, setTz] = useState('Europe/Paris')

  useEffect(() => { document.documentElement.lang = lang }, [lang])
  const setLang = useCallback((l) => { localStorage.setItem('or_lang', l); setLangState(l) }, [])

  const value = useMemo(() => {
    const dict = DICTS[lang]
    const t = (key, vars) => {
      let s = dict[key] ?? DICTS.fr[key] ?? key
      if (vars) Object.entries(vars).forEach(([k, v]) => { s = s.replaceAll(`{${k}}`, v) })
      return s
    }
    const locale = lang === 'fr' ? 'fr-FR' : 'en-GB'
    // Dates reçues en UTC (RG-02), affichées dans le fuseau configuré
    const fmt = (iso, opts = { dateStyle: 'short', timeStyle: 'short' }) =>
      iso ? new Intl.DateTimeFormat(locale, { ...opts, timeZone: tz }).format(new Date(iso)) : '—'
    const lbl = (o, base = 'label') => (o ? o[`${base}_${lang}`] ?? o[`${base}_fr`] : '')
    const name = (o) => (o ? o[`name_${lang}`] ?? o.name_fr : '')
    const err = (e) => {
      const key = `err.${e?.code || 'unknown'}`
      return dict[key] ? t(key, e.params) : t('err.unknown')
    }
    return { lang, setLang, t, fmt, lbl, name, err, setTz }
  }, [lang, tz])

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export const useI18n = () => useContext(Ctx)
