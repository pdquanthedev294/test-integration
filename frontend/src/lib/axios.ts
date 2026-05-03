import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.MODE === "development" ? "http://localhost:8000" : "/api/dashboard",
  timeout: 10000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
    apikey: "noah-secret-key",
  },
});


export default api;