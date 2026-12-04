import { useCallback, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Activity,
  ArrowLeft,
  Clock,
  Info,
  Mail,
  MapPin,
  Phone,
  RefreshCw,
} from "lucide-react";
import PublicNavbar from "../../components/layout/PublicNavbar";
import Footer from "../../components/layout/Footer";
import SlotGridMap from "../../components/parking/SlotGridMap";
import BookingModal from "../../components/parking/BookingModal";
import Button from "../../components/common/Button";
import ErrorState from "../../components/common/ErrorState";
import { Skeleton } from "../../components/common/Skeleton";
import { usePolling } from "../../hooks/usePolling";
import { parkingService } from "../../services/parkingService";
import { useAuth } from "../../context/AuthContext";
import { formatCurrency, formatParkingType } from "../../utils/formatters";

export default function ParkingDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, isAuthenticated } = useAuth();
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [bookingOpen, setBookingOpen] = useState(false);

  const fetcher = useCallback(() => parkingService.getAvailability(id), [id]);
  const { data, loading, refreshing, error, lastUpdated, refreshNow } = usePolling(
    fetcher,
    5000
  );

  const area = data?.data?.area;

  const handleSlotSelect = (slot) => {
    if (!isAuthenticated) {
      navigate(`/login?redirect=/parking/${id}`);
      return;
    }
    setSelectedSlot(slot);
    setBookingOpen(true);
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 dark:bg-slate-950">
      <PublicNavbar />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
        <button
          type="button"
          onClick={() => navigate("/find-parking")}
          className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-blue-600 dark:text-slate-400"
        >
          <ArrowLeft className="h-4 w-4" /> Back to Find Parking
        </button>

        {loading ? (
          <div className="space-y-4">
            <Skeleton className="h-40 w-full rounded-2xl" />
            <Skeleton className="h-64 w-full rounded-2xl" />
          </div>
        ) : error || !area ? (
          <ErrorState message={error || "Parking area not found."} onRetry={refreshNow} />
        ) : (
          <div className="space-y-6">
            {/* Header Summary */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
              <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-md bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700 dark:bg-blue-950 dark:text-blue-300">
                      {area.code}
                    </span>
                    <span className="rounded-md bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      {formatParkingType(area.parking_type)}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                      <Activity className="h-3 w-3" />
                      Live 5s Polling {lastUpdated ? `(${lastUpdated.toLocaleTimeString()})` : ""}
                    </span>
                  </div>

                  <h1 className="mt-3 text-3xl font-bold text-slate-900 dark:text-white">
                    {area.name}
                  </h1>
                  <p className="mt-1.5 flex items-center gap-1.5 text-sm text-slate-500 dark:text-slate-400">
                    <MapPin className="h-4 w-4" /> {area.address}, {area.city}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-4">
                  <div className="rounded-xl bg-slate-50 px-4 py-3 text-center dark:bg-slate-800">
                    <p className="text-xs text-slate-500">Hourly Rate</p>
                    <p className="text-xl font-bold text-blue-600">
                      {formatCurrency(area.hourly_rate, area.currency)}
                    </p>
                  </div>
                  <div className="rounded-xl bg-emerald-50 px-4 py-3 text-center dark:bg-emerald-950/50">
                    <p className="text-xs text-emerald-700 dark:text-emerald-300">Available</p>
                    <p className="text-xl font-bold text-emerald-700 dark:text-emerald-300">
                      {area.available_slots} / {area.total_slots}
                    </p>
                  </div>
                  <Button variant="outline" size="sm" onClick={refreshNow}>
                    <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} /> Sync
                  </Button>
                </div>
              </div>

              <div className="mt-6 grid gap-4 border-t border-slate-100 pt-5 text-xs text-slate-600 sm:grid-cols-3 dark:border-slate-800 dark:text-slate-400">
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4 text-blue-600" />
                  <span>Hours: {area.operating_hours}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Phone className="h-4 w-4 text-blue-600" />
                  <span>Support: {area.contact_phone || "Not listed"}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Mail className="h-4 w-4 text-blue-600" />
                  <span>Email: {area.contact_email || "Not listed"}</span>
                </div>
              </div>

              {area.rules && (
                <div className="mt-4 flex items-start gap-2 rounded-xl bg-blue-50/70 p-3.5 text-xs text-blue-900 dark:bg-blue-950/30 dark:text-blue-200">
                  <Info className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>
                    <strong>Facility Rules:</strong> {area.rules}
                  </span>
                </div>
              )}
            </div>

            {/* Visual Parking Slot Layout */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
              <div className="mb-4 flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                <div>
                  <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                    Interactive Parking Slot Map
                  </h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    Click any green available slot to reserve it online.
                  </p>
                </div>
                {!isAuthenticated && (
                  <Button size="sm" onClick={() => navigate(`/login?redirect=/parking/${id}`)}>
                    Sign in to Reserve
                  </Button>
                )}
              </div>

              <SlotGridMap
                slots={area.slots || []}
                selectedSlotId={selectedSlot?.id}
                onSelectSlot={handleSlotSelect}
              />
            </div>
          </div>
        )}
      </main>

      <BookingModal
        isOpen={bookingOpen}
        onClose={() => setBookingOpen(false)}
        area={area}
        slot={selectedSlot}
        defaultVehicle={user?.profile?.vehicle_number || ""}
        onSuccess={() => {
          refreshNow();
        }}
      />

      <Footer />
    </div>
  );
}
