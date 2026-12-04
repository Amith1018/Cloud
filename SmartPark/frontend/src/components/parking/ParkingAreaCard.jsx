import { useNavigate } from "react-router-dom";
import { Clock, MapPin, Navigation, ArrowRight } from "lucide-react";
import Button from "../common/Button";
import { formatCurrency, formatParkingType, haversineDistanceKm } from "../../utils/formatters";

export default function ParkingAreaCard({ area, userLocation = null }) {
  const navigate = useNavigate();
  const distanceKm = userLocation
    ? haversineDistanceKm(userLocation.lat, userLocation.lon, area.latitude, area.longitude)
    : null;

  const pct = area.availability_percentage ?? 0;
  const barColor =
    pct >= 40 ? "bg-emerald-500" : pct >= 15 ? "bg-amber-500" : "bg-red-500";

  return (
    <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition-all hover:-translate-y-0.5 hover:shadow-md dark:border-slate-800 dark:bg-slate-900">
      <div>
        <div className="flex items-start justify-between gap-2">
          <div>
            <span className="inline-block rounded-md bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-700 dark:bg-blue-950/70 dark:text-blue-300">
              {formatParkingType(area.parking_type)}
            </span>
            <h3 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">{area.name}</h3>
          </div>
          <div className="text-right">
            <span className="text-lg font-bold text-blue-600 dark:text-blue-400">
              {formatCurrency(area.hourly_rate, area.currency)}
            </span>
            <span className="block text-[11px] text-slate-500">per hour</span>
          </div>
        </div>

        <p className="mt-2 flex items-start gap-1.5 text-xs text-slate-500 dark:text-slate-400">
          <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
          <span>
            {area.address}, {area.city}
          </span>
        </p>

        <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" /> {area.operating_hours}
          </span>
          <span className="inline-flex items-center gap-1">
            <Navigation className="h-3.5 w-3.5" />
            {distanceKm !== null ? `${distanceKm} km away` : "Distance unavailable"}
          </span>
        </div>

        {/* Slot Counts */}
        <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center dark:bg-slate-800/70">
          <div>
            <p className="text-xs text-slate-500 dark:text-slate-400">Total</p>
            <p className="text-base font-bold text-slate-900 dark:text-white">
              {area.total_slots}
            </p>
          </div>
          <div>
            <p className="text-xs text-emerald-600 dark:text-emerald-400">Available</p>
            <p className="text-base font-bold text-emerald-600 dark:text-emerald-400">
              {area.available_slots}
            </p>
          </div>
          <div>
            <p className="text-xs text-red-600 dark:text-red-400">Occupied</p>
            <p className="text-base font-bold text-red-600 dark:text-red-400">
              {area.occupied_slots}
            </p>
          </div>
        </div>

        {/* Availability Bar */}
        <div className="mt-3">
          <div className="mb-1 flex items-center justify-between text-xs">
            <span className="text-slate-500 dark:text-slate-400">Availability</span>
            <span className="font-semibold text-slate-800 dark:text-slate-200">{pct}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
            <div
              className={`h-full rounded-full transition-all duration-300 ${barColor}`}
              style={{ width: `${Math.min(100, pct)}%` }}
            />
          </div>
        </div>
      </div>

      <div className="mt-5 flex gap-2.5">
        <Button
          variant="outline"
          size="sm"
          className="flex-1"
          onClick={() => navigate(`/parking/${area.id}`)}
        >
          View Details
        </Button>
        <Button
          size="sm"
          className="flex-1"
          disabled={area.available_slots === 0}
          onClick={() => navigate(`/parking/${area.id}?reserve=true`)}
        >
          Reserve Now <ArrowRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}
