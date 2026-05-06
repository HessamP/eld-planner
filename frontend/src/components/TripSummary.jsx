import React from 'react'
import './TripSummary.css'

export default function TripSummary({ summary }) {
  if (!summary) return null
  const items = [
    { label: 'Total Distance', value: `${summary.total_distance_miles} mi` },
    { label: 'To Pickup', value: `${summary.dist_to_pickup_miles} mi` },
    { label: 'Pickup → Dropoff', value: `${summary.dist_pickup_to_dropoff_miles} mi` },
    { label: 'Trip Duration', value: `${summary.total_trip_hours.toFixed(1)} hrs` },
    { label: 'Calendar Days', value: `${summary.num_days}` },
    { label: 'Cargo Type', value: summary.cargo_label || 'General Freight' },
    { label: 'Cycle Remaining', value: `${(70 - summary.current_cycle_used).toFixed(1)} hrs` },
  ]

  const warnings = summary.hazmat_warnings || []

  return (
    <div className="trip-summary">
      <div className="summary-title">Trip Summary</div>
      {items.map(item => (
        <div className="summary-row" key={item.label}>
          <span className="summary-key">{item.label}</span>
          <span className="summary-val">{item.value}</span>
        </div>
      ))}

      {warnings.length > 0 && (
        <div className="hazmat-warnings">
          <div className="hazmat-warnings-title">⚠ § 397.5 HOS Impact Notices</div>
          {warnings.map((w, i) => (
            <div className="hazmat-warning-item" key={i}>{w}</div>
          ))}
        </div>
      )}
    </div>
  )
}
