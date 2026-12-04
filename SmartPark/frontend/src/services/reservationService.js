import api from "./api";

export const reservationService = {
  async createReservation(payload) {
    const res = await api.post("/reservations", payload);
    return res.data;
  },
  async listReservations(params = {}) {
    const res = await api.get("/reservations", { params });
    return res.data;
  },
  async getReservation(id) {
    const res = await api.get(`/reservations/${id}`);
    return res.data;
  },
  async cancelReservation(id, reason = "") {
    const res = await api.post(`/reservations/${id}/cancel`, { reason });
    return res.data;
  },
  async checkInReservation(id) {
    const res = await api.post(`/reservations/${id}/check-in`);
    return res.data;
  },
  async completeReservation(id) {
    const res = await api.post(`/reservations/${id}/complete`);
    return res.data;
  },
  async getHistory() {
    const res = await api.get("/reservations/history");
    return res.data;
  },
};
