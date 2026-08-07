import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import ResearchPage from "./pages/ResearchPage";
import HistoryPage from "./pages/HistoryPage";
import ReportPage from "./pages/ReportPage";

export default function App() {
  return (
    <BrowserRouter>
      <nav className="flex items-center justify-between px-8 py-4 bg-gray-950 border-b border-gray-800">
        <span className="text-white font-bold text-lg">🔬 GroundTruth</span>
        <div className="flex gap-6">
          <NavLink to="/" end className={({ isActive }) =>
            isActive ? "text-indigo-400 font-semibold" : "text-gray-400 hover:text-white"
          }>Research</NavLink>
          <NavLink to="/history" className={({ isActive }) =>
            isActive ? "text-indigo-400 font-semibold" : "text-gray-400 hover:text-white"
          }>History</NavLink>
        </div>
      </nav>

      <main className="min-h-screen bg-gray-950 text-gray-100 p-8">
        <Routes>
          <Route path="/" element={<ResearchPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/report/:id" element={<ReportPage />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}