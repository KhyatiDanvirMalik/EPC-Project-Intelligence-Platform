export default function StatCard({ label, value, unit, sub, tone }) {
  return (
    <div className={`kpi-card${tone ? ' ' + tone : ''}`}>
      <div className="label">{label}</div>
      <div className="value">
        {value}
        {unit && <span className="unit">{unit}</span>}
      </div>
      {sub && <div className="sub">{sub}</div>}
    </div>
  )
}
