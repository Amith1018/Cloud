import { useCallback } from "react";
import {
  Activity,
  Building2,
  CalendarCheck,
  Car,
  CheckCircle2,
  Radio,
  Users,
  WifiOff,
} from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatCard from "../../components/common/StatCard";
import StatusBadge from "../../components/common/StatusBadge";
import ErrorState from "../../components/common/ErrorState";
import { Skeleton } from "../../components/common/Skeleton";
import { SlotDistributionChart } from "../../components/charts/OccupancyCharts";
import { usePolling } from "../../hooks/usePolling";
import { sensorService } from "../../services/sensorService";
import { formatRelativeTime } from "../../utils/formatters";

export default function AdminDashboardPage() {
  const fetcher = useCallback(() => sensorService.getAdminDashboard(), []);
  const { data, loading, error, lastUpdated, refreshNow } = usePolling(fetcher, 5000);

  const stats = data?.data?.stats || {};
  const recentEvents = data?.data?.recent_events || [];
  const recentReservations = data?.data?.recent_reservations || [];

  return (
    <DashboardLayout
      title="Admin Command Center"
      subtitle={`System-wide smart parking telemetry • Synced ${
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
          {/* Primary KPI Grid */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard title="Registered Users" value={stats.total_users ?? 0} icon={Users} accent="blue" />
            <StatCard title="Parking Areas" value={stats.total_parking_areas ?? 0} icon={Building2} accent="slate" />
            <StatCard
              title="Available Slots"
              value={`${stats.available_slots ?? 0} / ${stats.total_slots ?? 0}`}
              subtitle={`${stats.occupied_slots ?? 0} occupied • ${stats.reserved_slots ?? 0} reserved`}
              icon={CheckCircle2}
              accent="green"
            />
            <StatCard
              title="Active Reservations"
              value={stats.active_reservations ?? 0}
              icon={CalendarCheck}
              accent="amber"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard title="Active Sensors" value={stats.active_sensors ?? 0} icon={Radio} accent="green" />
            <StatCard
              title="Offline / Error Sensors"
              value={stats.offline_sensors ?? 0}
              icon={WifiOff}
              accent={stats.offline_sensors > 0 ? "red" : "slate"}
            />
            <StatCard
              title="Occupied Bays"
              value={stats.occupied_slots ?? 0}
              icon={Car}
              accent="red"
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
              <h2 className="mb-3 text-base font-bold text-slate-900 dark:text-white">
                Live Slot Status Mix
              </h2>
              <SlotDistributionChart summary={stats} />
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2 dark:border-slate-800 dark:bg-slate-900">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900 dark:text-white">
                  Recent Sensor Events
                </h2>
                <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-600">
                  <Activity className="h-3.5 w-3.5" /> 5s Polling
                </span>
              </div>

              {recentEvents.length === 0 ? (
                <p className="py-8 text-center text-sm text-slate-500">No sensor events yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs sm:text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                        <th className="py-2 pr-3">Event ID</th>
                        <th className="py-2 pr-3">Sensor</th>
                        <th className="py-2 pr-3">Slot</th>
                        <th className="py-2 pr-3">State</th>
                        <th className="py-2 pr-3">Result</th>
                        <th className="py-2">Time</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {recentEvents.map((evt) => (
                        <tr key={evt.id}>
                          <td className="py-2.5 pr-3 font-mono text-xs">{evt.event_id}</td>
                          <td className="py-2.5 pr-3 font-semibold">{evt.sensor_id}</td>
                          <td className="py-2.5 pr-3">{evt.slot_code}</td>
                          <td className="py-2.5 pr-3">
                            <StatusBadge status={evt.reported_status} />
                          </td>
                          <td className="py-2.5 pr-3">
                            <StatusBadge status={evt.processing_status} />
                          </td>
                          <td className="py-2.5 text-xs text-slate-500">
                            {formatRelativeTime(evt.created_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="mb-3 text-base font-bold text-slate-900 dark:text-white">
              Recent Reservations
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                    <th className="py-2.5 pr-4">Code</th>
                    <th className="py-2.5 pr-4">Driver</th>
                    <th className="py-2.5 pr-4">Area</th>
                    <th className="py-2.5 pr-4">Slot</th>
                    <th className="py-2.5 pr-4">Vehicle</th>
                    <th className="py-2.5">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {recentReservations.map((r) => (
                    <tr key={r.id}>
                      <td className="py-3 pr-4 font-semibold">{r.reservation_code}</td>
                      <td className="py-3 pr-4">{r.user_name}</td>
                      <td className="py-3 pr-4">{r.parking_area_name}</td>
                      <td className="py-3 pr-4">{r.slot_code}</td>
                      <td className="py-3 pr-4 font-mono text-xs">{r.vehicle_number}</td>
                      <td className="py-3">
                        <StatusBadge status={r.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
