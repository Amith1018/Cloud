import api from "./api";

export const notificationService = {
  async listNotifications(params = {}) {
    const res = await api.get("/notifications", { params });
    return res.data;
  },
  async markRead(id) {
    const res = await api.put(`/notifications/${id}/read`);
    return res.data;
  },
  async markAllRead() {
    const res = await api.put("/notifications/read-all");
    return res.data;
  },
};
