import { useEffect, useRef } from "react";
import { useAuth } from "./AuthContext.jsx";
import { checkToken } from "../services/apiClient.js";
import { IDLE_MINUTES, KEEPALIVE_MINUTES } from "../config.js";

/**
 * Headless session monitor component that tracks user inactivity and keep-alive pings.
 * Renders nothing (returns null).
 */
export default function SessionHandler() {
  const { logout } = useAuth();

  // Timestamp of the user's latest recorded physical interaction
  const lastActivityRef = useRef(Date.now());
  // Timestamp of the latest keep-alive ping sent to the backend
  const lastPingRef = useRef(Date.now());
  // Flag to guarantee logout("inactivity") is invoked only once
  const loggedOutRef = useRef(false);

  useEffect(() => {
    // -------------------------------------------------------------------------
    // 1. User activity listener: updates lastActivityRef on user interaction.
    // Writing to a ref is lightweight and does not require debouncing or throttling.
    // -------------------------------------------------------------------------
    const handleActivity = () => {
      lastActivityRef.current = Date.now();
    };

    const activityEvents = [
      "mousemove",
      "mousedown",
      "click",
      "keydown",
      "scroll",
      "touchstart",
    ];

    activityEvents.forEach((event) => {
      window.addEventListener(event, handleActivity, { passive: true });
    });

    // -------------------------------------------------------------------------
    // 2. 1-second interval timer.
    // Using Date.now() timestamp comparisons survives OS sleep and background tab throttling.
    // -------------------------------------------------------------------------
    const idleLimitMs = IDLE_MINUTES * 60 * 1000;
    const keepaliveLimitMs = KEEPALIVE_MINUTES * 60 * 1000;

    const intervalId = setInterval(() => {
      const now = Date.now();

      // Check 1: Inactivity timeout
      if (now - lastActivityRef.current >= idleLimitMs) {
        if (!loggedOutRef.current) {
          loggedOutRef.current = true;
          clearInterval(intervalId);
          logout("inactivity");
        }
        return;
      }

      // Check 2: Keep-alive ping
      // WHY KEEP-ALIVE IS NEEDED:
      // The SimpleJWT refresh token has a 30-minute lifetime from its last refresh.
      // An active user viewing a page without navigating or submitting requests
      // would otherwise be abruptly logged out after 30 minutes.
      // If the user has been active since the last ping, checkToken() is called.
      // When the access token expires (15 min), apiClient's response interceptor
      // catches the 401 and calls /api/auth/refresh/ automatically, rotating the refresh token.
      if (
        now - lastPingRef.current >= keepaliveLimitMs &&
        lastActivityRef.current > lastPingRef.current
      ) {
        lastPingRef.current = now;
        // Call checkToken and silently discard any errors without alerting the UI
        checkToken().catch(() => {});
      }
    }, 1000);

    // Cleanup listeners and interval on unmount
    return () => {
      clearInterval(intervalId);
      activityEvents.forEach((event) => {
        window.removeEventListener(event, handleActivity);
      });
    };
  }, [logout]);

  return null;
}
