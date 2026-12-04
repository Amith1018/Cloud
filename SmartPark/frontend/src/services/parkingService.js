import api from "./api";

export const parkingService = {
  async getAreas(params = {}) {
    const res = await api.get("/parking/areas", { params });
    return res.data;
  },
  async getAreaDetail(areaId) {
    const res = await api.get(`/parking/areas/${areaId}`);
    return res.data;
  },
  async createArea(payload) {
    const res = await api.post("/parking/areas", payload);
    return res.data;
  },
  async updateArea(areaId, payload) {
    const res = await api.put(`/parking/areas/${areaId}`, payload);
    return res.data;
  },
  async deleteArea(areaId) {
    const res = await api.delete(`/parking/areas/${areaId}`);
    return res.data;
  },
  async getAvailability(areaId = null) {
    const res = await api.get("/parking/availability", {
      params: areaId ? { area_id: areaId } : {},
    });
    return res.data;
  },
  async getAreaSlots(areaId, status = null) {
    const res = await api.get(`/parking/areas/${areaId}/slots`, {
      params: status ? { status } : {},
    });
    return res.data;
  },
  async addSlot(areaId, payload) {
    const res = await api.post(`/parking/areas/${areaId}/slots`, payload);
    return res.data;
  },
  async updateSlot(slotId, payload) {
    const res = await api.put(`/parking/slots/${slotId}`, payload);
    return res.data;
  },
  async deleteSlot(slotId) {
    const res = await api.delete(`/parking/slots/${slotId}`);
    return res.data;
  },
};
