import React from 'react'
import './StopsList.css'

const STOP_COLORS = {
  pickup: '#dcfce7', dropoff: '#fee2e2', overnight: '#dbeafe',
  rest: '#dbeafe', fuel: '#fef9c3', break_30: '#f3e8ff',
}
const STOP_ICONS = {
  pickup: '▲', dropoff: '▼', overnight: '🛏', rest: '🛏', fuel: '⛽', break_30: '☕',
}

function fmt(h) {
  const d = Math.floor(h / 24)
  const rem = h % 24
  const hh = Math.floor(rem), mm = Math.round((rem - hh) * 60)
  return d > 0
    ? `Day ${d + 1}, ${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`
    : `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`
}

export default function StopsList({ stops }) {
  return (
    <div className="stops-list">
      <div className="stops-header"><span className="stops-count">{stops.length} stops</span></div>
      <div className="stops-timeline">
        {stops.map((stop, i) => (
          <div className="stop-item" key={i}>
            <div className="stop-connector">
              <div className="stop-dot" style={{ background: STOP_COLORS[stop.type] || '#f0f0f0' }}>
                {STOP_ICONS[stop.type] || '•'}
              </div>
              {i < stops.length - 1 && <div className="stop-line" />}
            </div>
            <div className="stop-content">
              <div className="stop-name">{stop.name}</div>
              <div className="stop-meta">
                <span className="stop-time">{fmt(stop.elapsed_hours)}</span>
                <span className="stop-dur">⏱ {(stop.duration_hours * 60).toFixed(0)} min</span>
                <span className="stop-od">📍 {stop.odometer.toFixed(0)} mi</span>
              </div>
              {stop.notes && <div className="stop-notes">{stop.notes}</div>}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
