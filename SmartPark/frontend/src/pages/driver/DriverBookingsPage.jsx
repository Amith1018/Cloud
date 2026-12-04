import { useEffect, useState, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatusBadge from "../../components/common/StatusBadge";
import Button from "../../components/common/Button";
import ConfirmDialog from "../../components/common/ConfirmDialog";
import Modal from "../../components/common/Modal";
import EmptyState from "../../components/common/EmptyState";
import { reservationService } from "../../services/reservationService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatCurrency, formatDateTime } from "../../utils/formatters";

export default function DriverBookingsPage() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("");
  const [detailModal, setDetailModal] = useState(null);
  const [cancelTarget, setCancelTarget] = useState(null);
  const [cancelling, setCancelling] = useState(false);
  const { addToast } = useToast();
  const navigate = useNavigate();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await reservationService.getHistory();
      setBookings(res.data?.reservations || []);
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to load booking history."), "error");
    } finally {
      setLoading(false);
    }
  }, [addToast]);

  useEffect(() => {
    load();
  }, [load]);

  const filtered = statusFilter
    ? bookings.filter((b) => b.status === statusFilter)
    : bookings;

  const handleCancel = async () => {
    if (!cancelTarget) return;
    setCancelling(true);
    try {
      await reservationService.cancelReservation(cancelTarget.id, "Cancelled by driver");
      addToast("Booking cancelled.", "success");
      setCancelTarget(null);
      load();
    } catch (err) {
      addToast(extractErrorMessage(err, "Unable to cancel booking."), "error");
    } finally {
      setCancelling(false);
    }
  };

  return (
    <DashboardLayout
      title="My Bookings & History"
      subtitle="Review past and upcoming parking reservations with full status audit history."
      actions={
        <Button onClick={() => navigate("/find-parking")}>New Reservation</Button>
      }
    >
      <div className="mb-4 flex flex-wrap items-center gap-2">
        {["", "confirmed", "active", "completed", "cancelled", "expired"].map((st) => (
          <button
            key={st || "all"}
            type="button"
            onClick={() => setStatusFilter(st)}
            className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold capitalize transition-colors ${
              statusFilter === st
                ? "bg-blue-600 text-white"
                : "bg-white text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300"
            }`}
          >
            {st || "All"}
          </button>
        ))}
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <p className="py-8 text-center text-sm text-slate-500">Loading reservations...</p>
        ) : filtered.length === 0 ? (
          <EmptyState
            title="No reservations match this filter"
            description="Reserve a parking slot from the Find Parking directory."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                  <th className="py-3 pr-4">Booking Code</th>
                  <th className="py-3 pr-4">Location & Slot</th>
                  <th className="py-3 pr-4">Vehicle</th>
                  <th className="py-3 pr-4">Time Window</th>
                  <th className="py-3 pr-4">Est. Fee</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {filtered.map((b) => (
                  <tr key={b.id}>
                    <td className="py-3.5 pr-4 font-semibold">{b.reservation_code}</td>
                    <td className="py-3.5 pr-4">
                      <p className="font-medium text-slate-900 dark:text-white">
                        {b.parking_area_name}
                      </p>
                      <p className="text-xs text-slate-500">Slot {b.slot_code}</p>
                    </td>
                    <td className="py-3.5 pr-4 font-mono text-xs">{b.vehicle_number}</td>
                    <td className="py-3.5 pr-4 text-xs text-slate-500">
                      <div>{formatDateTime(b.start_time)}</div>
                      <div>to {formatDateTime(b.end_time)}</div>
                    </td>
                    <td className="py-3.5 pr-4 font-medium">
                      {formatCurrency(b.estimated_amount, b.currency)}
                    </td>
                    <td className="py-3.5 pr-4">
                      <StatusBadge status={b.status} />
                    </td>
                    <td className="py-3.5 text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => setDetailModal(b)}>
                          Details
                        </Button>
                        {(b.status === "confirmed" || b.status === "pending") && (
                          <Button size="sm" variant="danger" onClick={() => setCancelTarget(b)}>
                            Cancel
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal
        isOpen={Boolean(detailModal)}
        onClose={() => setDetailModal(null)}
        title={`Booking ${detailModal?.reservation_code || ""}`}
      >
        {detailModal && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-4 dark:bg-slate-800">
              <div>
                <p className="text-xs text-slate-500">Parking Area</p>
                <p className="font-semibold">{detailModal.parking_area_name}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Slot</p>
                <p className="font-semibold">{detailModal.slot_code}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Vehicle</p>
                <p className="font-semibold">{detailModal.vehicle_number}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Estimated Total</p>
                <p className="font-semibold">
                  {formatCurrency(detailModal.estimated_amount, detailModal.currency)}
                </p>
              </div>
            </div>

            <div>
              <h4 className="mb-2 text-xs font-bold text-slate-500 uppercase">Status Timeline</h4>
              <div className="space-y-2">
                {(detailModal.history || []).map((h) => (
                  <div
                    key={h.id}
                    className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-slate-800"
                  >
                    <div>
                      <span className="font-semibold capitalize">{h.new_status}</span>
                      {h.reason && <span className="ml-2 text-slate-500">— {h.reason}</span>}
                    </div>
                    <span className="text-slate-400">{formatDateTime(h.changed_at)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmDialog
        isOpen={Boolean(cancelTarget)}
        onClose={() => setCancelTarget(null)}
        onConfirm={handleCancel}
        loading={cancelling}
        title="Cancel Reservation"
        message={`Are you sure you want to cancel booking ${cancelTarget?.reservation_code}?`}
        confirmLabel="Confirm Cancellation"
      />
    </DashboardLayout>
  );
}
