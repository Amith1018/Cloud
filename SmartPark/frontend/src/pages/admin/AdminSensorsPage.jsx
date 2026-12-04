import { useCallback, useEffect, useState } from "react";
import { Plus, Radio, WifiOff } from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatCard from "../../components/common/StatCard";
import StatusBadge from "../../components/common/StatusBadge";
import Button from "../../components/common/Button";
import Modal from "../../components/common/Modal";
import { usePolling } from "../../hooks/usePolling";
import { sensorService } from "../../services/sensorService";
import { parkingService } from "../../services/parkingService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatDateTime, formatRelativeTime } from "../../utils/formatters";

export default function AdminSensorsPage() {
  const { addToast } = useToast();
  const [regOpen, setRegOpen] = useState(false);
  const [createdKeyInfo, setCreatedKeyInfo] = useState(null);
  const [historyModal, setHistoryModal] = useState(null);
  const [areas, setAreas] = useState([]);
  const [areaSlots, setAreaSlots] = useState([]);
  const [form, setForm] = useState({
    sensor_id: "",
    parking_area_id: "",
    slot_id: "",
    hardware_model: "SmartPark-Ultrasonic-v2",
  });

  const fetcher = useCallback(() => sensorService.getSensorsStatus(), []);
  const { data, loading, refreshNow } = usePolling(fetcher, 5000);

  const summary = data?.data?.summary || {};
  const sensors = data?.data?.sensors || [];

  useEffect(() => {
    parkingService.getAreas().then((res) => setAreas(res.data?.areas || [])).catch(() => {});
  }, []);

  const handleAreaChange = async (areaId) => {
    setForm((f) => ({ ...f, parking_area_id: areaId, slot_id: "" }));
    if (!areaId) {
      setAreaSlots([]);
      return;
    }
    try {
      const res = await parkingService.getAreaSlots(areaId);
      setAreaSlots((res.data?.slots || []).filter((s) => !s.sensor_id));
    } catch {
      setAreaSlots([]);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    try {
      const res = await sensorService.registerSensor({
        sensor_id: form.sensor_id,
        parking_area_id: form.parking_area_id ? Number(form.parking_area_id) : undefined,
        slot_id: form.slot_id ? Number(form.slot_id) : undefined,
        hardware_model: form.hardware_model,
      });
      setCreatedKeyInfo({
        sensor_id: res.data?.sensor?.sensor_id,
        api_key: res.data?.api_key,
      });
      setRegOpen(false);
      setForm({ sensor_id: "", parking_area_id: "", slot_id: "", hardware_model: "SmartPark-Ultrasonic-v2" });
      refreshNow();
    } catch (err) {
      addToast(extractErrorMessage(err, "Sensor registration failed."), "error");
    }
  };

  const openHistory = async (sensor) => {
    try {
      const res = await sensorService.getSensorHistory(sensor.sensor_id);
      setHistoryModal({ sensor, events: res.data?.events || [] });
    } catch {
      addToast("Unable to load sensor events.", "error");
    }
  };

  return (
    <DashboardLayout
      title="Sensor Fleet & Event Telemetry"
      subtitle="Register occupancy sensors, assign slots, and monitor duplicate/offline metrics."
      actions={
        <Button onClick={() => setRegOpen(true)}>
          <Plus className="h-4 w-4" /> Register Sensor
        </Button>
      }
    >
      <div className="mb-6 grid gap-4 sm:grid-cols-4">
        <StatCard title="Total Sensors" value={summary.total ?? 0} icon={Radio} accent="blue" />
        <StatCard title="Online" value={summary.online ?? 0} icon={Radio} accent="green" />
        <StatCard
          title="Offline / Error"
          value={(summary.offline ?? 0) + (summary.error ?? 0)}
          icon={WifiOff}
          accent="red"
        />
        <StatCard
          title="Rejected / Dupes"
          value={`${summary.total_errors ?? 0} / ${summary.total_duplicates ?? 0}`}
          icon={Radio}
          accent="amber"
        />
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <p className="py-8 text-center text-sm text-slate-500">Loading sensors...</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                  <th className="py-3 pr-4">Sensor ID</th>
                  <th className="py-3 pr-4">Parking Area</th>
                  <th className="py-3 pr-4">Assigned Slot</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3 pr-4">Last Heartbeat</th>
                  <th className="py-3 pr-4">Errors / Dupes</th>
                  <th className="py-3 text-right">History</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {sensors.map((s) => (
                  <tr key={s.id}>
                    <td className="py-3 pr-4 font-mono font-semibold">{s.sensor_id}</td>
                    <td className="py-3 pr-4">{s.parking_area_name || "Unassigned"}</td>
                    <td className="py-3 pr-4">{s.slot_code || "—"}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={s.status} />
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-500">
                      {formatRelativeTime(s.last_heartbeat_at)}
                    </td>
                    <td className="py-3 pr-4 text-xs">
                      {s.error_count} err / {s.duplicate_count} dup
                    </td>
                    <td className="py-3 text-right">
                      <Button size="sm" variant="outline" onClick={() => openHistory(s)}>
                        Event Log
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Register Modal */}
      <Modal isOpen={regOpen} onClose={() => setRegOpen(false)} title="Register New Sensor">
        <form onSubmit={handleRegister} className="space-y-3">
          <input
            type="text"
            required
            placeholder="Sensor ID (e.g. SENSOR_031)"
            value={form.sensor_id}
            onChange={(e) => setForm({ ...form, sensor_id: e.target.value.toUpperCase() })}
            className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <select
            value={form.parking_area_id}
            onChange={(e) => handleAreaChange(e.target.value)}
            className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          >
            <option value="">Select Parking Area (Optional)</option>
            {areas.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} ({a.code})
              </option>
            ))}
          </select>
          <select
            value={form.slot_id}
            onChange={(e) => setForm({ ...form, slot_id: e.target.value })}
            disabled={!areaSlots.length}
            className="w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          >
            <option value="">Select Unassigned Slot</option>
            {areaSlots.map((sl) => (
              <option key={sl.id} value={sl.id}>
                {sl.slot_code} ({sl.floor_level})
              </option>
            ))}
          </select>
          <Button type="submit" className="w-full">
            Register & Generate API Key
          </Button>
        </form>
      </Modal>

      {/* One-time API Key Display */}
      <Modal
        isOpen={Boolean(createdKeyInfo)}
        onClose={() => setCreatedKeyInfo(null)}
        title="Sensor Provisioned"
      >
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Copy the sensor API key below now. For security, it is stored hashed and cannot be viewed again.
        </p>
        <div className="mt-4 rounded-xl bg-slate-900 p-4 font-mono text-xs text-emerald-300 break-all">
          <div>Sensor: {createdKeyInfo?.sensor_id}</div>
          <div className="mt-1">X-Sensor-Key: {createdKeyInfo?.api_key}</div>
        </div>
      </Modal>

      {/* Event History */}
      <Modal
        isOpen={Boolean(historyModal)}
        onClose={() => setHistoryModal(null)}
        title={`Events: ${historyModal?.sensor?.sensor_id || ""}`}
        maxWidth="max-w-2xl"
      >
        <div className="space-y-2">
          {(historyModal?.events || []).length === 0 ? (
            <p className="text-sm text-slate-500">No events logged for this sensor yet.</p>
          ) : (
            historyModal.events.map((e) => (
              <div
                key={e.id}
                className="flex items-center justify-between rounded-xl border border-slate-200 px-3.5 py-2 text-xs dark:border-slate-800"
              >
                <div>
                  <span className="font-mono font-semibold">{e.event_id}</span> &rarr;{" "}
                  <span className="capitalize">{e.reported_status}</span>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={e.processing_status} />
                  <span className="text-slate-400">{formatDateTime(e.event_timestamp)}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </Modal>
    </DashboardLayout>
  );
}
