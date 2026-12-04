import { useCallback, useState } from "react";
import { Activity, AlertTriangle, Car, CheckCircle2, Radio, Wrench } from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatCard from "../../components/common/StatCard";
import StatusBadge from "../../components/common/StatusBadge";
import SlotGridMap from "../../components/parking/SlotGridMap";
import Button from "../../components/common/Button";
import ErrorState from "../../components/common/ErrorState";
import EmptyState from "../../components/common/EmptyState";
import { Skeleton } from "../../components/common/Skeleton";
import { usePolling } from "../../hooks/usePolling";
import { sensorService } from "../../services/sensorService";
import { parkingService } from "../../services/parkingService";
import { reservationService } from "../../services/reservationService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatDateTime } from "../../utils/formatters";

export default function OperatorDashboardPage() {
  const { addToast } = useToast();
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [updatingSlot, setUpdatingSlot] = useState(false);

  const fetcher = useCallback(() => sensorService.getOperatorDashboard(), []);
  const { data, loading, error, lastUpdated, refreshNow } = usePolling(fetcher, 5000);

  const stats = data?.data?.stats || {};
  const areas = data?.data?.areas || [];
  const reservations = data?.data?.active_reservations || [];

  const handleToggleMaintenance = async (slot, targetStatus) => {
    setUpdatingSlot(true);
    try {
      await parkingService.updateSlot(slot.id, { status: targetStatus });
      addToast(`Slot ${slot.slot_code} updated to ${targetStatus}.`, "success");
      setSelectedSlot(null);
      refreshNow();
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to update slot status."), "error");
    } finally {
      setUpdatingSlot(false);
    }
  };

  const handleCheckIn = async (resId) => {
    try {
      await reservationService.checkInReservation(resId);
      addToast("Driver checked in.", "success");
      refreshNow();
    } catch (err) {
      addToast(extractErrorMessage(err, "Check-in failed."), "error");
    }
  };

  const handleComplete = async (resId) => {
    try {
      await reservationService.completeReservation(resId);
      addToast("Parking session completed.", "success");
      refreshNow();
    } catch (err) {
      addToast(extractErrorMessage(err, "Action failed."), "error");
    }
  };

  return (
    <DashboardLayout
      title="Parking Operator Console"
      subtitle={`Monitoring assigned parking zones • Synced ${
        lastUpdated ? lastUpdated.toLocaleTimeString() : "live"
      }`}
    >
      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Skeleton className="h-28 rounded-2xl" />
          <Skeleton className="h-28 rounded-2xl" />
          <Skeleton className="h-28 rounded-2xl" />
          <Skeleton className="h-28 rounded-2xl" />
        </div>
      ) : error ? (
        <ErrorState message={error} onRetry={refreshNow} />
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard title="Assigned Areas" value={stats.assigned_areas ?? 0} icon={Car} accent="blue" />
            <StatCard
              title="Available Slots"
              value={`${stats.available_slots ?? 0} / ${stats.total_slots ?? 0}`}
              icon={CheckCircle2}
              accent="green"
            />
            <StatCard
              title="Online Sensors"
              value={stats.online_sensors ?? 0}
              icon={Radio}
              accent="blue"
            />
            <StatCard
              title="Sensor Alerts"
              value={stats.alert_sensors ?? 0}
              icon={AlertTriangle}
              accent={stats.alert_sensors > 0 ? "red" : "slate"}
            />
          </div>

          {areas.length === 0 ? (
            <EmptyState
              title="No parking areas assigned"
              description="Ask an administrator to assign one or more parking hubs to your operator profile."
            />
          ) : (
            areas.map((area) => (
              <div
                key={area.id}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                      {area.name} ({area.code})
                    </h2>
                    <p className="text-xs text-slate-500">
                      Available: {area.available_slots} &bull; Occupied: {area.occupied_slots} &bull;
                      Reserved: {area.reserved_slots} &bull; Maintenance: {area.maintenance_slots}
                    </p>
                  </div>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                    <Activity className="h-3.5 w-3.5" /> Live 5s Sync
                  </span>
                </div>

                <p className="mb-3 text-xs text-slate-500">
                  Click any slot below to switch maintenance or manual availability status.
                </p>

                <SlotGridMap
                  slots={area.slots || []}
                  allowSelectAny
                  selectedSlotId={selectedSlot?.id}
                  onSelectSlot={(s) => setSelectedSlot(s)}
                />

                {selectedSlot && selectedSlot.parking_area_id === area.id && (
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 dark:border-blue-900 dark:bg-blue-950/30">
                    <div className="text-sm">
                      Selected <strong>{selectedSlot.slot_code}</strong> (currently{" "}
                      <span className="capitalize">{selectedSlot.status}</span>)
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        size="sm"
                        variant="success"
                        loading={updatingSlot}
                        onClick={() => handleToggleMaintenance(selectedSlot, "available")}
                      >
                        Mark Available
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        loading={updatingSlot}
                        onClick={() => handleToggleMaintenance(selectedSlot, "maintenance")}
                      >
                        <Wrench className="h-3.5 w-3.5" /> Set Maintenance
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            ))
          )}

          {/* Active Reservations in Assigned Areas */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="mb-4 text-lg font-bold text-slate-900 dark:text-white">
              Active & Upcoming Reservations
            </h2>
            {reservations.length === 0 ? (
              <p className="text-sm text-slate-500">No active reservations in assigned areas.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                      <th className="py-2.5 pr-4">Code</th>
                      <th className="py-2.5 pr-4">Driver</th>
                      <th className="py-2.5 pr-4">Slot</th>
                      <th className="py-2.5 pr-4">Vehicle</th>
                      <th className="py-2.5 pr-4">Aadhaar (Masked)</th>
                      <th className="py-2.5 pr-4">Window</th>
                      <th className="py-2.5 pr-4">Status</th>
                      <th className="py-2.5 text-right">Gate Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {reservations.map((r) => (
                      <tr key={r.id}>
                        <td className="py-3 pr-4 font-semibold">{r.reservation_code}</td>
                        <td className="py-3 pr-4">{r.user_name}</td>
                        <td className="py-3 pr-4">{r.slot_code}</td>
                        <td className="py-3 pr-4 font-mono text-xs">{r.vehicle_number}</td>
                        <td className="py-3 pr-4 font-mono text-xs text-slate-600 dark:text-slate-300">
                          {r.aadhaar_masked || "—"}
                        </td>
                        <td className="py-3 pr-4 text-xs text-slate-500">
                          {formatDateTime(r.start_time)}
                        </td>
                        <td className="py-3 pr-4">
                          <StatusBadge status={r.status} />
                        </td>
                        <td className="py-3 text-right">
                          {r.status === "confirmed" && (
                            <Button size="sm" onClick={() => handleCheckIn(r.id)}>
                              Check In
                            </Button>
                          )}
                          {r.status === "active" && (
                            <Button size="sm" variant="success" onClick={() => handleComplete(r.id)}>
                              Complete
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
