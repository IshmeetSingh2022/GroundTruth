import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";

export default function HistoryPage() {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.getReports()
      .then((res) => setReports(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-gray-400">Loading...</p>;
  if (reports.length === 0) return <p className="text-gray-400">No reports yet — run a research first!</p>;

  return (
    <div className="max-w-3xl mx-auto">
      <h1 className="text-3xl font-bold text-white mb-8">History</h1>
      <div className="space-y-4">
        {reports.map((r) => (
          <div
            key={r.id}
            onClick={() => navigate(`/report/${r.id}`)}
            className="bg-gray-900 border border-gray-800 rounded-lg p-5 cursor-pointer hover:border-indigo-500 transition-colors"
          >
            <p className="text-white font-medium mb-3">{r.question}</p>
            <div className="flex gap-4 text-sm text-gray-400">
              <span>Confidence: <span className="text-indigo-400">{(r.confidence * 100).toFixed(0)}%</span></span>
              <span>Duration: <span className="text-indigo-400">{r.duration_seconds}s</span></span>
              <span>Revisions: <span className="text-indigo-400">{r.revision_count}</span></span>
              <span>Notes: <span className="text-indigo-400">{r.notes_count}</span></span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}