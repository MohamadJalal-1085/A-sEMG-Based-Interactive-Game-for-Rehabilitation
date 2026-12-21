import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import StatusBadge from "../components/StatusBadge";
import { listPatients } from "../services/apiClient";
import { formatDate, matchesSearch } from "../utils/patientFormat";
import "./PatientListPage.css";

/**
 * Patient List page ("My Patients").
 * Conforms to RAD section 3.4.4, Figure 7 (patient list mockup) and UC-07 step 2.
 */
export default function PatientListPage() {
  const [status, setStatus] = useState("loading");
  const [patients, setPatients] = useState([]);
  const [errorMessage, setErrorMessage] = useState("");
  const [searchText, setSearchText] = useState("");
  const [highlightedPatient, setHighlightedPatient] = useState(null);

  const [searchParams, setSearchParams] = useSearchParams();

  // Guards against stale responses (e.g. StrictMode double-mount or rapid Refresh)
  // and prevents state updates after unmount.
  const requestCounterRef = useRef(0);
  const isMountedRef = useRef(true);
  const searchInputRef = useRef(null);
  const rowRefs = useRef({});

  const loadPatients = useCallback(async () => {
    const requestId = ++requestCounterRef.current;
    setStatus("loading");
    setErrorMessage("");

    try {
      const data = await listPatients();
      if (!isMountedRef.current || requestId !== requestCounterRef.current) {
        return;
      }
      setPatients(Array.isArray(data) ? data : []);
      setStatus("ready");
    } catch (error) {
      if (!isMountedRef.current || requestId !== requestCounterRef.current) {
        return;
      }
      const message = error?.isNetworkError
        ? "Cannot reach the server."
        : "Could not load patients.";
      setErrorMessage(message);
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    loadPatients();
    return () => {
      isMountedRef.current = false;
    };
  }, [loadPatients]);

  // Apply and strip the ?highlight=<id> query parameter once the list is ready.
  useEffect(() => {
    if (status !== "ready" || !searchParams.has("highlight")) {
      return;
    }

    const rawHighlight = searchParams.get("highlight") || "";
    const highlightId = /^[1-9]\d*$/.test(rawHighlight) ? Number(rawHighlight) : null;

    const nextParams = new URLSearchParams(searchParams);
    nextParams.delete("highlight");
    setSearchParams(nextParams, { replace: true });

    if (highlightId === null) {
      return;
    }

    const match = patients.find((patient) => patient.id === highlightId);
    if (!match) {
      return;
    }

    setHighlightedPatient({ id: match.id, name: match.name });
    setSearchText((prev) => (prev.trim() && !matchesSearch(match, prev) ? "" : prev));
  }, [status, patients, searchParams, setSearchParams]);

  // Scroll the highlighted row into view when it is set.
  useEffect(() => {
    if (!highlightedPatient) {
      return;
    }
    const rowEl = rowRefs.current[highlightedPatient.id];
    if (rowEl && typeof rowEl.scrollIntoView === "function") {
      const prefersReducedMotion =
        typeof window !== "undefined" &&
        window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      rowEl.scrollIntoView({
        block: "center",
        behavior: prefersReducedMotion ? "auto" : "smooth",
      });
    }
  }, [highlightedPatient]);

  const isSearchEnabled = status === "ready" && patients.length > 0;
  const hasActiveSearch = searchText.trim().length > 0;

  // Filter in the browser while preserving the server's order.
  const filteredPatients = useMemo(() => {
    if (!hasActiveSearch) {
      return patients;
    }
    return patients.filter((patient) => matchesSearch(patient, searchText));
  }, [patients, searchText, hasActiveSearch]);

  const handleRefresh = () => {
    setHighlightedPatient(null);
    loadPatients();
  };

  const handleSearchChange = (event) => {
    setSearchText(event.target.value);
    if (highlightedPatient) {
      setHighlightedPatient(null);
    }
  };

  const handleClearSearch = () => {
    setSearchText("");
    setHighlightedPatient(null);
    searchInputRef.current?.focus();
  };

  const handleSearchKeyDown = (event) => {
    if (event.key === "Escape" && searchText) {
      setSearchText("");
      setHighlightedPatient(null);
    }
  };

  return (
    <div className="patient-list-page">
      {/* Top title and action bar (RAD section 3.4.4, Figure 7 (patient list mockup)) */}
      <div className="patient-header">
        <div>
          <span className="patient-eyebrow">PATIENTS</span>
          <h1 className="patient-title">My Patients</h1>
        </div>
        <div className="patient-actions">
          <button
            type="button"
            onClick={handleRefresh}
            disabled={status === "loading"}
            className="btn-refresh"
          >
            Refresh
          </button>
          <Link to="/patients/new" className="btn-add-patient">
            Add new patient
          </Link>
        </div>
      </div>

      {/* Search bar */}
      <div className="patient-search-bar">
        <label htmlFor="patient-search" className="search-label">
          Search
        </label>
        <input
          ref={searchInputRef}
          id="patient-search"
          type="text"
          autoComplete="off"
          maxLength={100}
          placeholder="Search by name or username..."
          value={searchText}
          onChange={handleSearchChange}
          onKeyDown={handleSearchKeyDown}
          disabled={!isSearchEnabled}
          className="search-input"
        />
        {isSearchEnabled && hasActiveSearch && filteredPatients.length > 0 && (
          <span className="search-count" aria-live="polite">
            Showing {filteredPatients.length} of {patients.length} patients
          </span>
        )}
      </div>

      {/* Error banner above the table frame */}
      {status === "error" && (
        <div className="patient-error-banner" role="alert">
          <span>{errorMessage}</span>
          <button type="button" onClick={loadPatients} className="btn-retry">
            Try again
          </button>
        </div>
      )}

      {/* Existing record highlight banner */}
      {highlightedPatient && (
        <div className="patient-highlight-banner" role="status">
          <span>This is the existing record for {highlightedPatient.name}.</span>
          <button
            type="button"
            onClick={() => setHighlightedPatient(null)}
            className="btn-dismiss"
          >
            Dismiss
          </button>
        </div>
      )}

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
            {status === "loading" && (
              <tr>
                <td colSpan={4} className="loading-cell" role="status">
                  Loading patients...
                </td>
              </tr>
            )}

            {status === "ready" && patients.length === 0 && (
              <tr>
                <td colSpan={4} className="no-patients-cell">
                  <p className="no-patients-text">No patients yet.</p>
                  <Link to="/patients/new" className="btn-empty-add-patient">
                    Add new patient
                  </Link>
                </td>
              </tr>
            )}

            {status === "ready" &&
              patients.length > 0 &&
              hasActiveSearch &&
              filteredPatients.length === 0 && (
                <tr>
                  <td colSpan={4} className="no-match-cell" role="status">
                    <span>No patients match your search.</span>{" "}
                    <button
                      type="button"
                      onClick={handleClearSearch}
                      className="btn-clear-search"
                    >
                      Clear search
                    </button>
                  </td>
                </tr>
              )}

            {status !== "loading" &&
              filteredPatients.map((patient) => {
                const isLowActivity = patient.low_activity === true;
                const isHighlighted = highlightedPatient?.id === patient.id;
                const rowClassName = [
                  isLowActivity ? "patient-row--low-activity" : "",
                  isHighlighted ? "patient-row--highlight" : "",
                ]
                  .filter(Boolean)
                  .join(" ");

                return (
                  <tr
                    key={patient.id}
                    ref={(el) => {
                      if (el) {
                        rowRefs.current[patient.id] = el;
                      } else {
                        delete rowRefs.current[patient.id];
                      }
                    }}
                    className={rowClassName || undefined}
                  >
                    <td>
                      <Link
                        to={`/patients/${patient.id}`}
                        className="patient-name-link"
                      >
                        <div className="patient-name">{patient.name}</div>
                        <div className="patient-username">{patient.username}</div>
                      </Link>
                    </td>
                    <td>{formatDate(patient.last_session)}</td>
                    <td>
                      {patient.sessions_this_week} / {patient.sessions_per_week}
                    </td>
                    <td>
                      <StatusBadge status={patient.status} />
                      {isLowActivity && (
                        <div
                          className="low-activity-warning"
                          title="No session in the last 3 days."
                        >
                          <span aria-hidden="true">⚠</span>{" "}
                          <span>Low activity</span>
                          <span className="sr-only"> No session in the last 3 days.</span>
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
          </tbody>
        </table>
      </div>

      {status === "ready" && patients.length > 0 && (
        <p className="patient-legend">
          Status shows the progress of the current week (Monday to Sunday). Low activity means no
          session in the last 3 days.
        </p>
      )}
    </div>
  );
}
