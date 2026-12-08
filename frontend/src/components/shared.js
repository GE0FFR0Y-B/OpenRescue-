import { useEffect, useState } from 'react'
import { api } from '../api.js'

let cache = null
export function usePublicConfigShared() {
  const [cfg, setCfg] = useState(cache)
  useEffect(() => { if (!cache) api('/public/config').then((c) => { cache = c; setCfg(c) }).catch(() => {}) }, [])
  return cfg
}
export const invalidatePublicConfig = () => { cache = null }

/** Rafraîchissement périodique (repli du temps réel : SSE/WebSocket envisageables, cf. docs). */
export function usePoll(fn, deps, ms = 20000) {
  useEffect(() => {
    let stop = false
    const run = () => { if (!stop && !document.hidden) fn() }
    run()
    const id = setInterval(run, ms)
    return () => { stop = true; clearInterval(id) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
}
