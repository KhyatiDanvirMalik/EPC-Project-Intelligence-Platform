import { useState } from 'react'
import TitleBlock from '../components/TitleBlock.jsx'
import StatCard from '../components/StatCard.jsx'
import Badge from '../components/Badge.jsx'
import { useApi } from '../hooks.js'
import { api } from '../api.js'

export default function Commissioning() {
  const { data: coverage, loading: cLoading, reload: reloadCoverage } = useApi(() => api.commissioningCoverage(), [])
  const { data: systems, loading: sysLoading } = useApi(() => api.commissioningSystems(), [])
  const [activeSystem, setActiveSystem] = useState(null)
  const system = activeSystem || (systems && systems[0]) || null

  const { data: sequence, loading: seqLoading, reload: reloadSequence } = useApi(
    () => (system ? api.commissioningSequence(system) : Promise.resolve([])), [system]
  )
  const [report, setReport] = useState(null)
  const [reportLoading, setReportLoading] = useState(false)
  const [recording, setRecording] = useState(null)
  const [formValue, setFormValue] = useState('')
  const [formTester, setFormTester] = useState('')

  async function loadReport() {
    setReportLoading(true)
    try {
      const r = await api.commissioningReport(system)
      setReport(r)
    } finally {
      setReportLoading(false)
    }
  }

  async function submitResult(testId) {
    if (!formValue || !formTester) return
    await api.recordTestResult(testId, { measured_value: parseFloat(formValue), tested_by: formTester })
    setRecording(null)
    setFormValue('')
    setFormTester('')
    reloadSequence()
    reloadCoverage()
    setReport(null)
  }

  return (
    <div>
      <TitleBlock
        eyebrow="Agent A4 — Guided IST Sequencing + Auto Test Records"
        title="Commissioning Quality Assurance Copilot"
        meta={[['STANDARDS', 'TIA-942 · BICSI · Uptime Tier III · NFPA 110'], ['AS-OF', '10 JUL 2026']]}
      />

      {cLoading ? (
        <div className="loading">LOADING…</div>
      ) : coverage && (
        <div className="grid grid-4">
          <StatCard label="Test Coverage" value={coverage.coverage_pct} unit="%" sub={`${coverage.completed_tests} of ${coverage.total_tests} tests executed`} />
          <StatCard label="Passed" value={coverage.passed} tone="good" />
          <StatCard label="Failed" value={coverage.failed} tone={coverage.failed > 0 ? 'accent' : undefined} />
          <StatCard label="Not Yet Started" value={coverage.total_tests - coverage.completed_tests} />
        </div>
      )}

      <h2 className="section-title">Integrated System Test Sequence</h2>
      {sysLoading ? (
        <div className="loading">LOADING SYSTEMS…</div>
      ) : (
        <div className="tabs">
          {systems?.map((s) => (
            <div key={s} className={`tab${s === system ? ' active' : ''}`} onClick={() => { setActiveSystem(s); setReport(null) }}>
              {s.replace(' - Integrated Systems Test', '').replace(' - Level 1 Component & Functional Test', '')}
            </div>
          ))}
        </div>
      )}

      <div className="panel" style={{ padding: 0 }}>
        {seqLoading ? (
          <div className="loading" style={{ padding: 18 }}>LOADING SEQUENCE…</div>
        ) : !sequence || sequence.length === 0 ? (
          <div className="empty-state">No test procedures for this system.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Test Code</th>
                <th>Test Name</th>
                <th>Standard</th>
                <th>Acceptance Criteria</th>
                <th>Measured</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {sequence.map((t) => (
                <tr key={t.id}>
                  <td className="mono">{t.sequence_order}</td>
                  <td className="mono strong">{t.test_code}</td>
                  <td>{t.test_name}</td>
                  <td className="text-muted" style={{ fontSize: 12 }}>{t.standard_ref}</td>
                  <td className="text-muted" style={{ fontSize: 12 }}>{t.acceptance_criteria}</td>
                  <td className="mono">{t.measured_value != null ? `${t.measured_value} ${t.unit || ''}` : '—'}</td>
                  <td><Badge status={t.status} /></td>
                  <td>
                    {t.status === 'not_started' || t.status === 'in_progress' ? (
                      recording === t.id ? (
                        <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                          <input
                            placeholder="value"
                            value={formValue}
                            onChange={(e) => setFormValue(e.target.value)}
                            style={{ width: 70, background: 'var(--bg)', border: '1px solid var(--line-strong)', color: 'var(--text)', padding: '5px 7px', fontSize: 12 }}
                          />
                          <input
                            placeholder="tested by"
                            value={formTester}
                            onChange={(e) => setFormTester(e.target.value)}
                            style={{ width: 90, background: 'var(--bg)', border: '1px solid var(--line-strong)', color: 'var(--text)', padding: '5px 7px', fontSize: 12 }}
                          />
                          <button className="btn" style={{ padding: '5px 10px', fontSize: 11 }} onClick={() => submitResult(t.id)}>Log</button>
                        </div>
                      ) : (
                        <button className="btn secondary" style={{ padding: '5px 12px', fontSize: 11.5 }} onClick={() => setRecording(t.id)}>Record Result</button>
                      )
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <h2 className="section-title">
        As-Commissioned Documentation
        <button className="btn secondary" onClick={loadReport} disabled={reportLoading || !system}>
          {reportLoading ? 'Generating…' : 'Generate Summary'}
        </button>
      </h2>
      <div className="panel">
        {report ? (
          <div>
            <div className="explanation-box" style={{ marginTop: 0 }}>
              <span className="src">System Report — {report.system}</span>
              {report.summary}
            </div>
          </div>
        ) : (
          <div className="text-faint" style={{ fontSize: 13 }}>
            Generate an as-commissioned summary paragraph for the selected system's executed tests, ready to drop into the quality documentation package.
          </div>
        )}
      </div>
    </div>
  )
}
