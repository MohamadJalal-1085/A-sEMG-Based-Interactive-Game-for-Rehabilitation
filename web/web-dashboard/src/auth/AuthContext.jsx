import { createContext, useContext, useState, useEffect } from "react";
import {
  login as apiLogin,
  logout as apiLogout,
  refresh as apiRefresh,
  setAuthFailureHandler,
} from "../services/apiClient.js";

// Create the authentication React Context
const AuthContext = createContext(null);

// ---------------------------------------------------------------------------
// Module-level shared promise for the initial start-up refresh.
//
// WHY THIS IS NEEDED:
// In development, React StrictMode deliberately mounts and unmounts components
// twice to help detect side effects.
// Because SimpleJWT rotates and blacklists refresh tokens upon use, two consecutive
// refresh calls in rapid succession would cause the second call to fail with 401
// (the first call has already rotated and blacklisted the initial token).
// By caching the pending promise in a module-level variable, both StrictMode
// effect runs share the exact same single HTTP request to /api/auth/refresh/.
// ---------------------------------------------------------------------------
let initRefreshPromise = null;

/**
 * Provider component that manages global auth state across the web dashboard.
 */
export function AuthProvider({ children }) {
  // status: "loading" | "authenticated" | "unauthenticated" | "unreachable"
  const [status, setStatus] = useState("loading");
  // user: { id, role } or null
  const [user, setUser] = useState(null);
  // errorMessage: string or null (used for network errors)
  const [errorMessage, setErrorMessage] = useState(null);
  // notice: string or null (informative message, e.g. inactivity logout)
  const [notice, setNotice] = useState(null);

  const clearNotice = () => {
    setNotice(null);
  };

  // Core start-up verification: asks backend for a new access token using the cookie
  const performInitialAuth = () => {
    setStatus("loading");
    setErrorMessage(null);

    // Reuse existing promise if StrictMode runs effect twice
    if (!initRefreshPromise) {
      initRefreshPromise = apiRefresh();
    }

    initRefreshPromise
      .then((data) => {
        setUser({ id: data.user_id, role: data.role });
        setStatus("authenticated");
      })
      .catch((err) => {
        if (err.isNetworkError) {
          setStatus("unreachable");
          setErrorMessage("Cannot reach the server.");
        } else {
          // 401 or invalid token: user is not logged in
          setUser(null);
          setStatus("unauthenticated");
        }
      });
  };

  useEffect(() => {
    // Register callback so apiClient can notify us when an auto-refresh fails with 401
    setAuthFailureHandler(() => {
      setUser(null);
      setStatus("unauthenticated");
    });

    performInitialAuth();

    // Clean up failure handler on unmount
    return () => {
      setAuthFailureHandler(null);
    };
  }, []);

  /**
   * Log in user with username & password, then transition status to "authenticated".
   * Errors are propagated to caller so the UI form can display validation/credentials errors.
   */
  const login = async (username, password) => {
    const data = await apiLogin(username, password);
    setUser({ id: data.user_id, role: data.role });
    setStatus("authenticated");
    setErrorMessage(null);
    setNotice(null);
    return data;
  };

  /**
   * Log out user: clears the backend cookie and access token, resets context state.
   * Optional reason parameter sets notice if "inactivity".
   */
  const logout = async (reason) => {
    try {
      await apiLogout();
    } finally {
      if (reason === "inactivity") {
        setNotice("You were logged out because of inactivity.");
      } else {
        setNotice(null);
      }
      setUser(null);
      setStatus("unauthenticated");
      setErrorMessage(null);
    }
  };

  /**
   * Retry start-up check (for future "Try again" button when server was unreachable).
   */
  const retry = () => {
    initRefreshPromise = null;
    performInitialAuth();
  };

  const value = {
    status,
    user,
    errorMessage,
    notice,
    clearNotice,
    login,
    logout,
    retry,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * Custom hook to access auth state and methods from any dashboard component.
 */
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
