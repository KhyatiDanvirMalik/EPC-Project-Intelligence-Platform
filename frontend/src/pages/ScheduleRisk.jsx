import { useState, Fragment } from 'react'
import TitleBlock from '../components/TitleBlock.jsx'
import StatCard from '../components/StatCard.jsx'
import Badge from '../components/Badge.jsx'
import { useApi } from '../hooks.js'
import { api } from '../api.js'

const RISK_COLOR = { critical: '#FF7A33', high: '#E8B34D', medium: '#E8B34D', low: '#4FC8D6' }

export default function ScheduleRisk() {
  const { data: summary, loading: sLoading } = useApi(() => api.scheduleSummary(), [])
  const { data: tasks, loading: tLoading } = useApi(() => api.scheduleAnalysis(), [])
  const { data: briefing } = useApi(() => api.scheduleBriefing(), [])
  const [expanded, setExpanded] = useState(null)

  return (
    <div>
      <TitleBlock
        eyebrow="Agent A2 — Critical Path Method + Multi-Factor Risk Join"
        title="Predictive Schedule Risk Engine"
        meta={[['AS-OF', '10 JUL 2026'], ['METHOD', 'CPM · Procurement Join · Workforce Join · Weather']]}
      />

      {sLoading ? (
        <div className="loading">LOADING…</div>
      ) : summary && summary.total_tasks > 0 && (
        <div className="grid grid-4">
          <StatCard label="Active Tasks Tracked" value={summary.total_tasks} />
          <StatCard label="On Critical Path" value={summary.critical_path_tasks} tone="warn" />
          <StatCard label="High / Critical Risk" value={(summary.by_risk_level?.high || 0) + (summary.by_risk_level?.critical || 0)} tone="accent" />
          <StatCard label="Avg. Lead Time (at-risk)" value={summary.avg_lead_time_weeks_for_at_risk_tasks ?? '—'} unit="wks" sub="advance warning before planned start" />
        </div>
      )}

      {briefing && (
        <>
          <h2 className="section-title">Project Director Briefing</h2>
          <div className="panel">
            <p style={{ fontSize: 13.5, lineHeight: 1.6, margin: 0 }}>{briefing.narrative}</p>
          </div>
        </>
      )}

      <h2 className="section-title">Task Risk Register — Ranked by Composite Score</h2>
      <div className="panel" style={{ padding: 0 }}>
        {tLoading ? (
          <div className="loading" style={{ padding: 18 }}>RUNNING CPM ANALYSIS…</div>
        ) : !tasks || tasks.length === 0 ? (
          <div className="empty-state">No active tasks to analyze.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>WBS</th>
                <th>Task</th>
                <th>Trade</th>
                <th>Planned Start</th>
                <th>Float</th>
                <th>Risk Score</th>
                <th>Lead Time</th>
                <th>Level</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {tasks.map((t) => (
                <Fragment key={t.wbs_code}>
                  <tr>
                    <td className="mono strong">{t.wbs_code}</td>
                    <td>
                      {t.name}
                      {t.is_critical_path && <span className="text-faint" style={{ fontSize: 10.5, marginLeft: 6 }}>◆ CRITICAL PATH</span>}
                    </td>
                    <td className="text-muted" style={{ fontSize: 12.5 }}>{t.trade}</td>
                    <td className="mono">{t.planned_start}</td>
                    <td className="mono">{t.float_days}d</td>
                    <td style={{ width: 110 }}>
                      <div className="risk-bar-track">
                        <div className="risk-bar-fill" style={{ width: `${t.risk_score}%`, background: RISK_COLOR[t.risk_level] }} />
                      </div>
                      <span className="mono" style={{ fontSize: 11 }}>{t.risk_score}</span>
                    </td>
                    <td className="mono">{t.lead_time_weeks} wks</td>
                    <td><Badge status={t.risk_level} /></td>
                    <td>
                      <button className="btn secondary" style={{ padding: '5px 12px', fontSize: 11.5 }} onClick={() => setExpanded(expanded === t.wbs_code ? null : t.wbs_code)}>
                        {expanded === t.wbs_code ? 'Hide' : 'Mitigate'}
                      </button>
                    </td>
                  </tr>
                  {expanded === t.wbs_code && (
                    <tr>
                      <td colSpan={9} style={{ background: 'var(--panel-raised)' }}>
                        <div style={{ padding: '4px 0' }}>
                          <div className="tag-row" style={{ marginBottom: 10 }}>
                            {t.shipment_risk && <span className="text-faint" style={{ fontSize: 11 }}>Linked equipment shipment: <Badge status={t.shipment_risk} /></span>}
                            {t.workforce_gap > 0 && <span className="text-faint" style={{ fontSize: 11 }}>Workforce shortfall: {t.workforce_gap} crew</span>}
                            {t.weather_exposed && <span className="text-faint" style={{ fontSize: 11 }}>Monsoon exposure flagged</span>}
                          </div>
                          <div style={{ fontSize: 12, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--text-faint)', marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                            Mitigation Options
                          </div>
                          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13, lineHeight: 1.7 }}>
                            {t.mitigation_options.map((m, i) => <li key={i}>{m}</li>)}
                          </ul>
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
