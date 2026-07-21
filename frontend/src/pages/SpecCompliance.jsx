import { useState, Fragment } from 'react'
import TitleBlock from '../components/TitleBlock.jsx'
import StatCard from '../components/StatCard.jsx'
import Badge from '../components/Badge.jsx'
import { useApi } from '../hooks.js'
import { api } from '../api.js'

const EMPTY_FORM = { po_number: '', item_name: '', category: '', vendor: '', spec_code: '', submitted_value: '', unit: '' }

export default function SpecCompliance() {
  const { data: summary, loading: sLoading } = useApi(() => api.complianceSummary(), [])
  const { data: items, loading: iLoading, reload: reloadItems } = useApi(() => api.procurementItems(), [])
  const { data: clauses } = useApi(() => api.specClauses(), [])
  const [expanded, setExpanded] = useState({})
  const [form, setForm] = useState(EMPTY_FORM)
  const [submitting, setSubmitting] = useState(false)
  const [showForm, setShowForm] = useState(false)

  async function toggleEvaluate(item) {
    if (expanded[item.id]) {
      setExpanded((e) => ({ ...e, [item.id]: null }))
      return
    }
    const result = await api.evaluateItem(item.id)
    setExpanded((e) => ({ ...e, [item.id]: result }))
    reloadItems()
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setSubmitting(true)
    try {
      await api.createProcurementItem(form)
      setForm(EMPTY_FORM)
      setShowForm(false)
      reloadItems()
    } catch (err) {
      alert('Failed to submit item: ' + err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div>
      <TitleBlock
        eyebrow="Agent A1"
        title="Specification & Quality Compliance Agent"
        meta={[['CLAUSES INDEXED', clauses?.length ?? '—'], ['STANDARDS', 'TIA-942 · IEC · NFPA · BICSI']]}
      />

      {sLoading ? (
        <div className="loading">LOADING…</div>
      ) : summary && (
        <div className="grid grid-4">
          <StatCard label="Items Reviewed" value={summary.evaluated_items} sub={`of ${summary.total_items} submitted`} />
          <StatCard label="Items Flagged" value={summary.flagged_items} tone={summary.flagged_items > 0 ? 'accent' : 'good'} />
          <StatCard label="Detection Rate" value={summary.detection_rate_pct ?? '—'} unit="%" sub="of reviewed items non-compliant" />
          <StatCard label="Avg. Compliance Score" value={summary.average_compliance_score ?? '—'} unit="/100" />
        </div>
      )}

      <h2 className="section-title">
        Procurement & Submittal Items
        <button className="btn secondary" onClick={() => setShowForm((s) => !s)}>
          {showForm ? 'Cancel' : '+ Submit New Item'}
        </button>
      </h2>

      {showForm && (
        <form className="panel" onSubmit={handleSubmit} style={{ marginBottom: 18 }}>
          <div className="grid grid-3">
            <div className="field">
              <label>PO Number</label>
              <input required value={form.po_number} onChange={(e) => setForm({ ...form, po_number: e.target.value })} placeholder="PO-3001" />
            </div>
            <div className="field">
              <label>Item Name</label>
              <input required value={form.item_name} onChange={(e) => setForm({ ...form, item_name: e.target.value })} placeholder="e.g. UPS System - Battery Autonomy" />
            </div>
            <div className="field">
              <label>Category</label>
              <input required value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} placeholder="UPS / Generator / Chiller / CRAH…" />
            </div>
            <div className="field">
              <label>Vendor</label>
              <input required value={form.vendor} onChange={(e) => setForm({ ...form, vendor: e.target.value })} />
            </div>
            <div className="field">
              <label>Spec Code (optional — leave blank to let the agent match it)</label>
              <select value={form.spec_code} onChange={(e) => setForm({ ...form, spec_code: e.target.value })}>
                <option value="">Auto-match via retrieval</option>
                {clauses?.map((c) => (
                  <option key={c.spec_code} value={c.spec_code}>{c.spec_code} — {c.parameter_name}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Submitted Value</label>
              <input required value={form.submitted_value} onChange={(e) => setForm({ ...form, submitted_value: e.target.value })} placeholder="e.g. 91.2 or N+1" />
            </div>
            <div className="field">
              <label>Unit (optional)</label>
              <input value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })} placeholder="%, kV, kW…" />
            </div>
          </div>
          <button className="btn" type="submit" disabled={submitting}>{submitting ? 'Evaluating…' : 'Submit & Evaluate'}</button>
        </form>
      )}

      <div className="panel" style={{ padding: 0 }}>
        {iLoading ? (
          <div className="loading" style={{ padding: 18 }}>LOADING ITEMS…</div>
        ) : !items || items.length === 0 ? (
          <div className="empty-state">No procurement items submitted yet.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>PO</th>
                <th>Item</th>
                <th>Vendor</th>
                <th>Spec Ref</th>
                <th>Submitted Value</th>
                <th>Score</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <Fragment key={item.id}>
                  <tr>
                    <td className="mono">{item.po_number}</td>
                    <td>{item.item_name}<div className="text-faint" style={{ fontSize: 11 }}>{item.category}</div></td>
                    <td className="text-muted" style={{ fontSize: 12.5 }}>{item.vendor}</td>
                    <td className="mono strong">{item.spec_code || 'auto'}</td>
                    <td className="mono strong">{item.submitted_value} {item.unit || ''}</td>
                    <td className="mono">{item.compliance_score ?? '—'}</td>
                    <td><Badge status={item.status} /></td>
                    <td>
                      <button className="btn secondary" style={{ padding: '5px 12px', fontSize: 11.5 }} onClick={() => toggleEvaluate(item)}>
                        {expanded[item.id] ? 'Hide' : 'Explain'}
                      </button>
                    </td>
                  </tr>
                  {expanded[item.id] && (
                    <tr>
                      <td colSpan={8} style={{ background: 'var(--panel-raised)' }}>
                        <ExplanationPanel result={expanded[item.id]} />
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

function ExplanationPanel({ result }) {
  if (result.status === 'unresolved') {
    return <div className="text-muted" style={{ fontSize: 13 }}>{result.message}</div>
  }
  return (
    <div style={{ padding: '4px 0' }}>
      <div className="tag-row" style={{ marginBottom: 8 }}>
        <Badge status={result.severity === 'none' ? 'pass' : result.severity} />
        <span className="text-faint" style={{ fontSize: 11 }}>
          Matched {result.spec_code} ({result.standard_ref}) — confidence {Math.round(result.spec_match_confidence * 100)}%
        </span>
      </div>
      <div className="text-muted" style={{ fontSize: 13, marginBottom: 4 }}><b style={{ color: 'var(--text)' }}>Requirement:</b> {result.requirement}</div>
      <div className="text-muted" style={{ fontSize: 13 }}><b style={{ color: 'var(--text)' }}>Finding:</b> {result.deviation_detail}</div>
      <div className="explanation-box">
        <span className="src">{result.explanation_source === 'llm' ? 'AI-Generated Explanation' : 'Rule-Based Explanation'}</span>
        {result.explanation}
      </div>
    </div>
  )
}
