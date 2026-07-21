import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import TitleBlock from '../components/TitleBlock.jsx'
import StatCard from '../components/StatCard.jsx'
import Badge from '../components/Badge.jsx'
import { useApi } from '../hooks.js'
import { api } from '../api.js'

const MODULE_LABELS = {
  spec_compliance: 'Spec & Quality Compliance',
  schedule_risk: 'Schedule Risk Engine',
  supply_chain: 'Supply Chain Visibility',
  commissioning: 'Commissioning QA',
  rfi_intelligence: 'RFI Intelligence',
}

export default function Dashboard() {
  const { data, error, loading } = useApi(() => api.overview(), [])
  const { data: ncs } = useApi(() => api.allNonConformances(), [])

  if (loading) return <div className="loading">LOADING PROJECT INTELLIGENCE OVERVIEW…</div>
  if (error) return <div className="error-box">Failed to load dashboard: {error}</div>
  if (!data) return null

  const hoursChartData = Object.entries(data.coordination_effort.hours_saved_by_module || {}).map(([k, v]) => ({
    module: MODULE_LABELS[k] || k,
    hours: v,
  }))

  return (
    <div>
      <TitleBlock
        eyebrow="AI Intelligence Platform — Executive Overview"
        title="Project Delivery Control Room"
        meta={[
          ['PROJECT', 'Hyperscale DC-01'],
          ['AS-OF', '10 JUL 2026'],
          ['TARGET', 'TIER III CERTIFICATION'],
        ]}
      />

      <h2 className="section-title">Coordination Effort Recovered</h2>
      <div className="grid grid-4">
        <StatCard
          label="Total Hours Saved"
          value={data.coordination_effort.total_hours_saved}
          unit="hrs"
          sub="Manual coordination effort displaced by AI agents to date"
          tone="accent"
        />
        <StatCard
          label="Open Non-Conformances"
          value={data.quality.open_non_conformances}
          sub="Across spec compliance + commissioning"
          tone={data.quality.open_non_conformances > 3 ? 'warn' : undefined}
        />
        <StatCard
          label="Active Supply Chain Alerts"
          value={data.supply_chain.active_alerts}
          sub={`${data.supply_chain.critical_alerts} at critical risk`}
          tone={data.supply_chain.critical_alerts > 0 ? 'accent' : 'good'}
        />
        <StatCard
          label="High/Critical Schedule Risks"
          value={data.schedule_risk.high_or_critical_risk_tasks}
          sub={`of ${data.schedule_risk.tasks_tracked} active tasks tracked`}
          tone={data.schedule_risk.high_or_critical_risk_tasks > 0 ? 'warn' : 'good'}
        />
      </div>

      <div className="grid grid-2" style={{ marginTop: 14 }}>
        <div className="panel">
          <div className="label" style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-faint)', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Hours Saved by Agent
          </div>
          {hoursChartData.length === 0 ? (
            <div className="empty-state">No coordination activity logged yet.</div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={hoursChartData} layout="vertical" margin={{ left: 12, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#232B31" horizontal={false} />
                <XAxis type="number" stroke="#5B6870" fontSize={11} />
                <YAxis type="category" dataKey="module" stroke="#8B98A1" fontSize={11} width={170} />
                <Tooltip
                  contentStyle={{ background: '#161D22', border: '1px solid #34404A', fontSize: 12 }}
                  formatter={(v) => [`${v} hrs`, 'Saved']}
                />
                <Bar dataKey="hours" fill="#FF7A33" barSize={18} />
              </BarChart>
            </ResponsiveContainer>
          )}
          <p className="text-faint" style={{ fontSize: 11, marginTop: 10, lineHeight: 1.5 }}>
            {data.coordination_effort.note}
          </p>
        </div>

        <div className="panel">
          <div className="label" style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-faint)', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            Module Snapshot
          </div>
          <div className="card-list">
            <SnapshotRow label="Procurement items reviewed" value={data.spec_compliance.items_reviewed} tag={`${data.spec_compliance.detection_rate_pct ?? 0}% flagged`} />
            <SnapshotRow label="Avg. compliance score" value={data.spec_compliance.avg_compliance_score ?? '—'} />
            <SnapshotRow label="Shipments tracked" value={data.supply_chain.shipments_tracked} />
            <SnapshotRow label="Commissioning coverage" value={`${data.commissioning.coverage_pct}%`} tag={`${data.commissioning.passed} pass / ${data.commissioning.failed} fail`} />
            <SnapshotRow label="Avg. lead time, at-risk tasks" value={data.schedule_risk.avg_lead_time_weeks != null ? `${data.schedule_risk.avg_lead_time_weeks} wks` : '—'} />
          </div>
        </div>
      </div>

      <h2 className="section-title">
        Non-Conformance Register
        <span className="text-faint" style={{ fontFamily: 'var(--font-mono)', fontSize: 11, fontWeight: 400 }}>
          {ncs ? `${ncs.length} TOTAL` : ''}
        </span>
      </h2>
      <div className="panel" style={{ padding: 0 }}>
        {!ncs || ncs.length === 0 ? (
          <div className="empty-state">No non-conformances logged.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Severity</th>
                <th>Finding</th>
                <th>Source Agent</th>
                <th>Spec / Task Ref</th>
                <th>Status</th>
                <th>Logged</th>
              </tr>
            </thead>
            <tbody>
              {ncs.slice(0, 12).map((n) => (
                <tr key={n.id}>
                  <td><Badge status={n.severity} /></td>
                  <td style={{ maxWidth: 420 }}>
                    <div style={{ fontWeight: 500 }}>{n.title}</div>
                    <div className="text-muted" style={{ fontSize: 12, marginTop: 2 }}>{n.description}</div>
                  </td>
                  <td className="mono">{n.source_module}</td>
                  <td className="mono strong">{n.spec_code || '—'}</td>
                  <td><Badge status={n.status} /></td>
                  <td className="mono">{new Date(n.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

function SnapshotRow({ label, value, tag }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid var(--line)' }}>
      <span className="text-muted" style={{ fontSize: 13 }}>{label}</span>
      <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <span className="mono strong" style={{ fontSize: 13 }}>{value}</span>
        {tag && <span className="text-faint" style={{ fontSize: 11 }}>{tag}</span>}
      </span>
    </div>
  )
}
