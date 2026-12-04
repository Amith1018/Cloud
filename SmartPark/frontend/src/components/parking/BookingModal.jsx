import { useState, useEffect } from "react";
import Modal from "../common/Modal";
import Button from "../common/Button";
import { reservationService } from "../../services/reservationService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatCurrency } from "../../utils/formatters";

export default function BookingModal({ isOpen, onClose, area, slot, defaultVehicle = "", onSuccess }) {
  const { addToast } = useToast();
  const [vehicleNumber, setVehicleNumber] = useState(defaultVehicle);
  const [aadhaarNumber, setAadhaarNumber] = useState("");
  const [aadhaarError, setAadhaarError] = useState("");
  const [startLocal, setStartLocal] = useState("");
  const [durationHours, setDurationHours] = useState("2");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (isOpen) {
      const soon = new Date(Date.now() + 10 * 60000);
      const pad = (n) => String(n).padStart(2, "0");
      const formatted = `${soon.getFullYear()}-${pad(soon.getMonth() + 1)}-${pad(
        soon.getDate()
      )}T${pad(soon.getHours())}:${pad(soon.getMinutes())}`;
      setStartLocal(formatted);
      setVehicleNumber(defaultVehicle || "");
      setAadhaarNumber("");
      setAadhaarError("");
      setNotes("");
    }
  }, [isOpen, defaultVehicle]);

  if (!area || !slot) return null;

  const estimatedAmount = (Number(area.hourly_rate) * Number(durationHours || 0)).toFixed(2);

  const handleAadhaarChange = (e) => {
    const digitsOnly = e.target.value.replace(/\D/g, "").slice(0, 12);
    setAadhaarNumber(digitsOnly);
    if (aadhaarError && digitsOnly.length === 12) {
      setAadhaarError("");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!vehicleNumber.trim()) {
      addToast("Please enter your vehicle registration number.", "error");
      return;
    }
    if (!/^\d{12}$/.test(aadhaarNumber)) {
      const msg = "Aadhaar Number must be exactly 12 digits (digits only).";
      setAadhaarError(msg);
      addToast(msg, "error");
      return;
    }
    setAadhaarError("");
    setSubmitting(true);
    try {
      const startIso = new Date(startLocal).toISOString();
      const res = await reservationService.createReservation({
        slot_id: slot.id,
        vehicle_number: vehicleNumber.trim().toUpperCase(),
        aadhaar_number: aadhaarNumber,
        start_time: startIso,
        duration_hours: Number(durationHours),
        notes: notes.trim() || undefined,
      });
      const emailDelivered = res.data?.email_delivery?.delivered;
      if (emailDelivered === false) {
        addToast(
          "Reservation confirmed, but confirmation email could not be delivered via SMTP.",
          "info",
          "Reservation Confirmed"
        );
      } else {
        addToast("Parking slot reserved successfully!", "success", "Reservation Confirmed");
      }
      setAadhaarNumber("");
      onSuccess?.(res.data?.reservation);
      onClose();
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to confirm reservation."), "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Reserve Slot ${slot.slot_code}`}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="rounded-xl bg-slate-50 p-3.5 text-sm dark:bg-slate-800/70">
          <p className="font-semibold text-slate-900 dark:text-white">{area.name}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {slot.floor_level} &bull; {slot.zone} &bull; Type: {slot.slot_type.toUpperCase()}
          </p>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
            Vehicle License Plate *
          </label>
          <input
            type="text"
            required
            value={vehicleNumber}
            onChange={(e) => setVehicleNumber(e.target.value.toUpperCase())}
            placeholder="e.g. SLX8821K"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm uppercase focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          />
        </div>

        <div>
          <label
            htmlFor="aadhaar-number"
            className="block text-xs font-semibold text-slate-700 dark:text-slate-300"
          >
            Aadhaar Number *
          </label>
          <input
            id="aadhaar-number"
            type="text"
            inputMode="numeric"
            autoComplete="off"
            required
            maxLength={12}
            value={aadhaarNumber}
            onChange={handleAadhaarChange}
            placeholder="Enter 12-digit Aadhaar number"
            className={`mt-1 w-full rounded-xl border px-3.5 py-2 font-mono text-sm tracking-wider focus:outline-none dark:bg-slate-800 dark:text-white ${
              aadhaarError
                ? "border-red-500 focus:border-red-500"
                : "border-slate-300 focus:border-blue-500 dark:border-slate-700"
            }`}
          />
          {aadhaarError ? (
            <p className="mt-1 text-xs font-medium text-red-600 dark:text-red-400">
              {aadhaarError}
            </p>
          ) : (
            <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
              Digits only ({aadhaarNumber.length}/12). Encrypted at rest and masked for facility verification only.
            </p>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
              Start Time *
            </label>
            <input
              type="datetime-local"
              required
              value={startLocal}
              onChange={(e) => setStartLocal(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
              Duration (Hours) *
            </label>
            <select
              value={durationHours}
              onChange={(e) => setDurationHours(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="1">1 Hour</option>
              <option value="2">2 Hours</option>
              <option value="3">3 Hours</option>
              <option value="4">4 Hours</option>
              <option value="6">6 Hours</option>
              <option value="12">12 Hours</option>
              <option value="24">24 Hours</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
            Notes (Optional)
          </label>
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="EV charging, roof rack, etc."
            className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          />
        </div>

        <div className="flex items-center justify-between rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 dark:border-blue-900 dark:bg-blue-950/40">
          <div>
            <p className="text-xs font-medium text-blue-900 dark:text-blue-200">
              Estimated Parking Fee
            </p>
            <p className="text-[11px] text-blue-700 dark:text-blue-300">
              Paid on-site; no online card charge required
            </p>
          </div>
          <span className="text-lg font-bold text-blue-700 dark:text-blue-300">
            {formatCurrency(estimatedAmount, area.currency)}
          </span>
        </div>

        <div className="flex justify-end gap-2.5 pt-2">
          <Button variant="outline" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            Confirm Reservation
          </Button>
        </div>
      </form>
    </Modal>
  );
}
