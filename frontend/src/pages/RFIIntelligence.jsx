import { useState } from 'react'
import TitleBlock from '../components/TitleBlock.jsx'
import Badge from '../components/Badge.jsx'
import { useApi } from '../hooks.js'
import { api } from '../api.js'

const DISCIPLINES = ['Electrical', 'Mechanical', 'Fire Protection', 'IT Infrastructure', 'Structural', 'Commissioning']

export default function RFIIntelligence() {
  const { data: rfis, loading: rLoading, reload: reloadRfis } = useApi(() => api.listRfis(), [])
  const [question, setQuestion] = useState('')
  const [discipline, setDiscipline] = useState('Electrical')
  const [asking, setAsking] = useState(false)
  const [result, setResult] = useState(null)

  const [showFormalForm, setShowFormalForm] = useState(false)
  const [subject, setSubject] = useState('')
  const [submittedBy, setSubmittedBy] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleAsk(e) {
    e.preventDefault()
    if (!question.trim()) return
    setAsking(true)
    setResult(null)
    try {
      const res = await api.askRfi({ question, discipline })
      setResult(res)
    } catch (err) {
      alert('Query failed: ' + err.message)
    } finally {
      setAsking(false)
    }
  }

  async function handleFormalSubmit(e) {
    e.preventDefault()
    setSubmitting(true)
    try {
      await api.submitRfi({ subject, question, discipline, submitted_by: submittedBy })
      setSubject('')
      setSubmittedBy('')
      setQuestion('')
      setShowFormalForm(false)
      setResult(null)
      reloadRfis()
    } catch (err) {
      alert('Submission failed: ' + err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div>
      <TitleBlock
        eyebrow="Agent A5 — RAG over Specs, Submittals, Minutes & Change Orders"
        title="Project Knowledge & RFI Intelligence Agent"
        meta={[['CORPUS', 'Specs · Submittals · Minutes · Change Orders'], ['RFIs LOGGED', rfis?.length ?? '—']]}
      />

      <h2 className="section-title">Ask the Project Knowledge Base</h2>
      <form className="panel" onSubmit={handleAsk}>
        <div className="field">
          <label>Question</label>
          <textarea
            required
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g. Does the generator fuel tank meet the 72-hour runtime requirement?"
          />
        </div>
        <div className="grid grid-3" style={{ alignItems: 'end' }}>
          <div className="field" style={{ marginBottom: 0 }}>
            <label>Discipline</label>
            <select value={discipline} onChange={(e) => setDiscipline(e.target.value)}>
              {DISCIPLINES.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <button className="btn" type="submit" disabled={asking}>{asking ? 'Retrieving…' : 'Ask Agent'}</button>
        </div>
      </form>

      {result && (
        <div className="panel" style={{ marginTop: 14 }}>
          <div className="explanation-box" style={{ marginTop: 0 }}>
            <span className="src">{result.answer_source === 'llm' ? 'AI-Synthesized Answer' : 'Retrieval-Based Answer'}</span>
            {result.answer}
          </div>

          {result.cited_documents.length > 0 && (
            <div style={{ marginTop: 16 }}>
              <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--text-faint)', marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                Cited Documents
              </div>
              <div className="card-list">
                {result.cited_documents.map((d) => (
                  <div key={d.doc_code} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13 }}>
                    <span><span className="mono strong">{d.doc_code}</span> — {d.title}</span>
                    <span className="text-faint">{Math.round(d.relevance * 100)}% match</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.similar_past_rfis.length > 0 && (
            <div style={{ marginTop: 16 }}>
              <div style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.06em', color: 'var(--text-faint)', marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                Similar Past RFIs (rework prevention)
              </div>
              <div className="card-list">
                {result.similar_past_rfis.map((r) => (
                  <div key={r.rfi_number} style={{ borderLeft: '2px solid var(--good-dim)', paddingLeft: 10 }}>
                    <div style={{ fontSize: 13 }}><span className="mono strong">{r.rfi_number}</span> — {r.subject}</div>
                    <div className="text-muted" style={{ fontSize: 12, marginTop: 2 }}>{r.answer}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div style={{ marginTop: 16 }}>
            <button className="btn secondary" onClick={() => { setSubject(''); setShowFormalForm(true) }}>
              Log as Formal RFI
            </button>
          </div>
        </div>
      )}

      {showFormalForm && (
        <form className="panel" onSubmit={handleFormalSubmit} style={{ marginTop: 14 }}>
          <div className="grid grid-2">
            <div className="field">
              <label>Subject</label>
              <input required value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Short subject line" />
            </div>
            <div className="field">
              <label>Submitted By</label>
              <input required value={submittedBy} onChange={(e) => setSubmittedBy(e.target.value)} placeholder="Name (role)" />
            </div>
          </div>
          <button className="btn" type="submit" disabled={submitting}>{submitting ? 'Filing…' : 'File RFI'}</button>
        </form>
      )}

      <h2 className="section-title">RFI Log</h2>
      <div className="panel" style={{ padding: 0 }}>
        {rLoading ? (
          <div className="loading" style={{ padding: 18 }}>LOADING…</div>
        ) : !rfis || rfis.length === 0 ? (
          <div className="empty-state">No RFIs logged yet.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>RFI #</th>
                <th>Subject</th>
                <th>Discipline</th>
                <th>Status</th>
                <th>Filed</th>
              </tr>
            </thead>
            <tbody>
              {rfis.map((r) => (
                <tr key={r.rfi_number}>
                  <td className="mono strong">{r.rfi_number}</td>
                  <td>{r.subject}<div className="text-muted" style={{ fontSize: 12, marginTop: 2 }}>{r.question}</div></td>
                  <td className="text-muted" style={{ fontSize: 12.5 }}>{r.discipline}</td>
                  <td><Badge status={r.status} /></td>
                  <td className="mono">{new Date(r.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
