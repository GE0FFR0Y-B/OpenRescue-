import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet.markercluster'
import { useI18n } from '../i18n/index.jsx'

const TILE_URL = import.meta.env.VITE_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
const ATTR = import.meta.env.VITE_TILE_ATTRIBUTION || '&copy; OpenStreetMap contributors'
const GROUP = { new: 'open', verifying: 'open', qualified: 'open', awaiting_info: 'wait', assigned: 'active', in_progress: 'active', resolved: 'done', closed: 'done', cancelled: 'done' }

function makeMap(el, center, zoom, onTileError) {
  const map = L.map(el, { center, zoom, worldCopyJump: true })
  const layer = L.tileLayer(TILE_URL, { attribution: ATTR, maxZoom: 19 }).addTo(map)
  let failed = 0
  layer.on('tileerror', () => { failed += 1; if (failed === 3) onTileError() })
  layer.on('tileload', () => { failed = 0 })
  return map
}

/** Carte opérationnelle avec regroupement de marqueurs ; pas de tuiles = repli sur la liste (RG-10, ENF-09). */
export function MapView({ items, center, onSelect, onUnavailable }) {
  const { t } = useI18n()
  const el = useRef(null)
  const state = useRef({})

  useEffect(() => {
    const map = makeMap(el.current, center || [48.8566, 2.3522], 12, () => onUnavailable?.())
    state.current = { map, cluster: L.markerClusterGroup({ maxClusterRadius: 50 }).addTo(map) }
    return () => map.remove()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    const { map, cluster } = state.current
    if (!map) return
    cluster.clearLayers()
    const pts = []
    items.forEach((r) => {
      if (r.latitude == null) return
      const p = r.validated_priority || r.suggested_priority
      const icon = L.divIcon({ className: '', iconSize: [34, 34], html: `<span class="pin pin-${GROUP[r.status]}"><b>${p}</b></span>` })
      const m = L.marker([r.latitude, r.longitude], { icon, title: r.reference, keyboard: true })
      m.on('click', () => onSelect?.(r))
      m.bindTooltip(`${r.reference} – ${t(`status.${r.status}`)}`)
      cluster.addLayer(m); pts.push([r.latitude, r.longitude])
    })
    if (pts.length) map.fitBounds(pts, { padding: [40, 40], maxZoom: 15 })
  }, [items, t, onSelect])

  return <div ref={el} className="map" role="application" aria-label={t('map.aria')} />
}

export function MapLegend() {
  const { t } = useI18n()
  return (
    <ul className="legend" aria-label={t('map.legend')}>
      {['open', 'wait', 'active', 'done'].map((g) => (
        <li key={g}><span className={`pin pin-${g} pin-sm`} aria-hidden="true"><b>P</b></span> {t(`map.group.${g}`)}</li>
      ))}
      <li>{t('map.legend_priority')}</li>
    </ul>
  )
}

/** Sélecteur de lieu : carte cliquable, géolocalisation sur demande explicite, recherche d'adresse, saisie libre. */
export function LocationPicker({ value, onChange, center, geocoderEnabled, onMapFail }) {
  const { t, lang, err } = useI18n()
  const el = useRef(null)
  const st = useRef({})
  const [q, setQ] = useState('')
  const [results, setResults] = useState([])
  const [msg, setMsg] = useState(null)
  const [mapOk, setMapOk] = useState(true)

  const place = (lat, lon, patch) => {
    const { map } = st.current
    if (map) {
      if (!st.current.marker) {
        st.current.marker = L.marker([lat, lon], { draggable: true }).addTo(map)
        st.current.marker.on('dragend', () => { const p = st.current.marker.getLatLng(); onChange({ ...st.current.value, latitude: p.lat, longitude: p.lng, loc_source: 'map', accuracy_m: null }) })
      } else st.current.marker.setLatLng([lat, lon])
      map.setView([lat, lon], Math.max(map.getZoom(), 16))
    }
    onChange({ ...st.current.value, latitude: lat, longitude: lon, ...patch })
  }
  st.current.value = value

  useEffect(() => {
    const map = makeMap(el.current, center || [48.8566, 2.3522], 12, () => { setMapOk(false); onMapFail?.() })
    st.current.map = map
    map.on('click', (e) => place(e.latlng.lat, e.latlng.lng, { loc_source: 'map', accuracy_m: null }))
    return () => map.remove()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const locate = () => {
    setMsg(null)
    if (!navigator.geolocation) return setMsg(t('loc.geo_unsupported'))
    navigator.geolocation.getCurrentPosition(
      (p) => place(p.coords.latitude, p.coords.longitude, { loc_source: 'gps', accuracy_m: Math.round(p.coords.accuracy) }),
      () => setMsg(t('loc.geo_denied')), { enableHighAccuracy: true, timeout: 10000 })
  }
  const search = async (e) => {
    e.preventDefault(); setMsg(null)
    try {
      const { api } = await import('../api.js')
      const r = await api(`/public/geocode?q=${encodeURIComponent(q)}&lang=${lang}`)
      setResults(r); if (!r.length) setMsg(t('loc.no_result'))
    } catch (x) { setMsg(err(x) + ' ' + t('loc.manual_hint')) }
  }
  const acc = value.latitude == null ? 'unknown' : value.loc_source === 'address' || value.accuracy_m > 50 ? 'approximate' : 'exact'

  return (
    <div className="locpicker">
      <label htmlFor="addr">{t('loc.address')}</label>
      <p className="hint">{t('loc.address_hint')}</p>
      <input id="addr" value={value.address} maxLength={300} onChange={(e) => onChange({ ...value, address: e.target.value })} autoComplete="street-address" />
      <div className="row">
        <button type="button" className="btn" onClick={locate}>{t('loc.use_gps')}</button>
        {geocoderEnabled && (
          <form className="row grow" onSubmit={search} role="search">
            <input aria-label={t('loc.search')} placeholder={t('loc.search')} value={q} onChange={(e) => setQ(e.target.value)} />
            <button className="btn" disabled={q.trim().length < 3}>{t('loc.search_btn')}</button>
          </form>
        )}
      </div>
      {msg && <p className="alert alert-warn" role="status">{msg}</p>}
      {results.length > 0 && (
        <ul className="results" aria-label={t('loc.results')}>
          {results.map((r) => (
            <li key={r.label}><button type="button" className="linklike" onClick={() => { place(r.latitude, r.longitude, { address: r.label, loc_source: 'address', accuracy_m: null }); setResults([]) }}>{r.label}</button></li>
          ))}
        </ul>
      )}
      {mapOk ? <div ref={el} className="map map-sm" aria-label={t('loc.map_hint')} /> : <p className="alert alert-warn">{t('map.unavailable_form')}</p>}
      {!mapOk && <div ref={el} style={{ display: 'none' }} />}
      <p className="hint" role="status">{t('loc.precision')}: <strong>{t(`precision.${acc}`)}</strong>{value.latitude != null && ` (${value.latitude.toFixed(5)}, ${value.longitude.toFixed(5)})`}</p>
    </div>
  )
}
