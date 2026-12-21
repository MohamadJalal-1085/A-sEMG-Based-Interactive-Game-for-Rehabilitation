/**
 * Formatting helpers for the Patient Overview session history table.
 */

const istanbulDateFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "Europe/Istanbul",
});

const istanbulDateTimeFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
  timeZone: "Europe/Istanbul",
});

const scoreFormatter = new Intl.NumberFormat("en-US");

const SESSION_STATUS_LABELS = {
  completed: "Completed",
  stopped_early: "Stopped early",
};

/**
 * Format an ISO 8601 timestamp as dd/mm/yyyy in Europe/Istanbul (for chart X axis).
 * @param {string|null|undefined} dateTime
 * @returns {string}
 */
export function formatSessionDate(dateTime) {
  if (!dateTime) {
    return "—";
  }

  const parsed = new Date(dateTime);
  if (Number.isNaN(parsed.getTime())) {
    return "—";
  }

  return istanbulDateFormatter.format(parsed);
}

/**
 * Format an ISO 8601 timestamp as dd/mm/yyyy, HH:MM in Europe/Istanbul.
 * @param {string|null|undefined} dateTime
 * @returns {string}
 */
export function formatSessionDateTime(dateTime) {
  if (!dateTime) {
    return "—";
  }

  const parsed = new Date(dateTime);
  if (Number.isNaN(parsed.getTime())) {
    return "—";
  }

  return istanbulDateTimeFormatter.format(parsed);
}

/**
 * Format duration in seconds as "12 min 30 s" (or "45 s" if under one minute).
 * @param {number|null|undefined} durationSeconds
 * @returns {string}
 */
export function formatDuration(durationSeconds) {
  if (typeof durationSeconds !== "number" || !Number.isFinite(durationSeconds) || durationSeconds < 0) {
    return "—";
  }

  const total = Math.round(durationSeconds);
  if (total < 60) {
    return `${total} s`;
  }

  const minutes = Math.floor(total / 60);
  const seconds = total % 60;
  return seconds === 0 ? `${minutes} min` : `${minutes} min ${seconds} s`;
}

/**
 * Format peak force (0..1) as a whole percentage, e.g. 0.82 -> "82%".
 * @param {number|null|undefined} peakForce
 * @returns {string}
 */
export function formatPeakForce(peakForce) {
  if (typeof peakForce !== "number" || !Number.isFinite(peakForce)) {
    return "—";
  }

  const clamped = Math.min(1, Math.max(0, peakForce));
  return `${Math.round(clamped * 100)}%`;
}

/**
 * Format session score with thousands separators.
 * @param {number|null|undefined} score
 * @returns {string}
 */
export function formatScore(score) {
  if (typeof score !== "number" || !Number.isFinite(score)) {
    return "—";
  }

  return scoreFormatter.format(score);
}

/**
 * Convert a backend session status code into human-readable text.
 * @param {string|null|undefined} status
 * @returns {string}
 */
export function formatSessionStatus(status) {
  if (!status) {
    return "—";
  }
  return SESSION_STATUS_LABELS[status] || status;
}
