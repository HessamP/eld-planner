import React, { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import './TripMap.css'

const STOP_COLORS = {
  pickup: '#16a34a', dropoff: '#dc2626', overnight: '#2563eb',
  rest: '#2563eb', fuel: '#d97706', break_30: '#7c3aed', origin: '#2563eb',
}
const STOP_ICONS = { pickup: '▲', dropoff: '▼', overnight: '🛏', rest: '🛏', fuel: '⛽', break_30: '☕', origin: '●' }

function makeIcon(type) {
  const color = STOP_COLORS[type] || '#666'
  const icon = STOP_ICONS[type] || '•'
  return L.divIcon({
    className: '',
    html: `<div style="background:${color};color:#fff;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;border:2px solid rgba(255,255,255,0.8);box-shadow:0 2px 6px rgba(0,0,0,0.25);">${icon}</div>`,
    iconSize: [28, 28], iconAnchor: [14, 14], popupAnchor: [0, -16],
  })
}

export default function TripMap({ geometry, waypoints, stops }) {
  const mapRef = useRef(null)
  const mapInstance = useRef(null)

  useEffect(() => {
    if (mapInstance.current) { mapInstance.current.remove(); mapInstance.current = null }

    const map = L.map(mapRef.current, { zoomControl: true, attributionControl: true })

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map)

    const bounds = []

    if (geometry?.coordinates?.length) {
      const latlngs = geometry.coordinates.map(([lon, lat]) => [lat, lon])
      L.polyline(latlngs, { color: '#2563eb', weight: 3, opacity: 0.8 }).addTo(map)
      latlngs.forEach(ll => bounds.push(ll))
    }

    waypoints.forEach(wp => {
      const ll = [wp.lat, wp.lon]
      bounds.push(ll)
      L.marker(ll, { icon: makeIcon(wp.type) }).addTo(map).bindPopup(`<b>${wp.type.toUpperCase()}</b><br>${wp.name}`)
    })

    if (bounds.length) map.fitBounds(bounds, { padding: [40, 40] })
    mapInstance.current = map
    return () => { map.remove(); mapInstance.current = null }
  }, [geometry, waypoints, stops])

  const legend = [
    { type: 'origin', label: 'Origin / Pickup / Dropoff' },
    { type: 'overnight', label: 'Rest Stop' },
    { type: 'fuel', label: 'Fuel Stop' },
    { type: 'break_30', label: '30-min Break' },
  ]

  return (
    <div className="map-container">
      <div className="map-wrap" ref={mapRef} />
      <div className="map-legend">
        {legend.map(l => (
          <div className="legend-item" key={l.type}>
            <span className="legend-dot" style={{ background: STOP_COLORS[l.type] }} />
            <span>{l.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
