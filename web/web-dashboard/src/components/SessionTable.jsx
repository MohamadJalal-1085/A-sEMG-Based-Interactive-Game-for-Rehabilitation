import {
  formatDuration,
  formatPeakForce,
  formatScore,
  formatSessionDateTime,
  formatSessionStatus,
} from "../utils/sessionFormat";
import "./SessionTable.css";

/**
 * Displays a patient's recorded sessions in a responsive, accessible table.
 * Shows an empty-state message when no sessions exist.
 * @param {{ sessions: Array, emptyMessage?: string }} props
 */
export default function SessionTable({
  sessions,
  emptyMessage = "No sessions have been recorded yet",
}) {
  if (!Array.isArray(sessions) || sessions.length === 0) {
    return <p className="session-empty-state">{emptyMessage}</p>;
  }

  return (
    <div className="session-table-wrapper">
      <table className="session-table">
        <caption className="sr-only">Patient session history</caption>
        <thead>
          <tr>
            <th scope="col">Date and time</th>
            <th scope="col">Duration</th>
            <th scope="col">Score</th>
            <th scope="col">Peak force</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          {sessions.map((session) => {
            const statusClass =
              session.status === "completed"
                ? "session-status--completed"
                : session.status === "stopped_early"
                  ? "session-status--stopped"
                  : "session-status--unknown";

            return (
              <tr key={session.session_id}>
                <td>{formatSessionDateTime(session.date_time)}</td>
                <td>{formatDuration(session.duration_seconds)}</td>
                <td className="session-num">{formatScore(session.score)}</td>
                <td className="session-num">
                  {formatPeakForce(session.peak_force)}
                </td>
                <td>
                  <span className={`session-status ${statusClass}`}>
                    {formatSessionStatus(session.status)}
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
