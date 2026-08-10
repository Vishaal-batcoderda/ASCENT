import axios from "axios";

const api = axios.create({
    baseURL: "http://127.0.0.1:8000",
});

export const saveReport = async (report) => {
    return api.post("/reports", report);
};

export const getReports = async () => {
    return api.get("/reports");
};

export const getReport = async (id) => {
    return api.get(`/reports/${id}`);
};

export default api;