import { useEffect, useState } from "react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import Button from "../../components/common/Button";
import StatusBadge from "../../components/common/StatusBadge";
import { sensorService } from "../../services/sensorService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatDateTime } from "../../utils/formatters";

export default function AdminSettingsPage() {
  const { addToast } = useToast();
  const [settings, setSettings] = useState({});
  const [auditLogs, setAuditLogs] = useState([]);
  const [health, setHealth] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    async function load() {
      try {
        const [sRes, hRes] = await Promise.all([
          sensorService.getSystemSettings(),
          sensorService.getHealth(),
        ]);
        setSettings(sRes.data?.settings || {});
        setAuditLogs(sRes.data?.audit_logs || []);
        setHealth(hRes.data);
      } catch (err) {
        addToast(extractErrorMessage(err, "Failed to load system settings."), "error");
      }
    }
    load();
  }, [addToast]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await sensorService.updateSystemSettings(settings);
      addToast("System configuration updated.", "success");
    } catch (err) {
      addToast(extractErrorMessage(err, "Save failed."), "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardLayout
      title="System Settings & Health"
      subtitle="Manage platform preferences, AWS region configuration, and audit trails."
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleSave}
          className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900"
        >
          <h2 className="text-lg font-bold">Platform Configuration</h2>
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
              Platform Name
            </label>
            <input
              type="text"
              value={settings.platform_name || "SmartPark"}
              onChange={(e) => setSettings({ ...settings, platform_name: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Primary Region
              </label>
              <input
                type="text"
                value={settings.primary_region || "ap-southeast-1"}
                onChange={(e) => setSettings({ ...settings, primary_region: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                DR Region
              </label>
              <input
                type="text"
                value={settings.dr_region || "ap-south-1"}
                onChange={(e) => setSettings({ ...settings, dr_region: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Poll Interval (ms)
              </label>
              <input
                type="number"
                value={settings.poll_interval_ms || "5000"}
                onChange={(e) => setSettings({ ...settings, poll_interval_ms: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Reservation Expiry (min)
              </label>
              <input
                type="number"
                value={settings.reservation_expiry_minutes || "15"}
                onChange={(e) =>
                  setSettings({ ...settings, reservation_expiry_minutes: e.target.value })
                }
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
          </div>

          <Button type="submit" loading={saving}>
            Save Settings
          </Button>
        </form>

        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-lg font-bold">Application Health</h2>
          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-3 dark:bg-slate-800">
              <span>API Status</span>
              <StatusBadge status={health?.status === "healthy" ? "online" : "error"} label={health?.status || "checking"} />
            </div>
            <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-3 dark:bg-slate-800">
              <span>Database Connection</span>
              <StatusBadge status={health?.database === "connected" ? "online" : "error"} label={health?.database || "unknown"} />
            </div>
            <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-3 dark:bg-slate-800">
              <span>SMTP Credentials Configured</span>
              <StatusBadge
                status={settings.smtp_configured === "true" ? "online" : "pending"}
                label={settings.smtp_configured === "true" ? "Configured" : "Not Set"}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h2 className="mb-4 text-lg font-bold">Recent Audit Logs</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                <th className="py-2 pr-3">Actor</th>
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Details</th>
                <th className="py-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {auditLogs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2.5 pr-3 font-medium">{log.actor_email || "System"}</td>
                  <td className="py-2.5 pr-3 font-mono text-xs">{log.action}</td>
                  <td className="py-2.5 pr-3 text-slate-600 dark:text-slate-400">{log.details}</td>
                  <td className="py-2.5 text-xs text-slate-500">{formatDateTime(log.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </DashboardLayout>
  );
}
