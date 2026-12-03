import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./auth/AuthProvider";
import { RequireRole } from "./auth/RequireRole";
import { Layout } from "./components/Layout";
import { AdminBookingsPage } from "./pages/AdminBookingsPage";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { AdminServicesPage } from "./pages/AdminServicesPage";
import { AdminUsersPage } from "./pages/AdminUsersPage";
import { BookingCreatePage } from "./pages/BookingCreatePage";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { MyBookingsPage } from "./pages/MyBookingsPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ServiceDetailPage } from "./pages/ServiceDetailPage";
import { ServicesPage } from "./pages/ServicesPage";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Navigate to="/services" replace />} />

            {/* Public catalogue */}
            <Route path="services" element={<ServicesPage />} />
            <Route path="services/:id" element={<ServiceDetailPage />} />

            {/* Account */}
            <Route path="login" element={<LoginPage />} />
            <Route path="register" element={<RegisterPage />} />

            {/* Customer */}
            <Route
              path="dashboard"
              element={
                <RequireRole role="CUSTOMER">
                  <DashboardPage />
                </RequireRole>
              }
            />
            <Route
              path="bookings"
              element={
                <RequireRole role="CUSTOMER">
                  <MyBookingsPage />
                </RequireRole>
              }
            />
            <Route
              path="bookings/new"
              element={
                <RequireRole role="CUSTOMER">
                  <BookingCreatePage />
                </RequireRole>
              }
            />

            {/* Admin */}
            <Route
              path="admin"
              element={
                <RequireRole role="ADMIN">
                  <AdminDashboardPage />
                </RequireRole>
              }
            />
            <Route
              path="admin/services"
              element={
                <RequireRole role="ADMIN">
                  <AdminServicesPage />
                </RequireRole>
              }
            />
            <Route
              path="admin/bookings"
              element={
                <RequireRole role="ADMIN">
                  <AdminBookingsPage />
                </RequireRole>
              }
            />
            <Route
              path="admin/users"
              element={
                <RequireRole role="ADMIN">
                  <AdminUsersPage />
                </RequireRole>
              }
            />

            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
