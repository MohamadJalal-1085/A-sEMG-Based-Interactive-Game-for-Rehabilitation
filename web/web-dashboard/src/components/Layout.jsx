import { NavLink, Outlet, useMatch } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import SessionHandler from "../auth/SessionHandler.jsx";
import "./Layout.css";

/**
 * Application layout component providing the sidebar, top bar, and page outlet.
 * Conforms to the black-and-white wireframe style defined in RAD Figure 7.
 */
export default function Layout() {
  const { user, logout } = useAuth();
  const overviewMatch = useMatch("/patients/:id");
  const isPatientOverview = Boolean(
    overviewMatch && overviewMatch.params.id !== "new"
  );

  const handleLogout = async () => {
    try {
      await logout();
      // Redirect to /login is handled by ProtectedRoute as status becomes "unauthenticated"
    } catch {
      // apiClient clears memory token even on network failure
    }
  };

  return (
    <div className="layout-container">
      {/* Session activity and keep-alive monitor */}
      <SessionHandler />

      {/* Left sidebar (desktop) / horizontal top strip (mobile < 700px) */}
      <aside className="layout-sidebar">
        {/* Bordered logo box at the top */}
        <div className="sidebar-logo">EMG REHAB DASHBOARD</div>

        {/* Navigation links */}
        <nav className="sidebar-nav">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              isActive || isPatientOverview
                ? "sidebar-nav-link active"
                : "sidebar-nav-link"
            }
          >
            Patients
          </NavLink>
        </nav>

        {/* Log out button at bottom of sidebar */}
        <button
          type="button"
          onClick={handleLogout}
          className="sidebar-logout-btn"
        >
          Log out
        </button>
      </aside>

      {/* Main content container with top bar and nested page outlet */}
      <div className="layout-content-area">
        {/* Top bar */}
        <header className="layout-top-bar">
          <span className="top-bar-title">EMG Rehab Dashboard</span>
          {/* Note: The backend login response returns { role, user_id } but no personal name,
              so we display the role and ID from useAuth().user without inventing a name. */}
          <div className="top-bar-user-badge">
            Physiotherapist (ID {user?.id ?? "1"})
          </div>
        </header>

        {/* Main page content rendered via nested routing */}
        <main className="layout-main-area">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
