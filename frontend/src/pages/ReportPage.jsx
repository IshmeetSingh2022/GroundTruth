import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "../api";
import ReactMarkdown from "react-markdown";
export default function ReportPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getReport(id)
      .then((res) => setReport(res.data))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <p className="text-gray-400">Loading...</p>;
  if (!report) return <p className="text-gray-400">Report not found!</p>;

  return (
    <div className="max-w-3xl mx-auto">
      <button
        onClick={() => navigate("/history")}
        className="text-gray-400 hover:text-white mb-6 flex items-center gap-2"
      >
        ← Back to History
      </button>

      <h1 className="text-2xl font-bold text-white mb-2">{report.question}</h1>

      <div className="flex gap-4 text-sm text-gray-400 mb-8">
        <span>Confidence: <span className={`font-semibold ${
  report.confidence >= 0.8 ? "text-green-400" :
  report.confidence >= 0.6 ? "text-yellow-400" :
  "text-red-400"
}`}>{(report.confidence * 100).toFixed(0)}%</span></span>
        <span>Duration: <span className="text-indigo-400">{report.duration_seconds}s</span></span>
        <span>Revisions: <span className="text-indigo-400">{report.revision_count}</span></span>
        <span>Notes: <span className="text-indigo-400">{report.notes_count}</span></span>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-6">
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">Report</h2>
        <div className="prose prose-invert max-w-none">
  <ReactMarkdown>{report.draft}</ReactMarkdown>
</div>
      </div>

      {report.sources?.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            Sources ({report.sources.length})
          </h2>
          <div className="space-y-2">
            {report.sources.map((s, i) => (
              <div key={i} className="flex items-center justify-between">
                <a
                  href={s.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-indigo-400 hover:text-indigo-300 text-sm truncate max-w-md"
                >
                  {s.url}
                </a>
                <span className="text-xs text-gray-500 ml-2">
                  quality: {s.quality?.toFixed(2)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {report.events?.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-6">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            Agent Trace ({report.events.length} events)
          </h2>
          <div className="space-y-1 font-mono text-sm max-h-64 overflow-y-auto">
            {report.events.map((e, i) => (
              <div key={i} className="text-green-400">
                <span className="text-gray-600 mr-2">›</span>
                {e.message}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}