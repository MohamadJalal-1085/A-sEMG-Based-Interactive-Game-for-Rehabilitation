import { useState, useRef, useEffect } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import "./LoginPage.css";

/**
 * Login page component for the EMG Rehab web dashboard.
 * Implements the black and white wireframe design from RAD Figure 6.
 */
export default function LoginPage() {
  const { status, errorMessage: networkError, notice, clearNotice, login, retry } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [isNetworkError, setIsNetworkError] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const usernameInputRef = useRef(null);

  // Focus the username field when the page opens
  useEffect(() => {
    usernameInputRef.current?.focus();
  }, []);

  // 1. If already authenticated, redirect to home (/)
  if (status === "authenticated") {
    return <Navigate to="/" replace />;
  }

  // 2. If checking session on start-up, show loading
  if (status === "loading") {
    return (
      <div className="login-page-container">
        <p>Loading...</p>
      </div>
    );
  }

  // 3. If server is unreachable on start-up, show error and Try again button
  if (status === "unreachable") {
    return (
      <div className="login-page-container">
        <div className="login-card" style={{ textAlign: "center" }}>
          <p style={{ color: "#9b1c1c", fontWeight: "bold", marginBottom: "1rem" }}>
            {networkError || "Cannot reach the server."}
          </p>
          <button
            onClick={retry}
            className="login-btn"
            style={{ width: "auto", padding: "0.5rem 1.5rem" }}
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  // Helper to clear errors when the user types
  const handleUsernameChange = (e) => {
    setUsername(e.target.value);
    if (errorMessage) {
      setErrorMessage("");
      setIsNetworkError(false);
    }
    if (notice) {
      clearNotice();
    }
  };

  const handlePasswordChange = (e) => {
    setPassword(e.target.value);
    if (errorMessage) {
      setErrorMessage("");
      setIsNetworkError(false);
    }
    if (notice) {
      clearNotice();
    }
  };

  // Submit credentials to authenticate
  const executeLogin = async (userToSubmit, passToSubmit) => {
    if (notice) {
      clearNotice();
    }
    setErrorMessage("");
    setIsNetworkError(false);
    setSubmitting(true);

    try {
      await login(userToSubmit.trim(), passToSubmit);
      // Status transitions to "authenticated", which triggers the redirect to /
    } catch (err) {
      if (err.isNetworkError) {
        // Backend offline / network unreachable: keep field values, allow retry
        setIsNetworkError(true);
        setErrorMessage("Cannot reach the server.");
      } else if (
        err.response &&
        (err.response.status === 401 ||
          err.response.status === 429 ||
          err.response.status === 400)
      ) {
        // Backend authentication rejection: display exact detail, clear only password
        const detailMsg =
          err.response.data?.detail || "Invalid username or password.";
        setErrorMessage(detailMsg);
        setPassword("");
      } else {
        // Generic fallback error
        setErrorMessage("Something went wrong. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    executeLogin(username, password);
  };

  const handleRetry = () => {
    executeLogin(username, password);
  };

  // Button is disabled while submitting or if username (trimmed) or password is empty
  const isButtonDisabled = submitting || !username.trim() || !password;

  return (
    <div className="login-page-container">
      <div className="login-card">
        {/* Simple bordered logo box (RAD Figure 6) */}
        <div className="login-logo-box">EMG REHAB DASHBOARD</div>

        {/* Heading and subtitle */}
        <h1 className="login-title">Welcome back</h1>
        <p className="login-subtitle">Log in to continue</p>

        {/* Calm information notice box (e.g. Inactivity logout) */}
        {!errorMessage && notice && (
          <div className="login-notice-box" role="status">
            <p className="login-notice-text">{notice}</p>
          </div>
        )}

        {/* Login form */}
        <form onSubmit={handleSubmit} className="login-form">
          {/* Username field */}
          <div className="login-field-group">
            <label htmlFor="login-username" className="login-label">
              Username
            </label>
            <input
              id="login-username"
              ref={usernameInputRef}
              type="text"
              className="login-input"
              value={username}
              onChange={handleUsernameChange}
              autoComplete="username"
              disabled={submitting}
              autoFocus
            />
          </div>

          {/* Password field */}
          <div className="login-field-group">
            <label htmlFor="login-password" className="login-label">
              Password
            </label>
            <input
              id="login-password"
              type="password"
              className="login-input"
              value={password}
              onChange={handlePasswordChange}
              autoComplete="current-password"
              disabled={submitting}
            />
          </div>

          {/* Red error alert box */}
          {errorMessage && (
            <div className="login-error-box" role="alert">
              <p className="login-error-text">{errorMessage}</p>
              {isNetworkError && (
                <button
                  type="button"
                  onClick={handleRetry}
                  className="login-retry-btn"
                  disabled={submitting}
                >
                  Try again
                </button>
              )}
            </div>
          )}

          {/* Full-width black submit button */}
          <button
            type="submit"
            className="login-btn"
            disabled={isButtonDisabled}
          >
            {submitting ? "Logging in..." : "Log in"}
          </button>
        </form>
      </div>
    </div>
  );
}
