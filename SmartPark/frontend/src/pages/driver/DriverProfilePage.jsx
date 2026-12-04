import { useState, useEffect } from "react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import Button from "../../components/common/Button";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { authService } from "../../services/authService";
import { extractErrorMessage } from "../../services/api";

export default function DriverProfilePage() {
  const { user, refreshUser } = useAuth();
  const { addToast } = useToast();
  const [profile, setProfile] = useState({
    full_name: "",
    phone: "",
    vehicle_number: "",
    vehicle_type: "sedan",
    city: "",
    address: "",
    email_notifications: true,
    reminder_notifications: true,
  });
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "" });
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPw, setSavingPw] = useState(false);

  useEffect(() => {
    if (user) {
      setProfile({
        full_name: user.full_name || "",
        phone: user.phone || "",
        vehicle_number: user.profile?.vehicle_number || "",
        vehicle_type: user.profile?.vehicle_type || "sedan",
        city: user.profile?.city || "",
        address: user.profile?.address || "",
        email_notifications: user.profile?.email_notifications ?? true,
        reminder_notifications: user.profile?.reminder_notifications ?? true,
      });
    }
  }, [user]);

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      await authService.updateProfile(profile);
      await refreshUser();
      addToast("Profile saved successfully.", "success");
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to update profile."), "error");
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setSavingPw(true);
    try {
      await authService.changePassword(pwForm);
      addToast("Password changed successfully.", "success");
      setPwForm({ current_password: "", new_password: "" });
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to update password."), "error");
    } finally {
      setSavingPw(false);
    }
  };

  return (
    <DashboardLayout
      title="Profile & Security"
      subtitle="Manage your driver details, default vehicle, and account password."
    >
      <div className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleProfileSave}
          className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900"
        >
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">Personal & Vehicle Details</h2>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
              Full Name
            </label>
            <input
              type="text"
              required
              value={profile.full_name}
              onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Phone
              </label>
              <input
                type="text"
                value={profile.phone}
                onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                City
              </label>
              <input
                type="text"
                value={profile.city}
                onChange={(e) => setProfile({ ...profile, city: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Default Vehicle Number
              </label>
              <input
                type="text"
                value={profile.vehicle_number}
                onChange={(e) =>
                  setProfile({ ...profile, vehicle_number: e.target.value.toUpperCase() })
                }
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm uppercase dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Vehicle Type
              </label>
              <select
                value={profile.vehicle_type}
                onChange={(e) => setProfile({ ...profile, vehicle_type: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              >
                <option value="sedan">Sedan</option>
                <option value="suv">SUV</option>
                <option value="ev">Electric Vehicle (EV)</option>
                <option value="compact">Compact</option>
              </select>
            </div>
          </div>

          <div className="space-y-2 pt-2">
            <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
              <input
                type="checkbox"
                checked={profile.email_notifications}
                onChange={(e) =>
                  setProfile({ ...profile, email_notifications: e.target.checked })
                }
                className="h-4 w-4 rounded border-slate-300 text-blue-600"
              />
              Receive reservation confirmation & cancellation emails
            </label>
          </div>

          <Button type="submit" loading={savingProfile}>
            Save Profile
          </Button>
        </form>

        <form
          onSubmit={handlePasswordChange}
          className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900"
        >
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">Change Password</h2>
          <p className="text-xs text-slate-500">
            Use a strong password with at least 8 characters, uppercase, lowercase, digit, and symbol.
          </p>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
              Current Password
            </label>
            <input
              type="password"
              required
              value={pwForm.current_password}
              onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
              New Password
            </label>
            <input
              type="password"
              required
              value={pwForm.new_password}
              onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
          </div>

          <Button type="submit" variant="secondary" loading={savingPw}>
            Update Password
          </Button>
        </form>
      </div>
    </DashboardLayout>
  );
}
