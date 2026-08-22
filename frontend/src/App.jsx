import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Navbar from "./components/Navbar";
import ResearchPage from "./pages/ResearchPage";
import HistoryPage from "./pages/HistoryPage";
import ReportPage from "./pages/ReportPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import { getToken } from "./api";

function ProtectedRoute({ children }) {
  return getToken() ? children : <Navigate to="/login" />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
     
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        
        <Route path="/" element={
          <ProtectedRoute>
            <Navbar />
            <main className="min-h-screen bg-gray-950 text-gray-100 p-8">
              <ResearchPage />
            </main>
          </ProtectedRoute>
        } />
        <Route path="/history" element={
          <ProtectedRoute>
            <Navbar />
            <main className="min-h-screen bg-gray-950 text-gray-100 p-8">
              <HistoryPage />
            </main>
          </ProtectedRoute>
        } />
        <Route path="/report/:id" element={
          <ProtectedRoute>
            <Navbar />
            <main className="min-h-screen bg-gray-950 text-gray-100 p-8">
              <ReportPage />
            </main>
          </ProtectedRoute>
        } />
      </Routes>
    </BrowserRouter>
  );
}