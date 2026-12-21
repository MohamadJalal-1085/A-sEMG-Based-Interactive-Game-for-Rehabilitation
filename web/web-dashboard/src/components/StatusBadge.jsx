import { statusLabel } from "../utils/patientFormat";
import "./StatusBadge.css";

const BADGE_CONFIG = {
  complete: { kind: "complete", symbol: "✓" },
  on_track: { kind: "on_track", symbol: "→" },
  behind: { kind: "behind", symbol: "!" },
};

/**
 * Pill badge displaying a patient's weekly progress status.
 * Every known status includes both a decorative symbol and visible text.
 * @param {{ status: string }} props
 */
export default function StatusBadge({ status }) {
  const config = BADGE_CONFIG[status] || { kind: "unknown", symbol: null };
  const label = statusLabel(status);

  return (
    <span className={`status-badge status-badge--${config.kind}`}>
      {config.symbol && <span aria-hidden="true">{config.symbol}</span>}
      <span>{label}</span>
    </span>
  );
}
