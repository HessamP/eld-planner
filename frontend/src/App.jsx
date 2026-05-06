import React, { useState } from 'react'
import TripForm from './components/TripForm'
import TripMap from './components/TripMap'
import StopsList from './components/StopsList'
import ELDLogSheet from './components/ELDLogSheet'
import TripSummary from './components/TripSummary'
import { API_BASE } from './config'
import axios from 'axios'
import './App.css'

export default function App() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [activeDay, setActiveDay] = useState(0)
  const [activeTab, setActiveTab] = useState('map')

  async function handleSubmit(formData) {
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const res = await axios.post(`${API_BASE}/plan-trip/`, formData)
      setResult(res.data)
      setActiveDay(0)
      setActiveTab('map')
    } catch (e) {
      setError(e.response?.data?.error || e.message || 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-logo">
          <div className="logo-icon">ELD</div>
          <span className="logo-text">Trip Planner</span>
        </div>
        <div className="header-rule">FMCSA 70hr/8-Day · Property Carrier</div>
      </header>

      <div className="app-body">
        <aside className="left-panel">
          <TripForm onSubmit={handleSubmit} loading={loading} />
          {error && (
            <div className="error-box">
              <span className="error-icon">⚠</span>
              <span>{error}</span>
            </div>
          )}
          {result && <TripSummary summary={result.trip_summary} />}
        </aside>

        <main className="right-panel">
          {!result && !loading && (
            <div className="empty-state">
              <div className="empty-icon">🗺️</div>
              <div className="empty-title">Enter trip details to generate your ELD log</div>
              <div className="empty-sub">Route planning · HOS compliance · Daily log sheets</div>
            </div>
          )}

          {loading && (
            <div className="loading-state">
              <div className="loader-ring"></div>
              <div className="loading-text">Planning route & calculating HOS...</div>
            </div>
          )}

          {result && (
            <>
              <div className="tab-bar">
                {['map', 'logs', 'stops'].map(tab => (
                  <button
                    key={tab}
                    className={`tab-btn ${activeTab === tab ? 'active' : ''}`}
                    onClick={() => setActiveTab(tab)}
                  >
                    {tab === 'map' && '🗺 Route Map'}
                    {tab === 'logs' && `📋 ELD Logs (${result.daily_logs.length} days)`}
                    {tab === 'stops' && `📍 Stops (${result.stops.length})`}
                  </button>
                ))}
              </div>

              {activeTab === 'map' && (
                <TripMap geometry={result.route_geometry} waypoints={result.waypoints} stops={result.stops} />
              )}

              {activeTab === 'logs' && (
                <div className="logs-panel">
                  <div className="day-selector">
                    {result.daily_logs.map((log, i) => (
                      <button key={i} className={`day-btn ${activeDay === i ? 'active' : ''}`} onClick={() => setActiveDay(i)}>
                        {log.date_label}
                        <span className="day-miles">{log.total_miles} mi</span>
                      </button>
                    ))}
                  </div>
                  <ELDLogSheet log={result.daily_logs[activeDay]} summary={result.trip_summary} />
                </div>
              )}

              {activeTab === 'stops' && <StopsList stops={result.stops} />}
            </>
          )}
        </main>
      </div>
    </div>
  )
}
