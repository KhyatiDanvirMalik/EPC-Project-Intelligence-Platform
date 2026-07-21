export default function Badge({ status, children }) {
  const cls = (status || '').toString().toLowerCase().replace(/\s+/g, '_')
  return <span className={`badge ${cls}`}>{children || status}</span>
}
