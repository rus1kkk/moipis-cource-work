import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth";
import { Layout } from "./pages/Layout";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { WorkDetailPage } from "./pages/WorkDetailPage";
import { WorksPage } from "./pages/WorksPage";
import { WorkflowsPage } from "./pages/WorkflowsPage";
import { UsersPage } from "./pages/UsersPage";
import {
  EquipmentPage,
  FaultsPage,
  PlansPage,
  RegulationsPage,
  ReportsPage,
} from "./pages/CatalogPages";

export function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<Layout />}>
          <Route index element={<DashboardPage />} />
          <Route path="works" element={<WorksPage />} />
          <Route path="works/:id" element={<WorkDetailPage />} />
          <Route path="plans" element={<PlansPage />} />
          <Route path="faults" element={<FaultsPage />} />
          <Route path="equipment" element={<EquipmentPage />} />
          <Route path="regulations" element={<RegulationsPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="workflows" element={<WorkflowsPage />} />
          <Route path="users" element={<UsersPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </AuthProvider>
  );
}
