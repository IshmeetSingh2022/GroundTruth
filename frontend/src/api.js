import axios from "axios";

const BASE = "http://localhost:8000";

export const api = {
  postResearch: (question) =>
    axios.post(`${BASE}/research`, { question }),

  getReports: () =>
    axios.get(`${BASE}/reports`),

  getReport: (id) =>
    axios.get(`${BASE}/reports/${id}`),

  getEvals: () =>
    axios.get(`${BASE}/evals`),
};

export const streamResearch = (question, onEvent) => {
  return new Promise(async (resolve, reject) => {
    try {
      const res = await fetch(`${BASE}/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split("\n");

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            try {
              const event = JSON.parse(line.slice(6));
              onEvent(event);
              if (event.type === "done") resolve(event);
              if (event.type === "error") reject(event);
            } catch {}
          }
        }
      }
    } catch (err) {
      reject(err);
    }
  });
};