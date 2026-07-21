import { Routes, Route } from 'react-router-dom'
import Sidebar from './components/Sidebar.jsx'
import Dashboard from './pages/Dashboard.jsx'
import SpecCompliance from './pages/SpecCompliance.jsx'
import ScheduleRisk from './pages/ScheduleRisk.jsx'
import SupplyChain from './pages/SupplyChain.jsx'
import Commissioning from './pages/Commissioning.jsx'
import RFIIntelligence from './pages/RFIIntelligence.jsx'

export default function App() {
  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/spec-compliance" element={<SpecCompliance />} />
          <Route path="/schedule-risk" element={<ScheduleRisk />} />
          <Route path="/supply-chain" element={<SupplyChain />} />
          <Route path="/commissioning" element={<Commissioning />} />
          <Route path="/rfi" element={<RFIIntelligence />} />
        </Routes>
      </main>
    </div>
  )
}
