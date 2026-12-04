import { useState, useEffect, useCallback } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bell,
  CalendarClock,
  Car,
  ChevronRight,
  Compass,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Moon,
  Radio,
  Search,
  Settings,
  Sun,
  UserCircle,
  Users,
  X,
  CheckCheck,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useTheme } from "../../context/ThemeContext";
import { notificationService } from "../../services/notificationService";
import { formatRelativeTime } from "../../utils/formatters";

const NAV_BY_ROLE = {
  driver: [
    { to: "/driver", label: "Overview", icon: LayoutDashboard, end: true },
    { to: "/find-parking", label: "Find Parking", icon: Compass },
    { to: "/driver/bookings", label: "My Bookings", icon: CalendarClock },
    { to: "/driver/profile", label: "Profile & Security", icon: UserCircle },
  ],
  operator: [
    { to: "/operator", label: "Live Operations", icon: LayoutDashboard, end: true },
    { to: "/operator/sensors", label: "Sensor Health", icon: Radio },
    { to: "/operator/reports", label: "Daily Reports", icon: BarChart3 },
    { to: "/find-parking", label: "Public Map", icon: MapPin },
  ],
  admin: [
    { to: "/admin", label: "Command Center", icon: LayoutDashboard, end: true },
    { to: "/admin/parking", label: "Parking & Slots", icon: MapPin },
    { to: "/admin/sensors", label: "Sensors & Events", icon: Radio },
    { to: "/admin/reservations", label: "Reservations", icon: CalendarClock },
    { to: "/admin/analytics", label: "Analytics & CSV", icon: BarChart3 },
    { to: "/admin/users", label: "Users & Roles", icon: Users },
    { to: "/admin/settings", label: "System Settings", icon: Settings },
  ],
};

export default function DashboardLayout({ title, subtitle, children, actions = null }) {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [quickSearch, setQuickSearch] = useState("");
  const location = useLocation();
  const navigate = useNavigate();

  const navItems = NAV_BY_ROLE[user?.role] || NAV_BY_ROLE.driver;

  const loadNotifications = useCallback(async () => {
    try {
      const res = await notificationService.listNotifications({ limit: 15 });
      setNotifications(res.data?.notifications || []);
      setUnreadCount(res.data?.unread_count || 0);
    } catch {
      // silent
    }
  }, []);

  useEffect(() => {
    loadNotifications();
    const id = setInterval(loadNotifications, 15000);
    return () => clearInterval(id);
  }, [loadNotifications]);

  const handleMarkRead = async (id) => {
    try {
      await notificationService.markRead(id);
      loadNotifications();
    } catch {
      // silent
    }
  };

  const handleMarkAll = async () => {
    try {
      await notificationService.markAllRead();
      loadNotifications();
    } catch {
      // silent
    }
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    if (!quickSearch.trim()) return;
    navigate(`/find-parking?search=${encodeURIComponent(quickSearch.trim())}`);
  };

  const segments = location.pathname.split("/").filter(Boolean);

  return (
    <div className="flex min-h-screen bg-slate-100 dark:bg-slate-950">
      {/* Mobile Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-950/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-[#0f294a] text-slate-200 transition-transform duration-200 lg:static lg:translate-x-0 dark:border-r dark:border-slate-800 dark:bg-slate-900 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Car className="h-4 w-4" />
            </div>
            <div>
              <span className="text-base font-bold text-white">SmartPark</span>
              <span className="block text-[10px] tracking-wider text-blue-200 uppercase">
                {user?.role} Portal
              </span>
            </div>
          </Link>
          <button
            type="button"
            className="rounded-lg p-1 text-slate-300 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-blue-600 text-white shadow-sm"
                      : "text-slate-300 hover:bg-white/10 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="rounded-xl bg-white/5 p-3 text-xs text-slate-300">
            <div className="flex items-center gap-2 font-semibold text-emerald-400">
              <Activity className="h-3.5 w-3.5" /> Near-Real-Time Sync
            </div>
            <p className="mt-1 text-[11px] text-slate-400">
              Polling active every 5s via REST API
            </p>
          </div>
          <button
            type="button"
            onClick={async () => {
              await logout();
              navigate("/login");
            }}
            className="mt-3 flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-slate-300 hover:bg-white/10 hover:text-white"
          >
            <LogOut className="h-4 w-4" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 sm:px-6 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden dark:text-slate-300 dark:hover:bg-slate-800"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>

            <nav className="hidden items-center gap-1.5 text-xs font-medium text-slate-500 sm:flex dark:text-slate-400">
              <Link to="/" className="hover:text-blue-600">
                SmartPark
              </Link>
              {segments.map((seg, idx) => (
                <span key={seg + idx} className="flex items-center gap-1.5 capitalize">
                  <ChevronRight className="h-3.5 w-3.5" />
                  <span className={idx === segments.length - 1 ? "text-slate-900 dark:text-white" : ""}>
                    {seg.replace("-", " ")}
                  </span>
                </span>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <form onSubmit={handleSearchSubmit} className="relative hidden md:block">
              <Search className="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={quickSearch}
                onChange={(e) => setQuickSearch(e.target.value)}
                placeholder="Search parking areas..."
                className="w-56 rounded-xl border border-slate-200 bg-slate-50 py-1.5 pr-3 pl-9 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
              />
            </form>

            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-xl p-2 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setNotifOpen(!notifOpen);
                  setProfileOpen(false);
                }}
                className="relative rounded-xl p-2 text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
                aria-label="Notifications"
              >
                <Bell className="h-5 w-5" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-slate-200 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900">
                  <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800">
                    <span className="text-sm font-semibold text-slate-900 dark:text-white">
                      Notifications ({unreadCount})
                    </span>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={handleMarkAll}
                        className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-700"
                      >
                        <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto dark:divide-slate-800">
                    {notifications.length === 0 ? (
                      <p className="p-6 text-center text-xs text-slate-500">
                        No notifications yet.
                      </p>
                    ) : (
                      notifications.map((n) => (
                        <button
                          key={n.id}
                          type="button"
                          onClick={() => handleMarkRead(n.id)}
                          className={`w-full px-4 py-3 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60 ${
                            !n.is_read ? "bg-blue-50/50 dark:bg-blue-950/20" : ""
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-xs font-semibold text-slate-900 dark:text-white">
                              {n.title}
                            </p>
                            <span className="shrink-0 text-[10px] text-slate-400">
                              {formatRelativeTime(n.created_at)}
                            </span>
                          </div>
                          <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                            {n.message}
                          </p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Profile dropdown */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setProfileOpen(!profileOpen);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2 rounded-xl border border-slate-200 px-2.5 py-1.5 text-left hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                <div className="flex h-7 w-7 items-center justify-center rounded-full bg-blue-600 text-xs font-bold text-white">
                  {(user?.full_name || "U").charAt(0).toUpperCase()}
                </div>
                <div className="hidden text-xs sm:block">
                  <p className="font-semibold text-slate-900 dark:text-white">
                    {user?.full_name}
                  </p>
                  <p className="text-[11px] capitalize text-slate-500">{user?.role}</p>
                </div>
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-48 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl dark:border-slate-800 dark:bg-slate-900">
                  <Link
                    to="/driver/profile"
                    onClick={() => setProfileOpen(false)}
                    className="block rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    Profile & Password
                  </Link>
                  <Link
                    to="/find-parking"
                    onClick={() => setProfileOpen(false)}
                    className="block rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    Browse Parking
                  </Link>
                  <button
                    type="button"
                    onClick={async () => {
                      await logout();
                      navigate("/login");
                    }}
                    className="block w-full rounded-lg px-3 py-2 text-left text-sm text-red-600 hover:bg-red-50 dark:hover:bg-red-950/30"
                  >
                    Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {(title || actions) && (
            <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                {title && (
                  <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                    {title}
                  </h1>
                )}
                {subtitle && (
                  <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>
                )}
              </div>
              {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
