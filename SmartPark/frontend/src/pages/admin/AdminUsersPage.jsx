import { useCallback, useEffect, useState } from "react";
import { Search, UserPlus } from "lucide-react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import StatusBadge from "../../components/common/StatusBadge";
import Button from "../../components/common/Button";
import Modal from "../../components/common/Modal";
import { authService } from "../../services/authService";
import { parkingService } from "../../services/parkingService";
import { extractErrorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext";

const INITIAL_CREATE_FORM = {
  full_name: "",
  email: "",
  phone: "",
  password: "",
  role: "operator",
  area_ids: [],
};

export default function AdminUsersPage() {
  const { addToast } = useToast();
  const [users, setUsers] = useState([]);
  const [areas, setAreas] = useState([]);
  const [roleFilter, setRoleFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [assignModalUser, setAssignModalUser] = useState(null);
  const [selectedAreaIds, setSelectedAreaIds] = useState([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [createForm, setCreateForm] = useState(INITIAL_CREATE_FORM);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [uRes, aRes] = await Promise.all([
        authService.listUsers({ role: roleFilter || undefined, search: search || undefined }),
        parkingService.getAreas({ include_inactive: true }),
      ]);
      setUsers(uRes.data?.users || []);
      setAreas(aRes.data?.areas || []);
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to load users."), "error");
    } finally {
      setLoading(false);
    }
  }, [roleFilter, search, addToast]);

  useEffect(() => {
    load();
  }, [load]);

  const handleToggleStatus = async (u) => {
    try {
      await authService.updateUserStatus(u.id, !u.is_active);
      addToast(`Updated status for ${u.full_name}`, "success");
      load();
    } catch (err) {
      addToast(extractErrorMessage(err, "Action failed."), "error");
    }
  };

  const handleRoleChange = async (u, newRole) => {
    try {
      await authService.updateUserRole(u.id, newRole);
      addToast(`Role changed to ${newRole}`, "success");
      load();
    } catch (err) {
      addToast(extractErrorMessage(err, "Role change failed."), "error");
    }
  };

  const openAssignModal = (u) => {
    setAssignModalUser(u);
    setSelectedAreaIds(u.assigned_area_ids || []);
  };

  const handleSaveAreas = async () => {
    try {
      await authService.assignOperatorAreas(assignModalUser.id, selectedAreaIds);
      addToast("Operator area assignments updated.", "success");
      setAssignModalUser(null);
      load();
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to assign areas."), "error");
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      await authService.createUser(createForm);
      addToast(`${createForm.role} account created successfully.`, "success");
      setCreateOpen(false);
      setCreateForm(INITIAL_CREATE_FORM);
      load();
    } catch (err) {
      addToast(extractErrorMessage(err, "Failed to create account."), "error");
    } finally {
      setCreating(false);
    }
  };

  return (
    <DashboardLayout
      title="User & Role Management"
      subtitle="Search accounts, create operators, manage role permissions, and assign parking hubs."
      actions={
        <Button onClick={() => setCreateOpen(true)}>
          <UserPlus className="h-4 w-4" /> Create Operator
        </Button>
      }
    >
      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative w-full max-w-sm">
          <Search className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name or email..."
            className="w-full rounded-xl border border-slate-300 bg-white py-2 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          />
        </div>
        <div className="flex gap-2">
          {["", "admin", "operator", "driver"].map((r) => (
            <button
              key={r || "all"}
              type="button"
              onClick={() => setRoleFilter(r)}
              className={`rounded-xl px-3 py-1.5 text-xs font-semibold capitalize ${
                roleFilter === r
                  ? "bg-blue-600 text-white"
                  : "bg-white text-slate-600 dark:bg-slate-900 dark:text-slate-300"
              }`}
            >
              {r || "All Roles"}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <p className="py-8 text-center text-sm text-slate-500">Loading users...</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs text-slate-500 uppercase dark:border-slate-800">
                  <th className="py-3 pr-4">User</th>
                  <th className="py-3 pr-4">Role</th>
                  <th className="py-3 pr-4">Verified</th>
                  <th className="py-3 pr-4">Account</th>
                  <th className="py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-3 pr-4">
                      <p className="font-semibold text-slate-900 dark:text-white">{u.full_name}</p>
                      <p className="text-xs text-slate-500">{u.email}</p>
                    </td>
                    <td className="py-3 pr-4">
                      <select
                        value={u.role}
                        onChange={(e) => handleRoleChange(u, e.target.value)}
                        className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold capitalize dark:border-slate-700 dark:bg-slate-800"
                      >
                        <option value="driver">Driver</option>
                        <option value="operator">Operator</option>
                        <option value="admin">Admin</option>
                      </select>
                    </td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={u.is_verified ? "confirmed" : "pending"} label={u.is_verified ? "Verified" : "Pending"} />
                    </td>
                    <td className="py-3 pr-4">
                      <StatusBadge status={u.is_active ? "active" : "cancelled"} label={u.is_active ? "Active" : "Disabled"} />
                    </td>
                    <td className="py-3 text-right">
                      <div className="inline-flex gap-2">
                        {u.role === "operator" && (
                          <Button size="sm" variant="outline" onClick={() => openAssignModal(u)}>
                            Assign Areas ({u.assigned_area_ids?.length || 0})
                          </Button>
                        )}
                        <Button
                          size="sm"
                          variant={u.is_active ? "danger" : "success"}
                          onClick={() => handleToggleStatus(u)}
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </Button>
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
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Operator / User Account"
      >
        <form onSubmit={handleCreateUser} className="space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
              Full Name *
            </label>
            <input
              type="text"
              required
              value={createForm.full_name}
              onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })}
              placeholder="e.g. Rohan Kumar"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Email Address *
              </label>
              <input
                type="email"
                required
                value={createForm.email}
                onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
                placeholder="operator@city.gov"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Phone (Optional)
              </label>
              <input
                type="tel"
                value={createForm.phone}
                onChange={(e) => setCreateForm({ ...createForm, phone: e.target.value })}
                placeholder="+65 9123 4567"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Password * (8+ chars, upper, lower, digit, symbol)
              </label>
              <input
                type="password"
                required
                value={createForm.password}
                onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Role
              </label>
              <select
                value={createForm.role}
                onChange={(e) => setCreateForm({ ...createForm, role: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm capitalize dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="operator">Operator</option>
                <option value="driver">Driver</option>
                <option value="admin">Admin</option>
              </select>
            </div>
          </div>

          {createForm.role === "operator" && areas.length > 0 && (
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-600 dark:text-slate-300">
                Assign Parking Areas
              </label>
              <div className="max-h-40 space-y-2 overflow-y-auto rounded-xl border border-slate-200 p-2.5 dark:border-slate-800">
                {areas.map((a) => {
                  const checked = createForm.area_ids.includes(a.id);
                  return (
                    <label
                      key={a.id}
                      className="flex cursor-pointer items-center justify-between text-xs"
                    >
                      <span>
                        <strong>{a.name}</strong> ({a.code})
                      </span>
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => {
                          setCreateForm((prev) => ({
                            ...prev,
                            area_ids: checked
                              ? prev.area_ids.filter((id) => id !== a.id)
                              : [...prev.area_ids, a.id],
                          }));
                        }}
                        className="h-4 w-4 rounded text-blue-600"
                      />
                    </label>
                  );
                })}
              </div>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={() => setCreateOpen(false)} disabled={creating}>
              Cancel
            </Button>
            <Button type="submit" loading={creating}>
              Create Account
            </Button>
          </div>
        </form>
      </Modal>

      <Modal
        isOpen={Boolean(assignModalUser)}
        onClose={() => setAssignModalUser(null)}
        title={`Assign Parking Areas: ${assignModalUser?.full_name || ""}`}
      >
        <div className="space-y-3">
          {areas.map((a) => {
            const checked = selectedAreaIds.includes(a.id);
            return (
              <label
                key={a.id}
                className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm dark:border-slate-800"
              >
                <span>
                  <strong>{a.name}</strong> ({a.code})
                </span>
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => {
                    setSelectedAreaIds((prev) =>
                      checked ? prev.filter((id) => id !== a.id) : [...prev, a.id]
                    );
                  }}
                  className="h-4 w-4 rounded text-blue-600"
                />
              </label>
            );
          })}
          <div className="flex justify-end gap-2 pt-3">
            <Button variant="outline" onClick={() => setAssignModalUser(null)}>
              Cancel
            </Button>
            <Button onClick={handleSaveAreas}>Save Assignments</Button>
          </div>
        </div>
      </Modal>
    </DashboardLayout>
  );
}
