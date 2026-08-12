import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { streamResearch } from "../api";

export default function ResearchPage() {
  const [question, setQuestion] = useState("");
  const [logs, setLogs] = useState([]);
  const [status, setStatus] = useState("idle");
  const navigate = useNavigate();

  const handleSubmit = async () => {
    if (!question.trim()) return;
    setLogs([]);
    setStatus("running");

    try {
      const result = await streamResearch(question, (event) => {
        if (event.type === "log") {
          setLogs((prev) => [...prev, event.message]);
        }
      });
      setStatus("done");
      navigate(`/report/${result.report_id}`);
    } catch (err) {
      setStatus("error");
      setLogs((prev) => [...prev, "❌ Error: " + err.message]);
    }
  };

  return (
    <div className="max-w-3xl mx-auto">
      <h1 className="text-3xl font-bold text-white mb-2">Research Agent</h1>
      <p className="text-gray-400 mb-8">Ask anything — the agent will research, write, and critique.</p>

      {/* Input */}
      <div className="flex gap-3 mb-8">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
          placeholder="What is LangGraph?"
          disabled={status === "running"}
          className="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 disabled:opacity-50"
        />
        <button
          onClick={handleSubmit}
          disabled={status === "running" || !question.trim()}
          className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-6 py-3 rounded-lg font-semibold transition-colors"
        >
          {status === "running" ? "Running..." : "Research"}
        </button>
      </div>

      
      {logs.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h2 className="text-sm font-semibold text-gray-400 mb-3 uppercase tracking-wider">
            Agent Trace
          </h2>
          <div className="space-y-1 font-mono text-sm">
            {logs.map((log, i) => (
              <div key={i} className="text-green-400">
                <span className="text-gray-600 mr-2">›</span>
                {log}
              </div>
            ))}
            {status === "running" && (
              <div className="text-indigo-400 animate-pulse">● thinking...</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}