import { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatusBadge from "../../components/common/StatusBadge";
import Button from "../../components/common/Button";
import ConfirmDialog from "../../components/common/ConfirmDialog";
import { reservationService } from "../../services/reservationService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatCurrency, formatDateTime } from "../../utils/formatters";

export default function AdminReservationsPage() {
  const { addToast } = useToast();
  const [reservations, setReservations] = useState([]);
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [cancelTarget, setCancelTarget] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await reservationService.listReservations({
        status: status || undefined,
        search: search || undefined,
        per_page: 50,
      });
      setReservations(res.data?.reservations || []);
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to load reservations."), "error");
    } finally {
      setLoading(false);
    }
  }, [status, search, addToast]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCancel = async () => {
    if (!cancelTarget) return;
    try {
      await reservationService.cancelReservation(cancelTarget.id, "Cancelled by administrator");
      addToast("Reservation cancelled.", "success");
      setCancelTarget(null);
      load();
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to cancel reservation."), "error");
    }
  };

  return (
    <DashboardLayout
      title="Reservation Management"
      subtitle="Search, filter, and oversee parking bookings across all facilities."
    >
      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative w-full max-w-sm">
          <Search className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search booking code or plate..."
            className="w-full rounded-xl border border-slate-300 bg-white py-2 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-900"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {["", "confirmed", "active", "completed", "cancelled", "expired"].map((st) => (
            <button
              key={st || "all"}
              type="button"
              onClick={() => setStatus(st)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold capitalize ${
                status === st
                  ? "bg-blue-600 text-white"
                  : "bg-white text-slate-600 dark:bg-slate-900 dark:text-slate-300"
              }`}
            >
              {st || "All"}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <p className="py-8 text-center text-sm text-slate-500">Loading reservations...</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                  <th className="py-3 pr-4">Code</th>
                  <th className="py-3 pr-4">Driver</th>
                  <th className="py-3 pr-4">Location / Slot</th>
                  <th className="py-3 pr-4">Vehicle</th>
                  <th className="py-3 pr-4">Aadhaar (Masked)</th>
                  <th className="py-3 pr-4">Start Time</th>
                  <th className="py-3 pr-4">Est. Fee</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {reservations.map((r) => (
                  <tr key={r.id}>
                    <td className="py-3 pr-4 font-semibold">{r.reservation_code}</td>
                    <td className="py-3 pr-4">
                      <div>{r.user_name}</div>
                      <div className="text-xs text-slate-500">{r.user_email}</div>
                    </td>
                    <td className="py-3 pr-4">
                      <div>{r.parking_area_name}</div>
                      <div className="text-xs text-slate-500">{r.slot_code}</div>
                    </td>
                    <td className="py-3 pr-4 font-mono text-xs">{r.vehicle_number}</td>
                    <td className="py-3 pr-4 font-mono text-xs text-slate-600 dark:text-slate-300">
                      {r.aadhaar_masked || "—"}
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-500">{formatDateTime(r.start_time)}</td>
                    <td className="py-3 pr-4">{formatCurrency(r.estimated_amount, r.currency)}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="py-3 text-right">
                      {(r.status === "confirmed" || r.status === "pending" || r.status === "active") && (
                        <Button size="sm" variant="danger" onClick={() => setCancelTarget(r)}>
                          Cancel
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

      <ConfirmDialog
        isOpen={Boolean(cancelTarget)}
        onClose={() => setCancelTarget(null)}
        onConfirm={handleCancel}
        title="Admin Cancellation"
        message={`Cancel reservation ${cancelTarget?.reservation_code} and free slot ${cancelTarget?.slot_code}?`}
        confirmLabel="Cancel Booking"
      />
    </DashboardLayout>
  );
}
