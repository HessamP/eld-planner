import React, { useState } from 'react'
import './TripForm.css'

const CARGO_OPTIONS = [
  {
    value: 'general',
    label: 'General Freight',
    sub: 'Standard HOS rules apply',
    icon: '📦',
    color: '#2563eb',
  },
  {
    value: 'hazmat',
    label: 'Hazmat – Non-Explosive',
    sub: '§ 397.5(c): vehicle attendance required on public roads. Parked rest = On Duty.',
    icon: '⚠️',
    color: '#d97706',
  },
  {
    value: 'explosives',
    label: 'Explosives (Div 1.1/1.2/1.3)',
    sub: '§ 397.5(a): vehicle must be attended at ALL times. In-vehicle rest = On Duty. Off-vehicle rest required for HOS reset.',
    icon: '🔴',
    color: '#dc2626',
  },
]

export default function TripForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    current_location: '',
    pickup_location: '',
    dropoff_location: '',
    current_cycle_used: 0,
    cargo_type: 'general',
  })

  function set(k, v) { setForm(f => ({ ...f, [k]: v })) }

  const fields = [
    { key: 'current_location', label: 'Current Location', placeholder: 'e.g. Chicago, IL', icon: '◉' },
    { key: 'pickup_location', label: 'Pickup Location', placeholder: 'e.g. St. Louis, MO', icon: '▲' },
    { key: 'dropoff_location', label: 'Dropoff Location', placeholder: 'e.g. Nashville, TN', icon: '▼' },
  ]

  const selected = CARGO_OPTIONS.find(o => o.value === form.cargo_type)
  const cycleVal = Math.min(70, Math.max(0, Number(form.current_cycle_used) || 0))

  return (
    <form className="trip-form" onSubmit={e => {
      e.preventDefault()
      onSubmit({ ...form, current_cycle_used: cycleVal })
    }}>
      <div className="form-title">Trip Details</div>

      {fields.map(f => (
        <div className="field-group" key={f.key}>
          <label className="field-label"><span className="field-icon">{f.icon}</span>{f.label}</label>
          <input
            className="field-input"
            type="text"
            placeholder={f.placeholder}
            value={form[f.key]}
            onChange={e => set(f.key, e.target.value)}
            required
          />
        </div>
      ))}

      <div className="field-group">
        <label className="field-label"><span className="field-icon">⏱</span>Current Cycle Used (hrs)</label>
        <div className="cycle-input-wrap">
          <input
            className="field-input"
            type="number" min="0" max="70" step="0.5"
            placeholder="0 – 70"
            value={form.current_cycle_used}
            onChange={e => {
              const raw = e.target.value
              // Allow empty string while typing, clamp on blur
              set('current_cycle_used', raw === '' ? 0 : Math.min(70, Math.max(0, Number(raw))))
            }}
          />
          <div className="cycle-bar-wrap">
            <div className="cycle-bar-fill" style={{ width: `${Math.min(100, (cycleVal / 70) * 100)}%` }} />
          </div>
          <div className="cycle-label">
            {cycleVal} / 70 hrs used · {Math.max(0, 70 - cycleVal).toFixed(1)} hrs remaining
          </div>
        </div>
      </div>

      {/* Cargo type selector */}
      <div className="field-group">
        <label className="field-label"><span className="field-icon">🚛</span>Cargo Type</label>
        <div className="cargo-options">
          {CARGO_OPTIONS.map(opt => (
            <label
              key={opt.value}
              className={`cargo-option ${form.cargo_type === opt.value ? 'selected' : ''}`}
              style={form.cargo_type === opt.value ? { borderColor: opt.color, background: opt.color + '0d' } : {}}
            >
              <input
                type="radio"
                name="cargo_type"
                value={opt.value}
                checked={form.cargo_type === opt.value}
                onChange={() => set('cargo_type', opt.value)}
              />
              <span className="cargo-icon">{opt.icon}</span>
              <span className="cargo-text">
                <span className="cargo-label">{opt.label}</span>
              </span>
            </label>
          ))}
        </div>

        {/* § 397.5 notice box */}
        {form.cargo_type !== 'general' && (
          <div className={`hazmat-notice ${form.cargo_type}`}>
            <div className="hazmat-notice-title">
              {selected.icon} § 397.5 Attendance Requirement
            </div>
            <div className="hazmat-notice-body">{selected.sub}</div>
          </div>
        )}
      </div>

      <button className="submit-btn" type="submit" disabled={loading}>
        {loading ? <><span className="btn-spinner" />Calculating...</> : '→  Plan Trip'}
      </button>

      <div className="assumptions-box">
        <div className="assumptions-title">Assumptions</div>
        <div className="assumption">✓ 70hr/8-day cycle · Property carrier</div>
        <div className="assumption">✓ Fuel stop every 1,000 miles</div>
        <div className="assumption">✓ 1 hr pickup · 1 hr dropoff · 55 mph avg</div>
        {form.cargo_type === 'general' && (
          <div className="assumption">✓ Parked vehicle rest = Off Duty</div>
        )}
        {form.cargo_type === 'hazmat' && (
          <div className="assumption assumption-warn">⚠ Parked rest on public road = On Duty (§ 397.5(c))</div>
        )}
        {form.cargo_type === 'explosives' && (
          <div className="assumption assumption-warn">🔴 All parked rest = On Duty · Off-vehicle rest required (§ 397.5(a))</div>
        )}
      </div>
    </form>
  )
}
