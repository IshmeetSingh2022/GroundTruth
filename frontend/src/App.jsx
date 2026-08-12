import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import ResearchPage from "./pages/ResearchPage";
import HistoryPage from "./pages/HistoryPage";
import ReportPage from "./pages/ReportPage";

import Navbar from "./components/Navbar";

export default function App() {
  return (
    <BrowserRouter>
      <Navbar />          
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