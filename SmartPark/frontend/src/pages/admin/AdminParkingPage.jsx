import { useCallback, useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import Button from "../../components/common/Button";
import Modal from "../../components/common/Modal";
import SlotGridMap from "../../components/parking/SlotGridMap";
import { parkingService } from "../../services/parkingService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatCurrency } from "../../utils/formatters";

export default function AdminParkingPage() {
  const { addToast } = useToast();
  const [areas, setAreas] = useState([]);
  const [selectedArea, setSelectedArea] = useState(null);
  const [areaModalOpen, setAreaModalOpen] = useState(false);
  const [slotModalOpen, setSlotModalOpen] = useState(false);
  const [areaForm, setAreaForm] = useState({
    code: "",
    name: "",
    address: "",
    city: "Singapore",
    parking_type: "multi_story",
    hourly_rate: "3.00",
    operating_hours: "00:00 - 23:59 (24/7)",
  });
  const [slotForm, setSlotForm] = useState({
    slot_code: "",
    floor_level: "Level 1",
    zone: "Zone A",
    slot_type: "standard",
  });

  const loadAreas = useCallback(async () => {
    try {
      const res = await parkingService.getAreas({ include_inactive: true });
      const list = res.data?.areas || [];
      setAreas(list);
      if (list.length > 0) {
        const targetId = selectedArea?.id || list[0].id;
        const detail = await parkingService.getAreaDetail(targetId);
        setSelectedArea(detail.data?.area || null);
      }
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to load parking areas."), "error");
    }
  }, [addToast, selectedArea?.id]);

  useEffect(() => {
    loadAreas();
  }, [loadAreas]);

  const selectArea = async (id) => {
    try {
      const detail = await parkingService.getAreaDetail(id);
      setSelectedArea(detail.data?.area || null);
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to load area details."), "error");
    }
  };

  const handleCreateArea = async (e) => {
    e.preventDefault();
    try {
      await parkingService.createArea({
        ...areaForm,
        hourly_rate: Number(areaForm.hourly_rate),
      });
      addToast("Parking area created.", "success");
      setAreaModalOpen(false);
      setAreaForm({
        code: "",
        name: "",
        address: "",
        city: "Singapore",
        parking_type: "multi_story",
        hourly_rate: "3.00",
        operating_hours: "00:00 - 23:59 (24/7)",
      });
      loadAreas();
    } catch (err) {
      addToast(extractErrorMessage(err, "Creation failed."), "error");
    }
  };

  const handleDeleteArea = async (area) => {
    try {
      await parkingService.deleteArea(area.id);
      addToast(`Deleted ${area.name}`, "success");
      setSelectedArea(null);
      loadAreas();
    } catch (err) {
      addToast(extractErrorMessage(err, "Cannot delete parking area."), "error");
    }
  };

  const handleCreateSlot = async (e) => {
    e.preventDefault();
    if (!selectedArea) return;
    try {
      await parkingService.addSlot(selectedArea.id, slotForm);
      addToast("Parking slot added.", "success");
      setSlotModalOpen(false);
      setSlotForm({ slot_code: "", floor_level: "Level 1", zone: "Zone A", slot_type: "standard" });
      selectArea(selectedArea.id);
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to add slot."), "error");
    }
  };

  const handleSlotStatusClick = async (slot) => {
    const nextStatus = slot.status === "maintenance" ? "available" : "maintenance";
    try {
      await parkingService.updateSlot(slot.id, { status: nextStatus });
      addToast(`Slot ${slot.slot_code} set to ${nextStatus}.`, "success");
      selectArea(selectedArea.id);
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to update slot."), "error");
    }
  };

  return (
    <DashboardLayout
      title="Parking Areas & Slots"
      subtitle="Manage municipal parking hubs, pricing, capacity, and slot maintenance."
      actions={
        <Button onClick={() => setAreaModalOpen(true)}>
          <Plus className="h-4 w-4" /> New Parking Area
        </Button>
      }
    >
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Areas List */}
        <div className="space-y-3">
          {areas.map((a) => (
            <div
              key={a.id}
              onClick={() => selectArea(a.id)}
              className={`cursor-pointer rounded-2xl border p-4 transition-all ${
                selectedArea?.id === a.id
                  ? "border-blue-600 bg-blue-50/50 dark:border-blue-500 dark:bg-blue-950/30"
                  : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900"
              }`}
            >
              <div className="flex items-start justify-between">
                <div>
                  <span className="text-xs font-bold text-blue-600">{a.code}</span>
                  <h3 className="font-bold text-slate-900 dark:text-white">{a.name}</h3>
                  <p className="text-xs text-slate-500">
                    {a.available_slots}/{a.total_slots} open &bull;{" "}
                    {formatCurrency(a.hourly_rate, a.currency)}/hr
                  </p>
                </div>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDeleteArea(a);
                  }}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                  title="Delete Area"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Selected Area Slots */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2 dark:border-slate-800 dark:bg-slate-900">
          {selectedArea ? (
            <div>
              <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                    {selectedArea.name} Slots
                  </h2>
                  <p className="text-xs text-slate-500">
                    Click any slot to toggle between Available and Out of Service (Maintenance).
                  </p>
                </div>
                <Button size="sm" onClick={() => setSlotModalOpen(true)}>
                  <Plus className="h-4 w-4" /> Add Slot
                </Button>
              </div>

              <SlotGridMap
                slots={selectedArea.slots || []}
                allowSelectAny
                onSelectSlot={handleSlotStatusClick}
              />
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-slate-500">
              Select a parking area to manage its slots.
            </p>
          )}
        </div>
      </div>

      {/* New Area Modal */}
      <Modal isOpen={areaModalOpen} onClose={() => setAreaModalOpen(false)} title="Create Parking Area">
        <form onSubmit={handleCreateArea} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              required
              placeholder="Code (e.g. BUG-06)"
              value={areaForm.code}
              onChange={(e) => setAreaForm({ ...areaForm, code: e.target.value.toUpperCase() })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
            <input
              type="number"
              step="0.10"
              required
              placeholder="Hourly Rate"
              value={areaForm.hourly_rate}
              onChange={(e) => setAreaForm({ ...areaForm, hourly_rate: e.target.value })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <input
            type="text"
            required
            placeholder="Parking Area Name"
            value={areaForm.name}
            onChange={(e) => setAreaForm({ ...areaForm, name: e.target.value })}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <input
            type="text"
            required
            placeholder="Street Address"
            value={areaForm.address}
            onChange={(e) => setAreaForm({ ...areaForm, address: e.target.value })}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              required
              placeholder="City"
              value={areaForm.city}
              onChange={(e) => setAreaForm({ ...areaForm, city: e.target.value })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
            <select
              value={areaForm.parking_type}
              onChange={(e) => setAreaForm({ ...areaForm, parking_type: e.target.value })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="multi_story">Multi-Story</option>
              <option value="underground">Underground</option>
              <option value="ev_hub">EV Hub</option>
              <option value="surface">Surface</option>
            </select>
          </div>
          <Button type="submit" className="w-full">
            Create Parking Area
          </Button>
        </form>
      </Modal>

      {/* New Slot Modal */}
      <Modal isOpen={slotModalOpen} onClose={() => setSlotModalOpen(false)} title="Add Parking Slot">
        <form onSubmit={handleCreateSlot} className="space-y-3">
          <input
            type="text"
            required
            placeholder="Slot Code (e.g. SLOT_MBS_07)"
            value={slotForm.slot_code}
            onChange={(e) => setSlotForm({ ...slotForm, slot_code: e.target.value.toUpperCase() })}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              type="text"
              placeholder="Floor Level"
              value={slotForm.floor_level}
              onChange={(e) => setSlotForm({ ...slotForm, floor_level: e.target.value })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
            <select
              value={slotForm.slot_type}
              onChange={(e) => setSlotForm({ ...slotForm, slot_type: e.target.value })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            >
              <option value="standard">Standard</option>
              <option value="ev">EV Charging</option>
              <option value="disabled">Accessible</option>
              <option value="compact">Compact</option>
            </select>
          </div>
          <Button type="submit" className="w-full">
            Add Slot
          </Button>
        </form>
      </Modal>
    </DashboardLayout>
  );
}
