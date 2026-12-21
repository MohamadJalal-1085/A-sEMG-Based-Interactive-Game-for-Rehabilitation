import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";

/**
 * Route guard that protects pages requiring authentication.
 * Checks the current auth status from AuthContext before rendering children.
 */
export default function ProtectedRoute({ children }) {
  const { status, errorMessage, retry } = useAuth();

  // 1. While checking start-up session, show loading text
  if (status === "loading") {
    return <div>Loading...</div>;
  }

  // 2. If not authenticated, redirect to /login
  if (status === "unauthenticated") {
    return <Navigate to="/login" replace />;
  }

  // 3. If backend is unreachable, stay on current page and show error with Try again button
  if (status === "unreachable") {
    return (
      <div style={{ padding: "2rem", fontFamily: "sans-serif" }}>
        <p style={{ color: "red", fontWeight: "bold" }}>
          {errorMessage || "Cannot reach the server."}
        </p>
        <button onClick={retry} style={{ padding: "0.5rem 1rem", cursor: "pointer" }}>
          Try again
        </button>
      </div>
    );
  }

  // 4. Authenticated: render the protected page content
  return children;
}
