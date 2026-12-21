/**
 * Formatting helpers for the Patient List table.
 */

const istanbulDateFormatter = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "Europe/Istanbul",
});

const STATUS_LABELS = {
  complete: "Complete",
  on_track: "On track",
  behind: "Behind",
};

/**
 * Format an ISO 8601 timestamp as dd/mm/yyyy in the Europe/Istanbul time zone.
 * Returns "No sessions yet" when lastSession is null or invalid.
 * @param {string|null} lastSession
 * @returns {string}
 */
export function formatDate(lastSession) {
  if (!lastSession) {
    return "No sessions yet";
  }

  const parsed = new Date(lastSession);
  if (Number.isNaN(parsed.getTime())) {
    return "No sessions yet";
  }

  return istanbulDateFormatter.format(parsed);
}

/**
 * Convert a backend status code into its display label.
 * Any unknown value is returned as received.
 * @param {string} status
 * @returns {string}
 */
export function statusLabel(status) {
  return STATUS_LABELS[status] || status;
}

/**
 * Normalize text for search matching: trim, collapse spaces, and lower-case.
 * @param {string} text
 * @returns {string}
 */
function normalizeSearchText(text) {
  return String(text || "")
    .trim()
    .replace(/\s+/g, " ")
    .toLowerCase();
}

/**
 * Return true if the patient's normalized name or username contains the
 * normalized query. An empty query matches all patients.
 * @param {{ name?: string, username?: string }} patient
 * @param {string} query
 * @returns {boolean}
 */
export function matchesSearch(patient, query) {
  const normalizedQuery = normalizeSearchText(query);
  if (!normalizedQuery) {
    return true;
  }

  const normalizedName = normalizeSearchText(patient?.name);
  const normalizedUsername = normalizeSearchText(patient?.username);
  return (
    normalizedName.includes(normalizedQuery) ||
    normalizedUsername.includes(normalizedQuery)
  );
}
