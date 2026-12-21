import { useEffect, useRef, useState } from "react";
import "./CredentialsCard.css";

/**
 * One-time credentials screen shown after creating a patient (RAD 3.4.4, Figure 9).
 * @param {{
 *   username: string,
 *   password: string,
 *   patientName: string,
 *   onBackToList: Function,
 *   onCopied?: Function,
 * }} props
 */
export default function CredentialsCard({
  username,
  password,
  patientName,
  onBackToList,
  onCopied,
}) {
  const [showPassword, setShowPassword] = useState(false);
  const [copyStatus, setCopyStatus] = useState(null); // { type: "success" | "error", text: string }

  const titleRef = useRef(null);
  const copyTimerRef = useRef(null);

  // Focus the title when the card appears and reset password visibility.
  useEffect(() => {
    setShowPassword(false);
    setCopyStatus(null);
    titleRef.current?.focus();

    return () => {
      if (copyTimerRef.current) {
        clearTimeout(copyTimerRef.current);
      }
    };
  }, [username, password]);

  const handleCopy = async () => {
    if (copyTimerRef.current) {
      clearTimeout(copyTimerRef.current);
      copyTimerRef.current = null;
    }

    const textToCopy = `Username: ${username}\nPassword: ${password}`;

    try {
      if (!navigator.clipboard || typeof navigator.clipboard.writeText !== "function") {
        throw new Error("Clipboard API unavailable");
      }
      await navigator.clipboard.writeText(textToCopy);
      setCopyStatus({ type: "success", text: "Copied. Paste it somewhere safe." });
      if (typeof onCopied === "function") {
        onCopied();
      }
      copyTimerRef.current = setTimeout(() => {
        setCopyStatus(null);
      }, 3000);
    } catch {
      // Reveal the password so the user can select and copy it manually.
      setShowPassword(true);
      setCopyStatus({
        type: "error",
        text: "Could not copy. Select the text and copy it yourself.",
      });
    }
  };

  return (
    <div className="credentials-screen">
      <div className="credentials-header">
        <span className="credentials-eyebrow">PATIENTS / NEW</span>
        <h1 ref={titleRef} tabIndex={-1} className="credentials-title">
          Patient created
        </h1>
        <p className="credentials-subtitle">
          Share these login details with the patient{patientName ? ` (${patientName})` : ""}.
        </p>
      </div>

      <div className="credentials-card">
        <div className="credentials-grid">
          <div className="credentials-field">
            <label htmlFor="cred-username" className="credentials-label">
              Username
            </label>
            <input
              id="cred-username"
              type="text"
              value={username}
              readOnly
              autoComplete="off"
              className="credentials-input"
            />
          </div>

          <div className="credentials-field">
            <label htmlFor="cred-password" className="credentials-label">
              Password
            </label>
            <div className="password-input-row">
              <input
                id="cred-password"
                type={showPassword ? "text" : "password"}
                value={password}
                readOnly
                autoComplete="off"
                spellCheck={false}
                className="credentials-input"
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-pressed={showPassword}
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="btn-toggle-password"
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="credentials-actions">
        <button type="button" onClick={handleCopy} className="btn-primary">
          Copy
        </button>
        <button type="button" onClick={onBackToList} className="btn-secondary">
          Back to patient list
        </button>
      </div>

      {copyStatus?.type === "success" && (
        <p className="copy-status copy-status--success" role="status">
          {copyStatus.text}
        </p>
      )}
      {copyStatus?.type === "error" && (
        <p className="copy-status copy-status--error" role="alert">
          {copyStatus.text}
        </p>
      )}

      <p className="credentials-warning">
        <strong>Save these now. The password is shown only once and cannot be recovered.</strong>
      </p>
      <p className="credentials-subtext">
        Give them to the patient so they can log in to the game.
      </p>
    </div>
  );
}
