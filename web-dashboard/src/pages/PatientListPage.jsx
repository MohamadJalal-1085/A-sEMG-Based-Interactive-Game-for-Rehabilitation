import { useState } from "react";
import { useAuth } from "../auth/AuthContext.jsx";
import {
  checkToken,
  refresh,
  getAccessToken,
} from "../services/apiClient.js";
import { IDLE_MINUTES, KEEPALIVE_MINUTES } from "../config.js";
import "./PatientListPage.css";

/**
 * Placeholder for the Patient List page.
 * Implements the layout specified in RAD Figure 7 and retains the temporary diagnostic demo panel.
 */
export default function PatientListPage() {
  const { status: authStatus, user, logout: authLogout } = useAuth();

  const [loading, setLoading] = useState(false);
  const [lastData, setLastData] = useState(null);
  const [lastStatus, setLastStatus] = useState(null);
  const [lastError, setLastError] = useState(null);

  // Clear previous results before an action
  const resetOutput = () => {
    setLastData(null);
    setLastStatus(null);
    setLastError(null);
  };

  // Helper to extract response status and error message
  const handleApiError = (err) => {
    if (err.isNetworkError) {
      setLastError(err.message);
      setLastStatus(err.response?.status || "Network Error");
    } else {
      const status = err.response?.status || "Unknown";
      const message =
        err.response?.data?.detail || err.response?.data?.message || err.message;
      setLastStatus(status);
      setLastError(typeof message === "object" ? JSON.stringify(message) : message);
    }
  };

  // 1. Check token action (calls apiClient directly to verify in-memory token)
  const handleCheckToken = async () => {
    resetOutput();
    setLoading(true);
    try {
      const data = await checkToken();
      setLastStatus(200);
      setLastData(data);
    } catch (err) {
      handleApiError(err);
    } finally {
      setLoading(false);
    }
  };

  // 2. Refresh action (calls apiClient directly to verify token rotation)
  const handleRefresh = async () => {
    resetOutput();
    setLoading(true);
    try {
      const data = await refresh();
      setLastStatus(200);
      setLastData(data);
    } catch (err) {
      handleApiError(err);
    } finally {
      setLoading(false);
    }
  };

  // 3. Logout action (wired to AuthContext; redirect to /login happens via status change)
  const handleLogout = async () => {
    resetOutput();
    setLoading(true);
    try {
      await authLogout();
    } catch (err) {
      handleApiError(err);
    } finally {
      setLoading(false);
    }
  };

  const hasAccessToken = Boolean(getAccessToken());

  return (
    <div className="patient-list-page">
      {/* Top title and action bar (RAD Figure 7) */}
      <div className="patient-header">
        <div>
          <span className="patient-eyebrow">PATIENTS</span>
          <h1 className="patient-title">My Patients</h1>
        </div>
        <button
          type="button"
          disabled
          title="Available in a later stage"
          className="btn-add-patient"
        >
          Add new patient
        </button>
      </div>

      {/* Disabled search input */}
      <div className="patient-search-bar">
        <label htmlFor="patient-search" className="search-label">
          Search
        </label>
        <input
          id="patient-search"
          type="text"
          placeholder="Search by name or ID..."
          disabled
          className="search-input"
        />
      </div>

      {/* Patient table frame */}
      <div className="patient-table-wrapper">
        <table className="patient-table">
          <thead>
            <tr>
              <th>Patient</th>
              <th>Last session</th>
              <th>This week</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colSpan={4} className="no-patients-cell">
                No patients yet.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      {/* TEMPORARY - remove later */}
      <div
        style={{
          marginTop: "2rem",
          padding: "1.5rem",
          border: "1px dashed #888",
          borderRadius: "8px",
          backgroundColor: "#f9f9f9",
        }}
      >
        <h3>API Client Demo Panel</h3>
        <p style={{ fontSize: "0.9rem", color: "#666", marginBottom: "1rem" }}>
          Test the API Client authentication lifecycle and interceptors.
        </p>

        {/* Global Auth State Display */}
        <div
          style={{
            marginBottom: "1.5rem",
            padding: "0.75rem",
            backgroundColor: "#fff",
            border: "1px solid #ddd",
            borderRadius: "4px",
          }}
        >
          <p style={{ margin: "0.25rem 0", fontWeight: "bold" }}>
            Auth status: {authStatus}
          </p>
          <p style={{ margin: "0.25rem 0" }}>
            User: {user ? `${user.role} (id: ${user.id})` : "none"}
          </p>
          <p style={{ margin: "0.25rem 0", color: "#555" }}>
            Idle limit: {IDLE_MINUTES} minutes
          </p>
          <p style={{ margin: "0.25rem 0", color: "#555" }}>
            Keep-alive ping: every {KEEPALIVE_MINUTES} minutes
          </p>
        </div>

        {/* Action Buttons */}
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1.5rem" }}>
          <button
            onClick={handleCheckToken}
            disabled={loading}
            style={{ padding: "0.5rem 1rem", cursor: loading ? "not-allowed" : "pointer" }}
          >
            Check token
          </button>
          <button
            onClick={handleRefresh}
            disabled={loading}
            style={{ padding: "0.5rem 1rem", cursor: loading ? "not-allowed" : "pointer" }}
          >
            Refresh now
          </button>
          <button
            onClick={handleLogout}
            disabled={loading}
            style={{ padding: "0.5rem 1rem", cursor: loading ? "not-allowed" : "pointer" }}
          >
            Logout
          </button>
        </div>

        {/* Access token in memory indicator */}
        <p style={{ fontWeight: "bold", margin: "0.5rem 0" }}>
          Access token in memory: {hasAccessToken ? "yes" : "no"}
        </p>

        {/* Result display */}
        {lastStatus !== null && (
          <p style={{ margin: "0.5rem 0" }}>
            <strong>HTTP Status:</strong> {lastStatus}
          </p>
        )}

        {lastData && (
          <div style={{ marginTop: "0.5rem" }}>
            <strong>Returned Data:</strong>
            <pre
              style={{
                backgroundColor: "#eef",
                padding: "0.5rem",
                borderRadius: "4px",
                overflowX: "auto",
              }}
            >
              {JSON.stringify(lastData, null, 2)}
            </pre>
          </div>
        )}

        {lastError && (
          <div style={{ marginTop: "0.5rem" }}>
            <strong style={{ color: "red" }}>Error Message:</strong>
            <pre
              style={{
                backgroundColor: "#fee",
                color: "#c00",
                padding: "0.5rem",
                borderRadius: "4px",
                overflowX: "auto",
              }}
            >
              {lastError}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
