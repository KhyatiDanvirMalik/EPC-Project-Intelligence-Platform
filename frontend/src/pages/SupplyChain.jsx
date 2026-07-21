import { useState, Fragment } from 'react'
import TitleBlock from '../components/TitleBlock.jsx'
import StatCard from '../components/StatCard.jsx'
import Badge from '../components/Badge.jsx'
import { useApi } from '../hooks.js'
import { api } from '../api.js'

const STAGE_LABELS = {
  manufacturing: 'Manufacturing',
  port_out: 'Port (Origin)',
  in_transit: 'In Transit',
  port_in: 'Port (Destination)',
  customs: 'Customs',
  last_mile: 'Last Mile',
  delivered: 'Delivered',
}

export default function SupplyChain() {
  const { data: summary, loading: sLoading } = useApi(() => api.supplyChainSummary(), [])
  const { data: shipments, loading: shLoading } = useApi(() => api.shipments(), [])
  const [expanded, setExpanded] = useState(null)
  const [alternatives, setAlternatives] = useState({})

  async function toggleExpand(shipment) {
    if (expanded === shipment.id) {
      setExpanded(null)
      return
    }
    setExpanded(shipment.id)
    if (!alternatives[shipment.id] && (shipment.risk_level === 'critical' || shipment.risk_level === 'at_risk')) {
      const alt = await api.shipmentAlternatives(shipment.id)
      setAlternatives((a) => ({ ...a, [shipment.id]: alt }))
    }
  }

  return (
    <div>
      <TitleBlock
        eyebrow="Agent A3 — Geospatial Shipment Tracking + Risk Modelling"
        title="Supply Chain Visibility & Risk Agent"
        meta={[['EQUIPMENT TRACKED', 'UPS · Generators · Chillers · Switchgear · CRAH'], ['AS-OF', '10 JUL 2026']]}
      />

      {sLoading ? (
        <div className="loading">LOADING…</div>
      ) : summary && (
        <div className="grid grid-4">
          <StatCard label="Shipments Tracked" value={summary.total_shipments} />
          <StatCard label="Critical Alerts" value={summary.critical_alerts} tone={summary.critical_alerts > 0 ? 'accent' : 'good'} sub="buffer already negative vs. site need date" />
          <StatCard label="At-Risk Alerts" value={summary.at_risk_alerts} tone={summary.at_risk_alerts > 0 ? 'warn' : 'good'} sub="≤ 7 days buffer remaining" />
          <StatCard label="On Track" value={summary.by_risk_level?.on_track || 0} tone="good" />
        </div>
      )}

      <h2 className="section-title">Shipment Tracker — Ranked by Risk</h2>
      <div className="panel" style={{ padding: 0 }}>
        {shLoading ? (
          <div className="loading" style={{ padding: 18 }}>LOADING SHIPMENTS…</div>
        ) : !shipments || shipments.length === 0 ? (
          <div className="empty-state">No shipments tracked.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>PO</th>
                <th>Equipment</th>
                <th>Stage</th>
                <th>Origin → Dest.</th>
                <th>Required On-Site</th>
                <th>Buffer</th>
                <th>Risk</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {shipments.map((s) => (
                <Fragment key={s.id}>
                  <tr>
                    <td className="mono strong">{s.po_number}</td>
                    <td>{s.equipment_name}<div className="text-faint" style={{ fontSize: 11 }}>{s.category} · {s.mode}</div></td>
                    <td>
                      <div style={{ fontSize: 12.5 }}>{STAGE_LABELS[s.current_stage] || s.current_stage}</div>
                      <div className="risk-bar-track" style={{ marginTop: 4, width: 80 }}>
                        <div className="risk-bar-fill" style={{ width: `${s.stage_progress_pct}%`, background: 'var(--good)' }} />
                      </div>
                    </td>
                    <td className="text-muted" style={{ fontSize: 12 }}>{s.origin}<br />→ {s.destination}</td>
                    <td className="mono">{s.required_on_site_date}</td>
                    <td className="mono" style={{ color: s.buffer_days < 0 ? 'var(--accent)' : undefined }}>
                      {s.buffer_days >= 0 ? `+${s.buffer_days}d` : `${s.buffer_days}d`}
                    </td>
                    <td><Badge status={s.risk_level} /></td>
                    <td>
                      <button className="btn secondary" style={{ padding: '5px 12px', fontSize: 11.5 }} onClick={() => toggleExpand(s)}>
                        {expanded === s.id ? 'Hide' : 'Details'}
                      </button>
                    </td>
                  </tr>
                  {expanded === s.id && (
                    <tr>
                      <td colSpan={8} style={{ background: 'var(--panel-raised)' }}>
                        <div style={{ padding: '4px 0', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
                          <div>
                            <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--text-faint)', marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                              Milestone History
                            </div>
                            <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12.5, lineHeight: 1.9 }}>
                              {s.milestones.map((m, i) => (
                                <li key={i}>
                                  <span className="mono text-faint">{m.date}</span> — <b>{STAGE_LABELS[m.stage] || m.stage}:</b> {m.note}
                                </li>
                              ))}
                            </ul>
                            {s.linked_task_wbs && (
                              <p className="text-faint" style={{ fontSize: 11, marginTop: 10 }}>
                                Linked schedule task: <span className="mono">{s.linked_task_wbs}</span>
                              </p>
                            )}
                          </div>
                          <div>
                            {(s.risk_level === 'critical' || s.risk_level === 'at_risk') ? (
                              <>
                                <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--text-faint)', marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                                  Procurement Alternatives
                                </div>
                                {!alternatives[s.id] ? (
                                  <div className="loading">EVALUATING OPTIONS…</div>
                                ) : (
                                  <div className="card-list">
                                    {alternatives[s.id].options.map((o, i) => (
                                      <div key={i} style={{ borderLeft: '2px solid var(--line-strong)', paddingLeft: 10 }}>
                                        <div style={{ fontSize: 13, fontWeight: 500 }}>{o.option}</div>
                                        <div className="text-muted" style={{ fontSize: 11.5, marginTop: 2 }}>
                                          Saves: {o.estimated_days_saved} · Cost: {o.estimated_cost_impact}
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </>
                            ) : (
                              <div className="text-faint" style={{ fontSize: 12.5 }}>On track — no corrective action required.</div>
                            )}
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
