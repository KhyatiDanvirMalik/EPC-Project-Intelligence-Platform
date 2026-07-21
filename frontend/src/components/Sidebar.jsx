import { NavLink } from 'react-router-dom'
import { LayoutGrid, ShieldCheck, GanttChartSquare, Truck, ClipboardCheck, MessagesSquare } from 'lucide-react'

const NAV_ITEMS = [
  { to: '/', label: 'Executive Dashboard', code: '00', icon: LayoutGrid, end: true },
  { to: '/spec-compliance', label: 'Spec & Quality Compliance', code: 'A1', icon: ShieldCheck },
  { to: '/schedule-risk', label: 'Schedule Risk Engine', code: 'A2', icon: GanttChartSquare },
  { to: '/supply-chain', label: 'Supply Chain Visibility', code: 'A3', icon: Truck },
  { to: '/commissioning', label: 'Commissioning QA Copilot', code: 'A4', icon: ClipboardCheck },
  { to: '/rfi', label: 'RFI Intelligence', code: 'A5', icon: MessagesSquare },
]

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="mark">EPC-INTEL // REV 1.0</div>
        <div className="name">Data Centre Project<br />Intelligence Platform</div>
      </div>
      <nav className="nav-group">
        {NAV_ITEMS.map(({ to, label, code, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          >
            <Icon />
            <span>{label}</span>
            <span className="wbs">{code}</span>
          </NavLink>
        ))}
      </nav>
      <div style={{ marginTop: 'auto', padding: '16px 20px 0' }}>
        <div className="divider" />
        <div className="mono" style={{ fontSize: 10, lineHeight: 1.6 }}>
          PROJECT: HYPERSCALE DC-01<br />
          SITE: MAHARASHTRA, IN<br />
          TIER TARGET: III / 2N-1
        </div>
      </div>
    </aside>
  )
}
