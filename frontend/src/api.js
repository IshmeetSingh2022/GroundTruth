import axios from "axios";

const BASE = "https://groundtruth-api-m30t.onrender.com";


export const getToken = () => localStorage.getItem("token");
export const setToken = (token) => localStorage.setItem("token", token);
export const removeToken = () => localStorage.removeItem("token");


const client = axios.create({ baseURL: BASE });

client.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
 
export const authApi = {
  register: (email, username, password) =>
    client.post("/auth/register", { email, username, password }),

  login: (email, password) =>
    client.post("/auth/login", 
      new URLSearchParams({ username: email, password }),
      { headers: { "Content-Type": "application/x-www-form-urlencoded" }}
    ),
};


export const api = {
  getReports: () => client.get("/reports"),
  getReport: (id) => client.get(`/reports/${id}`),
  getEvals: () => client.get("/evals"),
};

export const streamResearch = (question, onEvent) => {
  return new Promise(async (resolve, reject) => {
    try {
      const res = await fetch(`${BASE}/research`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${getToken()}`,
        },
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