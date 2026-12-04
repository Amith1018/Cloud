import { useState, useMemo, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import { Activity, Filter, LocateFixed, RefreshCw, Search } from "lucide-react";
import PublicNavbar from "../../components/layout/PublicNavbar";
import Footer from "../../components/layout/Footer";
import ParkingAreaCard from "../../components/parking/ParkingAreaCard";
import { CardSkeleton } from "../../components/common/Skeleton";
import EmptyState from "../../components/common/EmptyState";
import ErrorState from "../../components/common/ErrorState";
import Button from "../../components/common/Button";
import { usePolling } from "../../hooks/usePolling";
import { parkingService } from "../../services/parkingService";

export default function FindParkingPage() {
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [parkingType, setParkingType] = useState("");
  const [city, setCity] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [onlyAvailable, setOnlyAvailable] = useState(false);
  const [sortBy, setSortBy] = useState("availability");
  const [userLocation, setUserLocation] = useState(null);

  const fetcher = useCallback(
    () =>
      parkingService.getAreas({
        search: search || undefined,
        parking_type: parkingType || undefined,
        city: city || undefined,
        max_price: maxPrice || undefined,
        only_available: onlyAvailable,
        sort_by: sortBy,
      }),
    [search, parkingType, city, maxPrice, onlyAvailable, sortBy]
  );

  const { data, loading, refreshing, error, lastUpdated, refreshNow } = usePolling(
    fetcher,
    5000
  );

  const areas = useMemo(() => data?.data?.areas || [], [data]);

  const handleUseLocation = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setUserLocation({
          lat: pos.coords.latitude,
          lon: pos.coords.longitude,
        });
      },
      () => {
        setUserLocation(null);
      }
    );
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 dark:bg-slate-950">
      <PublicNavbar />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-white">
              Find Available Parking
            </h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Near-real-time occupancy synced every 5 seconds.
              {lastUpdated && ` Updated ${lastUpdated.toLocaleTimeString()}`}
            </p>
          </div>
          <div className="flex items-center gap-2.5">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                error
                  ? "bg-red-100 text-red-700"
                  : "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              {error ? "Sync Error" : refreshing ? "Syncing..." : "Live Polling"}
            </span>
            <Button variant="outline" size="sm" onClick={handleUseLocation}>
              <LocateFixed className="h-4 w-4" /> My Distance
            </Button>
            <Button variant="outline" size="sm" onClick={refreshNow}>
              <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} /> Refresh
            </Button>
          </div>
        </div>

        {/* Filters Panel */}
        <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            <div className="relative lg:col-span-2">
              <Search className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search name, address, or code..."
                className="w-full rounded-xl border border-slate-300 py-2 pr-3 pl-9 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>

            <select
              value={parkingType}
              onChange={(e) => setParkingType(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="">All Parking Types</option>
              <option value="multi_story">Multi-Story Deck</option>
              <option value="underground">Underground Garage</option>
              <option value="ev_hub">EV Charging Hub</option>
              <option value="surface">Surface Lot</option>
              <option value="street">Smart Street Zone</option>
            </select>

            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="City (e.g. Singapore)"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />

            <select
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="">Any Hourly Rate</option>
              <option value="2.5">Up to 2.50 / hr</option>
              <option value="4.0">Up to 4.00 / hr</option>
              <option value="6.0">Up to 6.00 / hr</option>
            </select>

            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="availability">Most Available</option>
              <option value="price_asc">Lowest Price</option>
              <option value="price_desc">Highest Price</option>
              <option value="name">Name (A-Z)</option>
            </select>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 dark:border-slate-800">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={onlyAvailable}
                onChange={(e) => setOnlyAvailable(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-blue-600"
              />
              Show only locations with available slots
            </label>

            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setSearch("");
                setParkingType("");
                setCity("");
                setMaxPrice("");
                setOnlyAvailable(false);
                setSortBy("availability");
              }}
            >
              <Filter className="h-3.5 w-3.5" /> Reset Filters
            </Button>
          </div>
        </div>

        {/* Results */}
        <div className="mt-8">
          {loading ? (
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              <CardSkeleton />
              <CardSkeleton />
              <CardSkeleton />
            </div>
          ) : error ? (
            <ErrorState message={error} onRetry={refreshNow} />
          ) : areas.length === 0 ? (
            <EmptyState
              title="No matching parking areas"
              description="Try clearing your filters or searching another neighborhood."
            />
          ) : (
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              {areas.map((area) => (
                <ParkingAreaCard key={area.id} area={area} userLocation={userLocation} />
              ))}
            </div>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
}
