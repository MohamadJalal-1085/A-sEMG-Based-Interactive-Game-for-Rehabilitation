import { Routes, Route, Navigate } from "react-router-dom";
import LoginPage from "./pages/LoginPage.jsx";
import PatientListPage from "./pages/PatientListPage.jsx";
import AddPatientPage from "./pages/AddPatientPage.jsx";
import PatientOverviewPage from "./pages/PatientOverviewPage.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import Layout from "./components/Layout.jsx";

/**
 * App component configuring application routes.
 * - /login: public login page
 * - /: protected layout with nested index route for PatientListPage
 * - *: wildcard redirecting any unknown route to /
 */
function App() {
  return (
    <Routes>
      {/* Public login route */}
      <Route path="/login" element={<LoginPage />} />

      {/* Protected dashboard routes wrapped by ProtectedRoute and Layout */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<PatientListPage />} />
        <Route path="patients/new" element={<AddPatientPage />} />
        <Route path="patients/:id" element={<PatientOverviewPage />} />
      </Route>

      {/* Redirect all unknown paths to home */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
