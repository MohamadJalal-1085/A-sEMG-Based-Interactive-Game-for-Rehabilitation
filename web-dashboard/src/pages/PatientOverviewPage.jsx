import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import SessionTable from "../components/SessionTable";
import { getPatient, getPatientSessions } from "../services/apiClient";
import { formatDate } from "../utils/patientFormat";
import "./PatientOverviewPage.css";

const SessionCharts = lazy(() => import("../components/SessionCharts"));

/**
 * Build the weekly adherence sentence from the patient record, or return null
 * when either value is missing or not a finite number (so the line is hidden).
 * sessions_this_week counts only COMPLETED sessions in the current Monday-to-Sunday week.
 */
function getWeeklyAdherenceText(patient) {
  const done = patient?.sessions_this_week;
  const planned = patient?.sessions_per_week;
  if (
    typeof done !== "number" ||
    typeof planned !== "number" ||
    !Number.isFinite(done) ||
    !Number.isFinite(planned)
  ) {
    return null;
  }
  const noun = planned === 1 ? "session" : "sessions";
  return `${done} of ${planned} planned ${noun} completed this week`;
}

/**
 * Patient Overview page (Stage 3: patient details, sessions table, date range filter).
 * Fetches GET /api/patients/<id>/ and GET /api/patients/<id>/sessions/ on mount,
 * and reloads only sessions when the date filter is applied or cleared.
 */
export default function PatientOverviewPage() {
  const { id } = useParams();

  // Page-level load state (patient details + initial sessions)
  const [status, setStatus] = useState("loading");
  const [patient, setPatient] = useState(null);
  const [errorMessage, setErrorMessage] = useState("");
  const [reloadCount, setReloadCount] = useState(0);

  // Sessions state (kept in page state so future charts can share it)
  const [sessions, setSessions] = useState([]);
  const [sessionsStatus, setSessionsStatus] = useState("ready");
  const [sessionsError, setSessionsError] = useState("");

  // Date filter inputs vs currently applied filter
  const [fromInput, setFromInput] = useState("");
  const [toInput, setToInput] = useState("");
  const [appliedFilter, setAppliedFilter] = useState({ from: "", to: "" });
  const [filterError, setFilterError] = useState("");

  // Guards against stale session reloads and unmounted updates
  const sessionsRequestRef = useRef(0);
  const activePatientIdRef = useRef(id);

  const handleRetryPage = useCallback(() => {
    setReloadCount((prev) => prev + 1);
  }, []);

  useEffect(() => {
    activePatientIdRef.current = id;
    sessionsRequestRef.current += 1;
    let cancelled = false;

    setFromInput("");
    setToInput("");
    setAppliedFilter({ from: "", to: "" });
    setFilterError("");
    setSessionsStatus("ready");
    setSessionsError("");

    async function loadOverview() {
      setStatus("loading");
      setErrorMessage("");

      try {
        const [patientData, sessionsData] = await Promise.all([
          getPatient(id),
          getPatientSessions(id, { limit: 500 }),
        ]);

        if (cancelled) {
          return;
        }

        setPatient(patientData || null);
        setSessions(Array.isArray(sessionsData) ? sessionsData : []);
        setSessionsStatus("ready");
        setStatus("ready");
      } catch (error) {
        if (cancelled) {
          return;
        }

        if (error?.response?.status === 404) {
          setPatient(null);
          setSessions([]);
          setStatus("not_found");
          return;
        }

        const message = error?.isNetworkError
          ? "Cannot reach the server."
          : "Could not load patient overview.";
        setErrorMessage(message);
        setStatus("error");
      }
    }

    loadOverview();

    // Ignore late responses if the user navigates away or the id changes.
    return () => {
      cancelled = true;
      sessionsRequestRef.current += 1;
    };
  }, [id, reloadCount]);

  const loadFilteredSessions = useCallback(
    async (filter) => {
      const requestId = ++sessionsRequestRef.current;
      const targetId = id;
      setSessionsStatus("loading");
      setSessionsError("");

      const params = { limit: 500 };
      if (filter.from) {
        params.from = filter.from;
      }
      if (filter.to) {
        params.to = filter.to;
      }

      try {
        const sessionsData = await getPatientSessions(targetId, params);
        if (
          requestId !== sessionsRequestRef.current ||
          activePatientIdRef.current !== targetId
        ) {
          return;
        }
        setSessions(Array.isArray(sessionsData) ? sessionsData : []);
        setSessionsStatus("ready");
      } catch (error) {
        if (
          requestId !== sessionsRequestRef.current ||
          activePatientIdRef.current !== targetId
        ) {
          return;
        }

        const backendErrors = error?.response?.data?.errors;
        const firstFieldMsg =
          backendErrors && typeof backendErrors === "object"
            ? Object.values(backendErrors)[0]
            : "";

        const message = error?.isNetworkError
          ? "Cannot reach the server."
          : firstFieldMsg || "Could not load sessions.";
        setSessionsError(message);
        setSessionsStatus("error");
      }
    },
    [id]
  );

  const handleApplyFilter = (event) => {
    event.preventDefault();

    if (fromInput && toInput && fromInput > toInput) {
      setFilterError("From date must be before or equal to To date");
      return;
    }

    setFilterError("");
    const nextFilter = { from: fromInput, to: toInput };
    setAppliedFilter(nextFilter);
    loadFilteredSessions(nextFilter);
  };

  const handleClearFilter = () => {
    setFromInput("");
    setToInput("");
    setFilterError("");
    const emptyFilter = { from: "", to: "" };
    setAppliedFilter(emptyFilter);
    loadFilteredSessions(emptyFilter);
  };

  const hasAppliedFilter = Boolean(appliedFilter.from || appliedFilter.to);
  const weeklyAdherenceText = getWeeklyAdherenceText(patient);
  // Notes are shown only when they are non-empty text after trimming.
  const patientNotes =
    typeof patient?.notes === "string" && patient.notes.trim() !== ""
      ? patient.notes.trim()
      : null;

  return (
    <div className="patient-overview-page">
      <div className="overview-top-bar">
        <Link to="/" className="overview-back-link">
          Back to patients
        </Link>
      </div>

      {status === "loading" && (
        <div className="overview-state-box" role="status">
          Loading patient...
        </div>
      )}

      {status === "not_found" && (
        <div className="overview-state-box overview-not-found" role="alert">
          <h1 className="overview-title">Patient not found</h1>
          <p className="overview-message">
            This patient record could not be found.
          </p>
        </div>
      )}

      {status === "error" && (
        <div className="overview-error-banner" role="alert">
          <span>{errorMessage}</span>
          <button
            type="button"
            onClick={handleRetryPage}
            className="overview-retry-btn"
          >
            Try again
          </button>
        </div>
      )}

      {status === "ready" && patient && (
        <>
          <div className="overview-card">
            <span className="overview-eyebrow">PATIENTS / OVERVIEW</span>
            <h1 className="overview-title">{patient.name}</h1>

            <dl className="overview-details">
              <div className="overview-detail-item">
                <dt>Age</dt>
                <dd>{patient.age}</dd>
              </div>
              <div className="overview-detail-item">
                <dt>Target muscle</dt>
                <dd>{patient.target_muscle}</dd>
              </div>
            </dl>

            {weeklyAdherenceText && (
              <p className="overview-adherence">
                <span className="overview-adherence-label">
                  Weekly adherence:
                </span>{" "}
                {weeklyAdherenceText}
              </p>
            )}

            {patientNotes && (
              <div className="overview-notes">
                <h2 className="overview-notes-label">Notes</h2>
                <p className="overview-notes-text">{patientNotes}</p>
              </div>
            )}
          </div>

          {patient.low_activity === true && (
            <div className="overview-low-activity-banner" role="status">
              <span aria-hidden="true">⚠</span>
              <span>
                Low activity: no session in the last 3 days
                {patient.last_session
                  ? ` (Last session: ${formatDate(patient.last_session)})`
                  : ""}
              </span>
            </div>
          )}

          <section className="overview-sessions-section">
            <h2 className="overview-section-title">Session history</h2>

            <form
              className="session-filter-bar"
              onSubmit={handleApplyFilter}
              noValidate
            >
              <div className="session-filter-field">
                <label htmlFor="session-filter-from">From</label>
                <input
                  id="session-filter-from"
                  type="date"
                  value={fromInput}
                  onChange={(e) => {
                    setFromInput(e.target.value);
                    if (filterError) setFilterError("");
                  }}
                />
              </div>

              <div className="session-filter-field">
                <label htmlFor="session-filter-to">To</label>
                <input
                  id="session-filter-to"
                  type="date"
                  value={toInput}
                  onChange={(e) => {
                    setToInput(e.target.value);
                    if (filterError) setFilterError("");
                  }}
                />
              </div>

              <div className="session-filter-actions">
                <button
                  type="submit"
                  className="btn-filter-apply"
                  disabled={sessionsStatus === "loading"}
                >
                  Apply
                </button>
                <button
                  type="button"
                  className="btn-filter-clear"
                  onClick={handleClearFilter}
                  disabled={sessionsStatus === "loading"}
                >
                  Clear
                </button>
              </div>

              {filterError && (
                <p className="session-filter-error" role="alert">
                  {filterError}
                </p>
              )}
            </form>

            {sessionsStatus === "loading" && (
              <div className="overview-state-box" role="status">
                Loading sessions...
              </div>
            )}

            {sessionsStatus === "error" && (
              <div className="overview-error-banner" role="alert">
                <span>{sessionsError}</span>
                <button
                  type="button"
                  onClick={() => loadFilteredSessions(appliedFilter)}
                  className="overview-retry-btn"
                >
                  Try again
                </button>
              </div>
            )}

            {sessionsStatus === "ready" && (
              <>
                {sessions.length > 0 && (
                  <Suspense
                    fallback={
                      <div className="overview-state-box" role="status">
                        Loading charts...
                      </div>
                    }
                  >
                    <SessionCharts sessions={sessions} />
                  </Suspense>
                )}
                <SessionTable
                  sessions={sessions}
                  emptyMessage={
                    hasAppliedFilter
                      ? "No sessions in this date range"
                      : "No sessions have been recorded yet"
                  }
                />
              </>
            )}
          </section>
        </>
      )}
    </div>
  );
}
