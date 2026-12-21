/**
 * Application configuration module.
 * Exports idle logout and keep-alive intervals with support for Vite environment overrides.
 */

// Parse environment variable with fallback to default if not a valid positive number
function parsePositiveNumber(value, defaultValue) {
  if (value === undefined || value === null || value === "") {
    return defaultValue;
  }
  const parsed = Number(value);
  if (isNaN(parsed) || parsed <= 0) {
    return defaultValue;
  }
  return parsed;
}

// Inactivity logout limit in minutes (default 30 minutes, SDD 3.6)
export const IDLE_MINUTES = parsePositiveNumber(
  import.meta.env.VITE_IDLE_MINUTES,
  30
);

// Keep-alive token check interval in minutes (default 10 minutes)
export const KEEPALIVE_MINUTES = parsePositiveNumber(
  import.meta.env.VITE_KEEPALIVE_MINUTES,
  10
);
