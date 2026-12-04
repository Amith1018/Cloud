import { useCallback, useState } from "react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatusBadge from "../../components/common/StatusBadge";
import Button from "../../components/common/Button";
import Modal from "../../components/common/Modal";
import ErrorState from "../../components/common/ErrorState";
import { usePolling } from "../../hooks/usePolling";
import { sensorService } from "../../services/sensorService";
import { formatRelativeTime, formatDateTime } from "../../utils/formatters";

export default function OperatorSensorsPage() {
  const [historyModal, setHistoryModal] = useState(null);
  const fetcher = useCallback(() => sensorService.getSensorsStatus(), []);
  const { data, loading, error, refreshNow } = usePolling(fetcher, 5000);

  const sensors = data?.data?.sensors || [];

  const openHistory = async (sensor) => {
    try {
      const res = await sensorService.getSensorHistory(sensor.sensor_id);
      setHistoryModal({ sensor, events: res.data?.events || [] });
    } catch {
      setHistoryModal({ sensor, events: [] });
    }
  };

  return (
    <DashboardLayout
      title="Sensor Health & Alerts"
      subtitle="Monitor hardware heartbeats, error counts, and slot telemetry in your assigned areas."
    >
      {error ? (
        <ErrorState message={error} onRetry={refreshNow} />
      ) : (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          {loading ? (
            <p className="py-8 text-center text-sm text-slate-500">Loading sensor telemetry...</p>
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
                          Events
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      <Modal
        isOpen={Boolean(historyModal)}
        onClose={() => setHistoryModal(null)}
        title={`Event History: ${historyModal?.sensor?.sensor_id || ""}`}
        maxWidth="max-w-2xl"
      >
        {historyModal && (
          <div className="space-y-2">
            {historyModal.events.length === 0 ? (
              <p className="text-sm text-slate-500">No events recorded yet.</p>
            ) : (
              historyModal.events.map((e) => (
                <div
                  key={e.id}
                  className="flex items-center justify-between rounded-xl border border-slate-200 px-3.5 py-2.5 text-xs dark:border-slate-800"
                >
                  <div>
                    <span className="font-mono font-semibold">{e.event_id}</span>
                    <span className="ml-2 capitalize text-slate-600 dark:text-slate-300">
                      &rarr; {e.reported_status}
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <StatusBadge status={e.processing_status} />
                    <span className="text-slate-400">{formatDateTime(e.event_timestamp)}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </Modal>
    </DashboardLayout>
  );
}
