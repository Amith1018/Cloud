import api from "./api";

export const authService = {
  async register(payload) {
    const res = await api.post("/auth/register", payload);
    return res.data;
  },
  async verifyEmail(payload) {
    const res = await api.post("/auth/verify-email", payload);
    return res.data;
  },
  async resendOtp(payload) {
    const res = await api.post("/auth/resend-otp", payload);
    return res.data;
  },
  async login(payload) {
    const res = await api.post("/auth/login", payload);
    return res.data;
  },
  async logout() {
    const res = await api.post("/auth/logout");
    return res.data;
  },
  async me() {
    const res = await api.get("/auth/me");
    return res.data;
  },
  async forgotPassword(email) {
    const res = await api.post("/auth/forgot-password", { email });
    return res.data;
  },
  async resetPassword(payload) {
    const res = await api.post("/auth/reset-password", payload);
    return res.data;
  },
  async getProfile() {
    const res = await api.get("/users/profile");
    return res.data;
  },
  async updateProfile(payload) {
    const res = await api.put("/users/profile", payload);
    return res.data;
  },
  async changePassword(payload) {
    const res = await api.put("/users/change-password", payload);
    return res.data;
  },
  async listUsers(params = {}) {
    const res = await api.get("/users", { params });
    return res.data;
  },
  async createUser(payload) {
    const res = await api.post("/users", payload);
    return res.data;
  },
  async updateUserStatus(userId, is_active) {
    const res = await api.put(`/users/${userId}/status`, { is_active });
    return res.data;
  },
  async updateUserRole(userId, role) {
    const res = await api.put(`/users/${userId}/role`, { role });
    return res.data;
  },
  async assignOperatorAreas(userId, area_ids) {
    const res = await api.put(`/users/${userId}/areas`, { area_ids });
    return res.data;
  },
};
