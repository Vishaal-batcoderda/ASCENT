
import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  withCredentials: true,
});

// Authentication

export const loginWithGoogle = async (idToken) => {
  return api.post("/auth/google", {
    id_token: idToken,
  });
};

export const getCurrentUser = async () => {
  return api.get("/auth/me");
};

export const logoutUser = async () => {
  return api.post("/auth/logout");
};

// Reports

export const saveReport = async (report) => {
  return api.post("/reports", report);
};

export const getReports = async () => {
  return api.get("/reports");
};

export const getReport = async (id) => {
  return api.get(`/reports/${id}`);
};

export const deleteReport = async (id) => {
  return api.delete(`/reports/${id}`);
};

export const getReportPdf = async (id) => {
  return api.get(`/reports/${id}/pdf`, {
    responseType: "blob",
  });
};

export default api;
