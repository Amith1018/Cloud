import { useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  CalendarCheck,
  CalendarClock,
  CheckCircle2,
  Compass,
  XCircle,
} from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatCard from "../../components/common/StatCard";
import StatusBadge from "../../components/common/StatusBadge";
import Button from "../../components/common/Button";
import ConfirmDialog from "../../components/common/ConfirmDialog";
import ErrorState from "../../components/common/ErrorState";
import EmptyState from "../../components/common/EmptyState";
import { Skeleton } from "../../components/common/Skeleton";
import { usePolling } from "../../hooks/usePolling";
import { sensorService } from "../../services/sensorService";
import { reservationService } from "../../services/reservationService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatCurrency, formatDateTime } from "../../utils/formatters";

export default function DriverDashboardPage() {
  const navigate = useNavigate();
  const { addToast } = useToast();
  const [cancelTarget, setCancelTarget] = useState(null);
  const [cancelling, setCancelling] = useState(false);

  const fetcher = useCallback(() => sensorService.getDriverDashboard(), []);
  const { data, loading, error, refreshNow } = usePolling(fetcher, 8000);

  const stats = data?.data?.stats || {};
  const upcoming = data?.data?.upcoming_bookings || [];
  const recent = data?.data?.recent_activity || [];

  const handleCancel = async () => {
    if (!cancelTarget) return;
    setCancelling(true);
    try {
      await reservationService.cancelReservation(cancelTarget.id, "Cancelled by driver");
      addToast("Reservation cancelled and slot released.", "success");
      setCancelTarget(null);
      refreshNow();
    } catch (err) {
      addToast(extractErrorMessage(err, "Cancellation failed."), "error");
    } finally {
      setCancelling(false);
    }
  };

  return (
    <DashboardLayout
      title="Driver Dashboard"
      subtitle="Monitor upcoming parking reservations and browse live availability."
      actions={
        <Button onClick={() => navigate("/find-parking")}>
          <Compass className="h-4 w-4" /> Find & Reserve Parking
        </Button>
      }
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
            <StatCard
              title="Total Reservations"
              value={stats.total_reservations ?? 0}
              icon={CalendarClock}
              accent="blue"
            />
            <StatCard
              title="Active & Confirmed"
              value={stats.active_reservations ?? 0}
              icon={CalendarCheck}
              accent="green"
            />
            <StatCard
              title="Completed"
              value={stats.completed_reservations ?? 0}
              icon={CheckCircle2}
              accent="slate"
            />
            <StatCard
              title="Cancelled / Expired"
              value={stats.cancelled_reservations ?? 0}
              icon={XCircle}
              accent="red"
            />
          </div>

          {/* Upcoming Bookings */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                Upcoming & Active Bookings
              </h2>
              <Button variant="ghost" size="sm" onClick={() => navigate("/driver/bookings")}>
                View All History
              </Button>
            </div>

            {upcoming.length === 0 ? (
              <EmptyState
                title="No upcoming reservations"
                description="Find an open parking space near your destination and reserve it in seconds."
                action={
                  <Button size="sm" onClick={() => navigate("/find-parking")}>
                    Browse Parking Locations
                  </Button>
                }
              />
            ) : (
              <div className="space-y-3">
                {upcoming.map((res) => (
                  <div
                    key={res.id}
                    className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 p-4 sm:flex-row sm:items-center dark:border-slate-800"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-bold text-slate-900 dark:text-white">
                          {res.reservation_code}
                        </span>
                        <StatusBadge status={res.status} />
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                          {res.slot_code}
                        </span>
                      </div>
                      <p className="mt-1 text-sm text-slate-700 dark:text-slate-300">
                        {res.parking_area_name} &bull; Vehicle: <strong>{res.vehicle_number}</strong>
                      </p>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {formatDateTime(res.start_time)} &rarr; {formatDateTime(res.end_time)} (
                        {formatCurrency(res.estimated_amount, res.currency)})
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => navigate(`/parking/${res.parking_area_id}`)}
                      >
                        View Hub
                      </Button>
                      {(res.status === "confirmed" || res.status === "pending") && (
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => setCancelTarget(res)}
                        >
                          Cancel
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recent Activity */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="mb-4 text-lg font-bold text-slate-900 dark:text-white">
              Recent Activity
            </h2>
            {recent.length === 0 ? (
              <p className="text-sm text-slate-500">No reservation activity recorded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                      <th className="py-2.5 pr-4">Code</th>
                      <th className="py-2.5 pr-4">Location</th>
                      <th className="py-2.5 pr-4">Slot</th>
                      <th className="py-2.5 pr-4">Start</th>
                      <th className="py-2.5 pr-4">Est. Fee</th>
                      <th className="py-2.5">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {recent.map((r) => (
                      <tr key={r.id}>
                        <td className="py-3 pr-4 font-semibold">{r.reservation_code}</td>
                        <td className="py-3 pr-4">{r.parking_area_name}</td>
                        <td className="py-3 pr-4">{r.slot_code}</td>
                        <td className="py-3 pr-4 text-xs text-slate-500">
                          {formatDateTime(r.start_time)}
                        </td>
                        <td className="py-3 pr-4">{formatCurrency(r.estimated_amount, r.currency)}</td>
                        <td className="py-3">
                          <StatusBadge status={r.status} />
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

      <ConfirmDialog
        isOpen={Boolean(cancelTarget)}
        onClose={() => setCancelTarget(null)}
        onConfirm={handleCancel}
        loading={cancelling}
        title="Cancel Reservation"
        message={`Cancel reservation ${cancelTarget?.reservation_code} for slot ${cancelTarget?.slot_code}?`}
        confirmLabel="Cancel Booking"
      />
    </DashboardLayout>
  );
}
