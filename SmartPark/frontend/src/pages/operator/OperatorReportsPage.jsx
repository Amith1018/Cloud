import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import Button from "../../components/common/Button";
import { DailyTrendsChart, SlotDistributionChart } from "../../components/charts/OccupancyCharts";
import { sensorService } from "../../services/sensorService";
import { useToast } from "../../context/ToastContext";

export default function OperatorReportsPage() {
  const [occ, setOcc] = useState(null);
  const [usage, setUsage] = useState([]);
  const { addToast } = useToast();

  useEffect(() => {
    async function load() {
      try {
        const [o, u] = await Promise.all([
          sensorService.getOccupancyAnalytics({ days: 7 }),
          sensorService.getParkingUsageAnalytics(),
        ]);
        setOcc(o.data);
        setUsage(u.data?.areas || []);
      } catch {
        addToast("Failed to load reports.", "error");
      }
    }
    load();
  }, [addToast]);

  const handleDownloadCsv = async () => {
    try {
      const blob = await sensorService.exportCsvReport();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "smartpark_operator_report.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      addToast("CSV export failed.", "error");
    }
  };

  return (
    <DashboardLayout
      title="Daily Occupancy Reports"
      subtitle="Analyze assigned area utilization and download CSV summaries."
      actions={
        <Button onClick={handleDownloadCsv} variant="outline">
          <Download className="h-4 w-4" /> Export CSV
        </Button>
      }
    >
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2 dark:border-slate-800 dark:bg-slate-900">
          <h3 className="mb-4 text-base font-bold">7-Day Occupancy & Booking Activity</h3>
          <DailyTrendsChart dailyTrends={occ?.daily_trends || []} />
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <h3 className="mb-4 text-base font-bold">Current Slot Breakdown</h3>
          <SlotDistributionChart summary={occ?.summary} />
        </div>
      </div>

      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h3 className="mb-4 text-base font-bold">Assigned Area Utilization</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                <th className="py-2.5 pr-4">Area</th>
                <th className="py-2.5 pr-4">Total</th>
                <th className="py-2.5 pr-4">Available</th>
                <th className="py-2.5 pr-4">Occupied</th>
                <th className="py-2.5 pr-4">Utilization</th>
                <th className="py-2.5">Reservations</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {usage.map((u) => (
                <tr key={u.area_id}>
                  <td className="py-3 pr-4 font-semibold">{u.name}</td>
                  <td className="py-3 pr-4">{u.total_slots}</td>
                  <td className="py-3 pr-4 text-emerald-600">{u.available_slots}</td>
                  <td className="py-3 pr-4 text-red-600">{u.occupied_slots}</td>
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
