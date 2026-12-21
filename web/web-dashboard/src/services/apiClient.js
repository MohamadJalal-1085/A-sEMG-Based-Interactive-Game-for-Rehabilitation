import axios from "axios";

// ---------------------------------------------------------------------------
// Module-level state: Access token kept in memory only (never in web storage)
// ---------------------------------------------------------------------------
let accessToken = null;

// Optional callback invoked when a refresh attempt fails with 401
let authFailureHandler = null;

// Pending refresh promise shared across concurrent 401 responses
let refreshPromise = null;

/**
 * Update the in-memory access token.
 * @param {string|null} token
 */
export function setAccessToken(token) {
  accessToken = token;
}

/**
 * Retrieve the current in-memory access token.
 * @returns {string|null}
 */
export function getAccessToken() {
  return accessToken;
}

/**
 * Register a callback to be notified when token refresh fails with 401.
 * Allows later stages (e.g. AuthContext) to clear user state and redirect.
 * @param {Function|null} fn
 */
export function setAuthFailureHandler(fn) {
  authFailureHandler = fn;
}

// ---------------------------------------------------------------------------
// Axios instance: relative baseURL leverages the Vite proxy (/api -> backend)
// withCredentials: true ensures HttpOnly cookies (refresh_token) are sent.
// X-Requested-With is required by the backend on cookie-based refresh/logout
// (CSRF protection, SDD 3.5); a cross-site form cannot send this header.
// ---------------------------------------------------------------------------
const apiClient = axios.create({
  baseURL: "",
  withCredentials: true,
  headers: { "X-Requested-With": "XMLHttpRequest" },
});

// Authentication endpoints that must never trigger the refresh-and-retry logic
const AUTH_URLS_NO_RETRY = [
  "/api/auth/login/",
  "/api/auth/refresh/",
  "/api/auth/logout/",
];

// ---------------------------------------------------------------------------
// Request Interceptor: Attach Bearer token if present
// ---------------------------------------------------------------------------
apiClient.interceptors.request.use(
  (config) => {
    // If an access token exists in memory, attach it to Authorization header
    if (accessToken) {
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${accessToken}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ---------------------------------------------------------------------------
// Response Interceptor: Shared 401 refresh, retry once, network error handling
// ---------------------------------------------------------------------------
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    // 1. Network error: server could not be reached (no response or gateway error from proxy)
    const status = error.response?.status;
    if (!error.response || status === 502 || status === 503 || status === 504) {
      error.isNetworkError = true;
      error.message = "Cannot reach the server.";
      return Promise.reject(error);
    }

    const { config, response } = error;
    const requestUrl = config?.url || "";

    // 2. Check if this request is eligible for token refresh
    // - Must be status 401
    // - Must not have already been retried (_retry flag avoids loops)
    // - Must not be one of the auth lifecycle endpoints (avoids infinite loops)
    const isAuthUrl = AUTH_URLS_NO_RETRY.some((url) => requestUrl.includes(url));

    if (response.status === 401 && !config?._retry && !isAuthUrl) {
      config._retry = true;

      // Share a single refresh promise across concurrent failing requests
      if (!refreshPromise) {
        // Backend reads the refresh token from the HttpOnly cookie
        refreshPromise = apiClient
          .post("/api/auth/refresh/")
          .then((res) => {
            const newAccess = res.data?.access;
            if (newAccess) {
              setAccessToken(newAccess);
            }
            return newAccess;
          })
          .catch((refreshErr) => {
            // If the refresh call itself fails with 401, session has expired
            if (refreshErr.response?.status === 401) {
              setAccessToken(null);
              if (typeof authFailureHandler === "function") {
                authFailureHandler();
              }
            }
            throw refreshErr;
          })
          .finally(() => {
            refreshPromise = null;
          });
      }

      try {
        const newAccess = await refreshPromise;
        // Update Authorization header for the retried request
        config.headers = config.headers || {};
        config.headers.Authorization = `Bearer ${newAccess}`;
        return apiClient(config);
      } catch (refreshErr) {
        // Return original rejection so caller receives the 401 error
        return Promise.reject(error);
      }
    }

    return Promise.reject(error);
  }
);

// ---------------------------------------------------------------------------
// Exported API Services
// ---------------------------------------------------------------------------

/**
 * Log in as a physiotherapist, save access token in memory, return { role, user_id }.
 * The web dashboard is for physiotherapists only, so the role is fixed.
 * @param {string} username
 * @param {string} password
 * @returns {Promise<{ role: string, user_id: number }>}
 */
export async function login(username, password) {
  const response = await apiClient.post("/api/auth/login/", {
    username,
    password,
    role: "physiotherapist",
  });

  const { access, role, user_id } = response.data;
  setAccessToken(access);
  return { role, user_id };
}

/**
 * Log out and clear the access token, even if the backend request fails.
 * @returns {Promise<void>}
 */
export async function logout() {
  try {
    await apiClient.post("/api/auth/logout/");
  } finally {
    setAccessToken(null);
  }
}

/**
 * Manually request a refreshed access token and update in-memory state.
 * @returns {Promise<{ role: string, user_id: number }>}
 */
export async function refresh() {
  const response = await apiClient.post("/api/auth/refresh/");
  const { access, role, user_id } = response.data;
  setAccessToken(access);
  return { role, user_id };
}

/**
 * Verify current access token validity with the backend.
 * @returns {Promise<any>}
 */
export async function checkToken() {
  const response = await apiClient.post("/api/auth/check/");
  return response.data;
}

/**
 * Fetch the list of patients assigned to the logged-in physiotherapist.
 * @returns {Promise<Array>}
 */
export async function listPatients() {
  const response = await apiClient.get("/api/patients/");
  return response.data.patients;
}

/**
 * Register a new patient under the logged-in physiotherapist.
 * @param {{ name: string, age: number, target_muscle: string, sessions_per_week: number, notes: string }} data
 * @returns {Promise<{ patient: object, credentials: { username: string, password: string } }>}
 */
export async function createPatient(data) {
  const response = await apiClient.post("/api/patients/", data);
  return response.data;
}

/**
 * Fetch one patient's details by id.
 * @param {string|number} id
 * @returns {Promise<object>}
 */
export async function getPatient(id) {
  const response = await apiClient.get(`/api/patients/${encodeURIComponent(id)}/`);
  return response.data.patient;
}

/**
 * Fetch session history for one patient by id.
 * @param {string|number} id
 * @param {object} [params]
 * @returns {Promise<Array>}
 */
export async function getPatientSessions(id, params) {
  const response = await apiClient.get(
    `/api/patients/${encodeURIComponent(id)}/sessions/`,
    { params }
  );
  return response.data.sessions;
}

export default apiClient;
