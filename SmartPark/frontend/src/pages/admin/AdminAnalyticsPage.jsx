import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import Button from "../../components/common/Button";
import StatCard from "../../components/common/StatCard";
import {
  DailyTrendsChart,
  PeakHoursChart,
  SlotDistributionChart,
} from "../../components/charts/OccupancyCharts";
import { sensorService } from "../../services/sensorService";
import { useToast } from "../../context/ToastContext";

export default function AdminAnalyticsPage() {
  const { addToast } = useToast();
  const [days, setDays] = useState(7);
  const [occupancy, setOccupancy] = useState(null);
  const [peakHours, setPeakHours] = useState([]);
  const [usage, setUsage] = useState([]);
  const [reliability, setReliability] = useState(null);

  useEffect(() => {
    async function load() {
      try {
        const [occRes, peakRes, usageRes] = await Promise.all([
          sensorService.getOccupancyAnalytics({ days }),
          sensorService.getPeakHoursAnalytics({ days }),
          sensorService.getParkingUsageAnalytics(),
        ]);
        setOccupancy(occRes.data);
        setPeakHours(peakRes.data?.hourly || []);
        setUsage(usageRes.data?.areas || []);
        setReliability(usageRes.data?.sensor_reliability || null);
      } catch {
        addToast("Failed to load analytics data.", "error");
      }
    }
    load();
  }, [days, addToast]);

  const handleExport = async () => {
    try {
      const blob = await sensorService.exportCsvReport();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `smartpark_analytics_${days}d.csv`;
      a.click();
      URL.revokeObjectURL(url);
      addToast("CSV report exported.", "success");
    } catch {
      addToast("CSV export failed.", "error");
    }
  };

  return (
    <DashboardLayout
      title="Analytics & Occupancy Reports"
      subtitle="Live utilization metrics, peak demand hours, sensor reliability, and CSV export."
      actions={
        <div className="flex items-center gap-2">
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value={7}>Last 7 Days</option>
            <option value={14}>Last 14 Days</option>
            <option value={30}>Last 30 Days</option>
          </select>
          <Button onClick={handleExport}>
            <Download className="h-4 w-4" /> Export CSV
          </Button>
        </div>
      }
    >
      <div className="mb-6 grid gap-4 sm:grid-cols-4">
        <StatCard
          title="Utilization Rate"
          value={`${occupancy?.summary?.utilization_percentage ?? 0}%`}
          accent="blue"
        />
        <StatCard
          title="Sensor Uptime"
          value={`${reliability?.uptime_percentage ?? 100}%`}
          accent="green"
        />
        <StatCard
          title="Processed Events"
          value={reliability?.total_processed_events ?? 0}
          accent="slate"
        />
        <StatCard
          title="Rejected / Duplicates"
          value={`${reliability?.total_error_count ?? 0} / ${reliability?.total_duplicate_count ?? 0}`}
          accent="amber"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2 dark:border-slate-800 dark:bg-slate-900">
          <h3 className="mb-4 text-base font-bold">Occupancy & Reservation Trends</h3>
          <DailyTrendsChart dailyTrends={occupancy?.daily_trends || []} />
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <h3 className="mb-4 text-base font-bold">Current Capacity Split</h3>
          <SlotDistributionChart summary={occupancy?.summary} />
        </div>
      </div>

      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h3 className="mb-4 text-base font-bold">Peak Parking Hours (UTC)</h3>
        <PeakHoursChart hourly={peakHours} />
      </div>

      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h3 className="mb-4 text-base font-bold">Most-Used Parking Locations</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                <th className="py-2.5 pr-4">Location</th>
                <th className="py-2.5 pr-4">City</th>
                <th className="py-2.5 pr-4">Available / Total</th>
                <th className="py-2.5 pr-4">Utilization</th>
                <th className="py-2.5">Total Reservations</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {usage.map((u) => (
                <tr key={u.area_id}>
                  <td className="py-3 pr-4 font-semibold">{u.name}</td>
                  <td className="py-3 pr-4">{u.city}</td>
                  <td className="py-3 pr-4">
                    {u.available_slots} / {u.total_slots}
                  </td>
                  <td className="py-3 pr-4 font-semibold">{u.utilization_percentage}%</td>
                  <td className="py-3">{u.total_reservations}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </DashboardLayout>
  );
}
