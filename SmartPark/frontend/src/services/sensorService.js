import api from "./api";

export const sensorService = {
  async listSensors(params = {}) {
    const res = await api.get("/sensors", { params });
    return res.data;
  },
  async getSensorsStatus() {
    const res = await api.get("/sensors/status");
    return res.data;
  },
  async getSensorHistory(sensorIdent, limit = 50) {
    const res = await api.get(`/sensors/${sensorIdent}/history`, { params: { limit } });
    return res.data;
  },
  async registerSensor(payload) {
    const res = await api.post("/sensors/register", payload);
    return res.data;
  },
  async updateSensor(sensorDbId, payload) {
    const res = await api.put(`/sensors/${sensorDbId}`, payload);
    return res.data;
  },
  async getOccupancyAnalytics(params = {}) {
    const res = await api.get("/analytics/occupancy", { params });
    return res.data;
  },
  async getPeakHoursAnalytics(params = {}) {
    const res = await api.get("/analytics/peak-hours", { params });
    return res.data;
  },
  async getParkingUsageAnalytics() {
    const res = await api.get("/analytics/parking-usage");
    return res.data;
  },
  async exportCsvReport() {
    const res = await api.get("/analytics/export", { responseType: "blob" });
    return res.data;
  },
  async getAdminDashboard() {
    const res = await api.get("/dashboard/admin");
    return res.data;
  },
  async getDriverDashboard() {
    const res = await api.get("/dashboard/driver");
    return res.data;
  },
  async getOperatorDashboard() {
    const res = await api.get("/dashboard/operator");
    return res.data;
  },
  async getSystemSettings() {
    const res = await api.get("/dashboard/settings");
    return res.data;
  },
  async updateSystemSettings(payload) {
    const res = await api.put("/dashboard/settings", payload);
    return res.data;
  },
  async getHealth() {
    const res = await api.get("/health");
    return res.data;
  },
};
