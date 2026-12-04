import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import ToastContainer from "./components/common/ToastContainer";

import HomePage from "./pages/public/HomePage";
import FindParkingPage from "./pages/public/FindParkingPage";
import ParkingDetailsPage from "./pages/public/ParkingDetailsPage";

import LoginPage from "./pages/auth/LoginPage";
import RegisterPage from "./pages/auth/RegisterPage";
import VerifyOtpPage from "./pages/auth/VerifyOtpPage";
import ForgotPasswordPage from "./pages/auth/ForgotPasswordPage";
import ResetPasswordPage from "./pages/auth/ResetPasswordPage";

import DriverDashboardPage from "./pages/driver/DriverDashboardPage";
import DriverBookingsPage from "./pages/driver/DriverBookingsPage";
import DriverProfilePage from "./pages/driver/DriverProfilePage";

import OperatorDashboardPage from "./pages/operator/OperatorDashboardPage";
import OperatorSensorsPage from "./pages/operator/OperatorSensorsPage";
import OperatorReportsPage from "./pages/operator/OperatorReportsPage";

import AdminDashboardPage from "./pages/admin/AdminDashboardPage";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import AdminParkingPage from "./pages/admin/AdminParkingPage";
import AdminSensorsPage from "./pages/admin/AdminSensorsPage";
import AdminReservationsPage from "./pages/admin/AdminReservationsPage";
import AdminAnalyticsPage from "./pages/admin/AdminAnalyticsPage";
import AdminSettingsPage from "./pages/admin/AdminSettingsPage";

import NotFoundPage from "./pages/errors/NotFoundPage";
import UnauthorizedPage from "./pages/errors/UnauthorizedPage";

function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading, isAuthenticated } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 dark:bg-slate-950">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user?.role)) {
    return <Navigate to="/unauthorized" replace />;
  }

  return children;
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              {/* Public */}
              <Route path="/" element={<HomePage />} />
              <Route path="/find-parking" element={<FindParkingPage />} />
              <Route path="/parking/:id" element={<ParkingDetailsPage />} />

              {/* Auth */}
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/verify-otp" element={<VerifyOtpPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />

              {/* Driver Portal */}
              <Route
                path="/driver"
                element={
                  <ProtectedRoute allowedRoles={["driver", "admin", "operator"]}>
                    <DriverDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/driver/bookings"
                element={
                  <ProtectedRoute allowedRoles={["driver", "admin", "operator"]}>
                    <DriverBookingsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/driver/profile"
                element={
                  <ProtectedRoute allowedRoles={["driver", "admin", "operator"]}>
                    <DriverProfilePage />
                  </ProtectedRoute>
                }
              />

              {/* Operator Portal */}
              <Route
                path="/operator"
                element={
                  <ProtectedRoute allowedRoles={["operator", "admin"]}>
                    <OperatorDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/operator/sensors"
                element={
                  <ProtectedRoute allowedRoles={["operator", "admin"]}>
                    <OperatorSensorsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/operator/reports"
                element={
                  <ProtectedRoute allowedRoles={["operator", "admin"]}>
                    <OperatorReportsPage />
                  </ProtectedRoute>
                }
              />

              {/* Admin Portal */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/users"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminUsersPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/parking"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminParkingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/sensors"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminSensorsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/reservations"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminReservationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/analytics"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminAnalyticsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/settings"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminSettingsPage />
                  </ProtectedRoute>
                }
              />

              {/* Errors */}
              <Route path="/unauthorized" element={<UnauthorizedPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
            <ToastContainer />
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
