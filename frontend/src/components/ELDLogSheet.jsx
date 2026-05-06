import React, { useRef, useEffect } from 'react'
import './ELDLogSheet.css'

const STATUS_ORDER = ['off_duty', 'sleeper_berth', 'driving', 'on_duty_not_driving']
const STATUS_LABELS = {
  off_duty: '1. Off Duty',
  sleeper_berth: '2. Sleeper\nBerth',
  driving: '3. Driving',
  on_duty_not_driving: '4. On Duty\n(Not Driving)',
}

const HOUR_LABELS = [
  'Mid-\nnight','1','2','3','4','5','6','7','8','9','10','11',
  'Noon','1','2','3','4','5','6','7','8','9','10','11','Mid-\nnight',
]

export default function ELDLogSheet({ log, summary }) {
  const canvasRef = useRef(null)

  useEffect(() => {
    if (!log || !canvasRef.current) return
    drawLog(canvasRef.current, log, summary)
  }, [log, summary])

  function handleDownload() {
    const canvas = canvasRef.current
    if (!canvas) return
    const link = document.createElement('a')
    link.download = `ELD-${log.date_label.replace(' ', '-')}.png`
    link.href = canvas.toDataURL('image/png')
    link.click()
  }

  const hs = log?.hours_summary || {}
  const items = [
    { key: 'off_duty', label: 'Off Duty' },
    { key: 'sleeper_berth', label: 'Sleeper Berth' },
    { key: 'driving', label: 'Driving' },
    { key: 'on_duty_not_driving', label: 'On Duty (Not Driving)' },
  ]
  const total = items.reduce((s, i) => s + (hs[i.key] || 0), 0)
  const hasHazmat = log?.hazmat_annotations?.length > 0

  return (
    <div className="eld-sheet-wrap">
      <div className="eld-toolbar">
        <span className="eld-day-label">{log.date_label}</span>
        <span className="eld-route">{log.from_location} → {log.to_location}</span>
        <span className="eld-miles">{log.total_miles} mi</span>
        {hasHazmat && (
          <span className="eld-hazmat-badge">⚠ § 397.5 Applied</span>
        )}
        <button className="eld-download-btn" onClick={handleDownload}>↓ Download PNG</button>
      </div>

      {/* § 397.5 annotation banner on the log */}
      {hasHazmat && (
        <div className="eld-hazmat-banner">
          <strong>§ 397.5 Notice:</strong> {log.hazmat_annotations[0]}
        </div>
      )}

      <div className="eld-canvas-container">
        <canvas ref={canvasRef} style={{ width: '100%', height: 'auto', display: 'block' }} />
      </div>

      <div className="hours-summary">
        {items.map(item => (
          <div className="hour-item" key={item.key}>
            <span className="hour-label">{item.label}</span>
            <span className="hour-val">{(hs[item.key] || 0).toFixed(2)}</span>
          </div>
        ))}
        <div className="hour-item total">
          <span className="hour-label">Total Hours</span>
          <span className="hour-val">{total.toFixed(2)}</span>
        </div>
      </div>
    </div>
  )
}

// ─── Canvas Drawing ───────────────────────────────────────────────────────────

function drawLog(canvas, log, summary) {
  const W = 1050
  const H = 660
  canvas.width = W
  canvas.height = H

  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, W, H)

  const ML = 160
  const MR = 70
  const GRID_W = W - ML - MR
  const ROW_H = 60
  const GRID_TOP = 185
  const REMARKS_TOP = GRID_TOP + ROW_H * 4 + 2
  const REMARKS_H = 72
  const RECAP_TOP = REMARKS_TOP + REMARKS_H + 18

  const BLACK = '#000'
  const GRAY = '#555'
  const LGRAY = '#aaa'
  const LLGRAY = '#ddd'
  const RED = '#cc0000'
  const ORANGE = '#c05000'
  const HAZMAT_RED = '#cc0000'

  const isHazmat = log.cargo_type === 'hazmat' || log.cargo_type === 'explosives'
  const isExplosives = log.cargo_type === 'explosives'

  function xForHour(h) { return ML + (h / 24) * GRID_W }

  // ── Header ──────────────────────────────────────────────────────────
  ctx.font = 'bold 13px Arial, sans-serif'
  ctx.fillStyle = BLACK
  ctx.textAlign = 'center'
  ctx.fillText("DRIVER'S DAILY LOG", W / 2, 20)
  ctx.font = '10px Arial, sans-serif'
  ctx.fillText('(24 hours)', W / 2, 33)

  ctx.textAlign = 'right'
  ctx.font = '9px Arial, sans-serif'
  ctx.fillStyle = GRAY
  ctx.fillText('Original – File at home terminal.', W - 8, 16)
  ctx.fillText('Duplicate – Driver retains in his/her possession for 8 days.', W - 8, 28)

  // Cargo type label top-right
  if (isHazmat) {
    const cargoLabel = isExplosives
      ? 'EXPLOSIVES – DIV 1.1/1.2/1.3  |  § 397.5(a) ATTENDANCE REQUIRED'
      : 'HAZMAT  |  § 397.5(c) ATTENDANCE REQUIRED ON PUBLIC ROADS'
    ctx.font = 'bold 9px Arial, sans-serif'
    ctx.fillStyle = HAZMAT_RED
    ctx.textAlign = 'right'
    ctx.fillText(cargoLabel, W - 8, 40)
  }

  ctx.fillStyle = BLACK
  ctx.textAlign = 'left'
  ctx.font = '10px Arial, sans-serif'

  const lx = 8
  ctx.fillText(`Date:  ${log.date_label}`, lx, 58)
  ctx.fillText(`Total Miles Driving Today:  ${log.total_miles}`, lx, 74)
  ctx.fillText(`From:  ${log.from_location || '—'}`, lx, 90)
  ctx.fillText(`To:    ${log.to_location || '—'}`, lx, 106)

  const rx = W / 2 + 10
  ctx.fillText('Name of Carrier:  Independent Carrier', rx, 58)
  ctx.fillText('Main Office Address:  —', rx, 74)
  ctx.fillText('Truck/Tractor & Trailer No.:  TRK-001', rx, 90)
  ctx.fillText('Home Terminal Address:  —', rx, 106)

  ctx.strokeStyle = BLACK
  ctx.lineWidth = 1
  ctx.beginPath(); ctx.moveTo(6, 120); ctx.lineTo(W - 6, 120); ctx.stroke()

  // ── Hour labels ──────────────────────────────────────────────────────
  const LABEL_TOP = GRID_TOP - 30
  ctx.fillStyle = BLACK
  ctx.font = '8px Arial, sans-serif'
  ctx.textAlign = 'center'
  for (let h = 0; h <= 24; h++) {
    const x = xForHour(h)
    const lbl = HOUR_LABELS[h]
    if (lbl.includes('\n')) {
      const parts = lbl.split('\n')
      ctx.fillText(parts[0], x, LABEL_TOP)
      ctx.fillText(parts[1], x, LABEL_TOP + 10)
    } else {
      ctx.fillText(lbl, x, LABEL_TOP + 4)
    }
  }
  ctx.font = 'bold 8px Arial, sans-serif'
  ctx.fillText('Total', W - MR + MR / 2, LABEL_TOP)
  ctx.fillText('Hours', W - MR + MR / 2, LABEL_TOP + 10)

  // ── Grid rows ────────────────────────────────────────────────────────
  STATUS_ORDER.forEach((statusKey, rowIdx) => {
    const y = GRID_TOP + rowIdx * ROW_H
    const midY = y + ROW_H / 2

    // Background
    ctx.fillStyle = rowIdx % 2 === 0 ? '#fff' : '#fafafa'
    ctx.fillRect(ML, y, GRID_W, ROW_H)

    // Row label
    ctx.fillStyle = BLACK
    ctx.font = '10px Arial, sans-serif'
    ctx.textAlign = 'right'
    const labelLines = STATUS_LABELS[statusKey].split('\n')
    const labelX = ML - 6
    if (labelLines.length === 2) {
      ctx.fillText(labelLines[0], labelX, midY - 5)
      ctx.fillText(labelLines[1], labelX, midY + 7)
    } else {
      ctx.fillText(labelLines[0], labelX, midY + 4)
    }

    // Vertical grid lines
    for (let h = 0; h <= 24; h++) {
      const x = xForHour(h)
      if (h % 6 === 0) {
        ctx.strokeStyle = BLACK; ctx.lineWidth = 1
      } else {
        ctx.strokeStyle = LGRAY; ctx.lineWidth = 0.5
      }
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + ROW_H); ctx.stroke()

      if (h < 24) {
        // Quarter-hour ticks
        for (let q = 1; q <= 3; q++) {
          if (q === 2) continue // half-hour handled separately
          const xq = xForHour(h + q * 0.25)
          const tk = 7
          ctx.strokeStyle = LLGRAY; ctx.lineWidth = 0.4
          ctx.beginPath(); ctx.moveTo(xq, y); ctx.lineTo(xq, y + tk); ctx.stroke()
          ctx.beginPath(); ctx.moveTo(xq, y + ROW_H - tk); ctx.lineTo(xq, y + ROW_H); ctx.stroke()
        }
        // Half-hour tick
        const xhalf = xForHour(h + 0.5)
        ctx.strokeStyle = LGRAY; ctx.lineWidth = 0.6
        ctx.beginPath(); ctx.moveTo(xhalf, y); ctx.lineTo(xhalf, y + 12); ctx.stroke()
        ctx.beginPath(); ctx.moveTo(xhalf, y + ROW_H - 12); ctx.lineTo(xhalf, y + ROW_H); ctx.stroke()
      }
    }

    // ── Duty status entries ──
    const entries = (log.entries || []).filter(e => e.status === statusKey)
    entries.forEach(entry => {
      if (entry.duration <= 0.001) return
      const x1 = xForHour(entry.start_hour)
      const x2 = xForHour(entry.end_hour)
      const is397 = entry.note && entry.note.includes('397.5')

      // For § 397.5 on-duty-not-driving entries: dashed line + orange color
      // to visually distinguish from normal on-duty
      if (is397) {
        // Hatched background to mark the § 397.5 period
        ctx.save()
        ctx.beginPath()
        ctx.rect(x1, y + 2, x2 - x1, ROW_H - 4)
        ctx.clip()
        ctx.strokeStyle = '#fbbf24'
        ctx.lineWidth = 1
        const spacing = 6
        for (let xi = x1 - ROW_H; xi < x2 + ROW_H; xi += spacing) {
          ctx.beginPath()
          ctx.moveTo(xi, y + 2)
          ctx.lineTo(xi + ROW_H, y + ROW_H - 2)
          ctx.stroke()
        }
        ctx.restore()

        // Main line — orange/red dashed
        ctx.strokeStyle = ORANGE
        ctx.lineWidth = 2.5
        ctx.setLineDash([6, 3])
        ctx.beginPath(); ctx.moveTo(x1, midY); ctx.lineTo(x2, midY); ctx.stroke()
        ctx.setLineDash([])

        // Vertical drops — orange
        ctx.strokeStyle = ORANGE; ctx.lineWidth = 2
        ctx.beginPath(); ctx.moveTo(x1, y + 2); ctx.lineTo(x1, y + ROW_H - 2); ctx.stroke()
        ctx.beginPath(); ctx.moveTo(x2, y + 2); ctx.lineTo(x2, y + ROW_H - 2); ctx.stroke()

        // Dots — orange filled
        ctx.fillStyle = ORANGE
        ctx.beginPath(); ctx.arc(x1, midY, 3.5, 0, Math.PI * 2); ctx.fill()
        ctx.beginPath(); ctx.arc(x2, midY, 3.5, 0, Math.PI * 2); ctx.fill()

        // Small "§397.5" annotation above the line if wide enough
        if (x2 - x1 > 40) {
          ctx.fillStyle = ORANGE
          ctx.font = 'bold 7px Arial, sans-serif'
          ctx.textAlign = 'center'
          ctx.fillText('§ 397.5', (x1 + x2) / 2, midY - 8)
        }
      } else {
        // Normal entry: solid black line + vertical drops + dots
        ctx.strokeStyle = BLACK
        ctx.lineWidth = 2.5
        ctx.beginPath(); ctx.moveTo(x1, midY); ctx.lineTo(x2, midY); ctx.stroke()

        ctx.lineWidth = 2.5
        ctx.beginPath(); ctx.moveTo(x1, y + 2); ctx.lineTo(x1, y + ROW_H - 2); ctx.stroke()
        ctx.beginPath(); ctx.moveTo(x2, y + 2); ctx.lineTo(x2, y + ROW_H - 2); ctx.stroke()

        ctx.fillStyle = BLACK
        ctx.beginPath(); ctx.arc(x1, midY, 3.5, 0, Math.PI * 2); ctx.fill()
        ctx.beginPath(); ctx.arc(x2, midY, 3.5, 0, Math.PI * 2); ctx.fill()
      }
    })

    // Total hours (right)
    const totalH = entries.reduce((s, e) => s + e.duration, 0)
    ctx.fillStyle = BLACK
    ctx.font = 'bold 11px Arial, sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText(totalH.toFixed(2), W - MR + MR / 2, midY + 4)

    // Row border
    ctx.strokeStyle = BLACK; ctx.lineWidth = 1
    ctx.strokeRect(ML, y, GRID_W, ROW_H)
  })

  // Outer bold border
  ctx.strokeStyle = BLACK; ctx.lineWidth = 2
  ctx.strokeRect(ML, GRID_TOP, GRID_W, ROW_H * 4)

  // ── Legend for § 397.5 if hazmat ────────────────────────────────────
  if (isHazmat) {
    const legy = GRID_TOP + ROW_H * 4 - 16
    const legx = ML + 6

    // Dashed orange line sample
    ctx.strokeStyle = ORANGE; ctx.lineWidth = 2; ctx.setLineDash([5, 3])
    ctx.beginPath(); ctx.moveTo(legx, legy); ctx.lineTo(legx + 30, legy); ctx.stroke()
    ctx.setLineDash([])

    ctx.fillStyle = ORANGE; ctx.font = '8px Arial, sans-serif'; ctx.textAlign = 'left'
    ctx.fillText('= § 397.5 On Duty (vehicle attendance – parked rest not permitted as Off Duty)', legx + 34, legy + 3)
  }

  // ── Remarks section ──────────────────────────────────────────────────
  ctx.fillStyle = BLACK
  ctx.font = 'bold 9px Arial, sans-serif'
  ctx.textAlign = 'left'
  ctx.fillText('REMARKS:', 8, REMARKS_TOP + 14)

  ctx.strokeStyle = BLACK; ctx.lineWidth = 1
  ctx.strokeRect(ML, REMARKS_TOP, GRID_W, REMARKS_H)

  for (let h = 0; h <= 24; h++) {
    const x = xForHour(h)
    ctx.strokeStyle = h % 6 === 0 ? GRAY : LLGRAY
    ctx.lineWidth = h % 6 === 0 ? 0.8 : 0.4
    ctx.beginPath(); ctx.moveTo(x, REMARKS_TOP); ctx.lineTo(x, REMARKS_TOP + 8); ctx.stroke()
    ctx.beginPath(); ctx.moveTo(x, REMARKS_TOP + REMARKS_H - 8); ctx.lineTo(x, REMARKS_TOP + REMARKS_H); ctx.stroke()
  }

  const remarks = (log.remarks || []).slice(0, 9)
  remarks.forEach((r, i) => {
    const col = i % 3
    const row = Math.floor(i / 3)
    const rx = ML + 6 + col * (GRID_W / 3)
    const ry = REMARKS_TOP + 20 + row * 22
    const is397remark = r.note && r.note.includes('397.5')
    ctx.font = 'bold 8px Arial, sans-serif'
    ctx.fillStyle = is397remark ? ORANGE : RED
    ctx.fillText(fmtHour(r.hour), rx, ry)
    ctx.font = '8px Arial, sans-serif'
    ctx.fillStyle = is397remark ? ORANGE : BLACK
    ctx.fillText(trunc([r.location, r.note].filter(Boolean).join(' – '), 38), rx, ry + 11)
  })

  // ── Recap ────────────────────────────────────────────────────────────
  const hs = log.hours_summary || {}
  const driveH = hs.driving || 0
  const onDutyH = (hs.driving || 0) + (hs.on_duty_not_driving || 0)
  const offH = (hs.off_duty || 0) + (hs.sleeper_berth || 0)

  ctx.font = 'bold 9px Arial, sans-serif'; ctx.fillStyle = BLACK; ctx.textAlign = 'left'
  ctx.fillText('RECAP (end of day):', 8, RECAP_TOP + 12)

  const cols = [
    { label: 'Driving', val: driveH.toFixed(2) + ' hrs' },
    { label: 'On-Duty (total)', val: onDutyH.toFixed(2) + ' hrs' },
    { label: 'Off-Duty / Sleeper', val: offH.toFixed(2) + ' hrs' },
  ]
  if (isHazmat) {
    const hazmatOnDuty = (log.entries || [])
      .filter(e => e.note && e.note.includes('397.5'))
      .reduce((s, e) => s + e.duration, 0)
    cols.push({ label: '§ 397.5 Attendance', val: hazmatOnDuty.toFixed(2) + ' hrs', highlight: true })
  }

  cols.forEach((c, i) => {
    const cx = ML + i * 195
    const cy = RECAP_TOP
    ctx.fillStyle = GRAY; ctx.font = '9px Arial, sans-serif'; ctx.textAlign = 'left'
    ctx.fillText(c.label, cx, cy + 10)
    ctx.fillStyle = c.highlight ? ORANGE : BLACK
    ctx.font = `bold 11px Arial, sans-serif`
    ctx.fillText(c.val, cx, cy + 24)
    if (i < cols.length - 1) {
      ctx.strokeStyle = LLGRAY; ctx.lineWidth = 1
      ctx.beginPath(); ctx.moveTo(cx + 190, cy); ctx.lineTo(cx + 190, cy + 30); ctx.stroke()
    }
  })

  // Certification
  const certY = H - 22
  ctx.strokeStyle = LGRAY; ctx.lineWidth = 0.5
  ctx.beginPath(); ctx.moveTo(ML, certY); ctx.lineTo(ML + 280, certY); ctx.stroke()
  ctx.beginPath(); ctx.moveTo(ML + 320, certY); ctx.lineTo(ML + 600, certY); ctx.stroke()
  ctx.fillStyle = GRAY; ctx.font = 'italic 8px Arial, sans-serif'; ctx.textAlign = 'left'
  ctx.fillText("Driver's Signature / Certification", ML, certY + 9)
  ctx.fillText("Date", ML + 320, certY + 9)
  ctx.textAlign = 'right'
  ctx.fillText('I certify that my duty status for this 24-hour period is true and correct.', W - 8, certY - 4)
}

function fmtHour(h) {
  const mins = Math.round(h * 60)
  const hh = Math.floor(mins / 60) % 24
  const mm = mins % 60
  const ampm = hh < 12 ? 'AM' : 'PM'
  return `${hh % 12 || 12}:${String(mm).padStart(2, '0')} ${ampm}`
}

function trunc(s, max) {
  if (!s) return ''
  return s.length > max ? s.slice(0, max - 1) + '…' : s
}
