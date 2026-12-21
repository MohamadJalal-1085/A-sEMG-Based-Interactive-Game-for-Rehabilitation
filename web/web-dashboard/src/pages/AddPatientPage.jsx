import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import CredentialsCard from "../components/CredentialsCard";
import { createPatient } from "../services/apiClient";
import "./AddPatientPage.css";

const KNOWN_FIELDS = ["name", "age", "target_muscle", "sessions_per_week", "notes"];

/**
 * Validate form values in the browser using the same limits as the backend.
 * Returns an object mapping field names to error messages.
 */
function validatePatientForm(values) {
  const errors = {};

  const trimmedName = values.name.trim();
  if (!trimmedName) {
    errors.name = "Enter the patient's name.";
  } else if (trimmedName.length > 255) {
    errors.name = "The name is too long (255 characters at most).";
  }

  const trimmedAge = values.age.trim();
  if (!trimmedAge) {
    errors.age = "Enter the patient's age.";
  } else if (!/^\d+$/.test(trimmedAge) || Number(trimmedAge) < 1 || Number(trimmedAge) > 120) {
    errors.age = "Age must be a whole number from 1 to 120.";
  }

  const trimmedMuscle = values.target_muscle.trim();
  if (!trimmedMuscle) {
    errors.target_muscle = "Enter the target muscle.";
  } else if (trimmedMuscle.length > 100) {
    errors.target_muscle = "The target muscle is too long (100 characters at most).";
  }

  const trimmedSessions = values.sessions_per_week.trim();
  if (!trimmedSessions) {
    errors.sessions_per_week = "Enter the planned sessions per week.";
  } else if (
    !/^\d+$/.test(trimmedSessions) ||
    Number(trimmedSessions) < 1 ||
    Number(trimmedSessions) > 14
  ) {
    errors.sessions_per_week = "Sessions per week must be a whole number from 1 to 14.";
  }

  if (values.notes.trim().length > 1000) {
    errors.notes = "Notes are too long (1000 characters at most).";
  }

  return errors;
}

/**
 * Add new patient form page (RAD UC-01, RAD section 3.4.4 Figure 8).
 */
export default function AddPatientPage() {
  const navigate = useNavigate();

  const [values, setValues] = useState({
    name: "",
    age: "",
    target_muscle: "",
    sessions_per_week: "",
    notes: "",
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [generalError, setGeneralError] = useState("");
  const [isNetworkError, setIsNetworkError] = useState(false);
  const [submittingMode, setSubmittingMode] = useState(null); // null | "create" | "confirm"
  const [duplicatePatient, setDuplicatePatient] = useState(null);

  // Kept in component memory only; cleared on unmount.
  const [createdCredentials, setCreatedCredentials] = useState(null);
  const [hasCopied, setHasCopied] = useState(false);
  const [showLeaveConfirm, setShowLeaveConfirm] = useState(false);

  const isSubmittingRef = useRef(false);
  const isMountedRef = useRef(true);
  const lastConfirmNewRef = useRef(false);
  const duplicateTitleRef = useRef(null);
  const stayButtonRef = useRef(null);

  const nameRef = useRef(null);
  const ageRef = useRef(null);
  const targetMuscleRef = useRef(null);
  const sessionsRef = useRef(null);
  const notesRef = useRef(null);

  const fieldRefs = {
    name: nameRef,
    age: ageRef,
    target_muscle: targetMuscleRef,
    sessions_per_week: sessionsRef,
    notes: notesRef,
  };

  useEffect(() => {
    isMountedRef.current = true;
    nameRef.current?.focus();

    return () => {
      isMountedRef.current = false;
      setCreatedCredentials(null);
    };
  }, []);

  // Move focus to the duplicate warning title when it appears.
  useEffect(() => {
    if (duplicatePatient) {
      duplicateTitleRef.current?.focus();
    }
  }, [duplicatePatient]);

  // Focus the "Stay" button when the leave confirmation dialog opens.
  useEffect(() => {
    if (showLeaveConfirm) {
      stayButtonRef.current?.focus();
    }
  }, [showLeaveConfirm]);

  // Warn before closing or reloading the tab while credentials are uncopied.
  useEffect(() => {
    if (!createdCredentials || hasCopied) {
      return;
    }

    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };

    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => {
      window.removeEventListener("beforeunload", handleBeforeUnload);
    };
  }, [createdCredentials, hasCopied]);

  const isSubmitting = submittingMode !== null;

  const focusFirstError = (errorsObj) => {
    for (const field of KNOWN_FIELDS) {
      if (errorsObj[field]) {
        fieldRefs[field]?.current?.focus();
        break;
      }
    }
  };

  const handleChange = (field) => (event) => {
    const nextValue = event.target.value;
    setValues((prev) => ({ ...prev, [field]: nextValue }));

    if (fieldErrors[field]) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next[field];
        return next;
      });
    }

    // Clear the duplicate warning if the user edits Name or Age.
    if ((field === "name" || field === "age") && duplicatePatient) {
      setDuplicatePatient(null);
    }
  };

  const submitForm = async (confirmNew = false) => {
    // Ref guard prevents duplicate requests from double-clicks or Enter twice.
    if (isSubmittingRef.current) {
      return;
    }

    lastConfirmNewRef.current = confirmNew;

    const validationErrors = validatePatientForm(values);
    if (Object.keys(validationErrors).length > 0) {
      setFieldErrors(validationErrors);
      setGeneralError("");
      setIsNetworkError(false);
      setDuplicatePatient(null);
      focusFirstError(validationErrors);
      return;
    }

    isSubmittingRef.current = true;
    setSubmittingMode(confirmNew ? "confirm" : "create");
    setFieldErrors({});
    setGeneralError("");
    setIsNetworkError(false);
    setDuplicatePatient(null);

    const payload = {
      name: values.name.trim(),
      age: Number(values.age.trim()),
      target_muscle: values.target_muscle.trim(),
      sessions_per_week: Number(values.sessions_per_week.trim()),
      notes: values.notes.trim(),
    };
    if (confirmNew) {
      payload.confirm_new = true;
    }

    try {
      const data = await createPatient(payload);
      if (!isMountedRef.current) {
        return;
      }
      setCreatedCredentials({
        username: data.credentials.username,
        password: data.credentials.password,
        patientName: data.patient?.name || payload.name,
      });
      setHasCopied(false);
      setShowLeaveConfirm(false);
    } catch (error) {
      if (!isMountedRef.current) {
        return;
      }

      if (error?.isNetworkError) {
        setGeneralError("Cannot reach the server.");
        setIsNetworkError(true);
      } else if (error?.response?.status === 400 && error.response.data?.errors) {
        const serverErrors = error.response.data.errors;
        const mappedErrors = {};
        const unknownMessages = [];

        for (const [key, msg] of Object.entries(serverErrors)) {
          if (KNOWN_FIELDS.includes(key)) {
            mappedErrors[key] = msg;
          } else {
            unknownMessages.push(msg);
          }
        }

        setFieldErrors(mappedErrors);
        if (unknownMessages.length > 0) {
          setGeneralError(unknownMessages.join(" "));
        }
        focusFirstError(mappedErrors);
      } else if (error?.response?.status === 409 && error.response.data?.existing_patient) {
        setDuplicatePatient(error.response.data.existing_patient);
      } else {
        setGeneralError("Something went wrong. Please try again.");
      }
    } finally {
      isSubmittingRef.current = false;
      if (isMountedRef.current) {
        setSubmittingMode(null);
      }
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    submitForm(false);
  };

  const handleBackToList = () => {
    if (hasCopied) {
      setCreatedCredentials(null);
      navigate("/");
    } else {
      setShowLeaveConfirm(true);
    }
  };

  const handleConfirmLeave = () => {
    setShowLeaveConfirm(false);
    setCreatedCredentials(null);
    navigate("/");
  };

  if (createdCredentials) {
    return (
      <div className="add-patient-page">
        <CredentialsCard
          username={createdCredentials.username}
          password={createdCredentials.password}
          patientName={createdCredentials.patientName}
          onBackToList={handleBackToList}
          onCopied={() => setHasCopied(true)}
        />

        {showLeaveConfirm && (
          <div className="leave-confirm-box" role="alertdialog" aria-labelledby="leave-confirm-text">
            <p id="leave-confirm-text" className="leave-confirm-text">
              You haven&apos;t copied the password. It cannot be shown again. Leave anyway?
            </p>
            <div className="leave-confirm-actions">
              <button
                ref={stayButtonRef}
                type="button"
                onClick={() => setShowLeaveConfirm(false)}
                className="btn-secondary"
              >
                Stay
              </button>
              <button
                type="button"
                onClick={handleConfirmLeave}
                className="btn-primary"
              >
                Leave
              </button>
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="add-patient-page">
      <div className="add-patient-header">
        <span className="add-patient-eyebrow">PATIENTS / NEW</span>
        <h1 className="add-patient-title">Add new patient</h1>
      </div>

      {generalError && (
        <div className="add-patient-alert" role="alert">
          <span>{generalError}</span>
          {isNetworkError && (
            <button
              type="button"
              onClick={() => submitForm(lastConfirmNewRef.current)}
              disabled={isSubmitting}
              className="btn-retry-submit"
            >
              Try again
            </button>
          )}
        </div>
      )}

      {duplicatePatient && (
        <div className="duplicate-warning-box" role="alert">
          <h2
            ref={duplicateTitleRef}
            tabIndex={-1}
            className="duplicate-warning-title"
          >
            This patient already exists.
          </h2>
          <p className="duplicate-warning-details">
            Existing patient: {duplicatePatient.name}, age {duplicatePatient.age}, username{" "}
            {duplicatePatient.username}, target muscle {duplicatePatient.target_muscle}.
          </p>
          <div className="duplicate-warning-actions">
            <button
              type="button"
              onClick={() => navigate(`/?highlight=${duplicatePatient.id}`)}
              className="btn-secondary"
            >
              Open existing record
            </button>
            <button
              type="button"
              onClick={() => submitForm(true)}
              disabled={isSubmitting}
              className="btn-primary"
            >
              {submittingMode === "confirm" ? "Creating..." : "Create anyway"}
            </button>
          </div>
          <p className="duplicate-warning-help">
            Choose Create anyway only if this is a different person with the same name and age.
          </p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="add-patient-form" noValidate>
        <div className="form-group">
          <label htmlFor="patient-name" className="form-label">
            Name (required)
          </label>
          <input
            ref={nameRef}
            id="patient-name"
            type="text"
            maxLength={255}
            autoComplete="off"
            readOnly={isSubmitting}
            value={values.name}
            onChange={handleChange("name")}
            aria-invalid={fieldErrors.name ? "true" : undefined}
            aria-describedby={fieldErrors.name ? "patient-name-error" : undefined}
            className={`form-input ${fieldErrors.name ? "form-input--error" : ""}`}
          />
          {fieldErrors.name && (
            <div id="patient-name-error" className="field-error" role="alert">
              {fieldErrors.name}
            </div>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="patient-age" className="form-label">
            Age (required)
          </label>
          <input
            ref={ageRef}
            id="patient-age"
            type="text"
            inputMode="numeric"
            maxLength={3}
            autoComplete="off"
            readOnly={isSubmitting}
            value={values.age}
            onChange={handleChange("age")}
            aria-invalid={fieldErrors.age ? "true" : undefined}
            aria-describedby={fieldErrors.age ? "patient-age-error" : undefined}
            className={`form-input ${fieldErrors.age ? "form-input--error" : ""}`}
          />
          {fieldErrors.age && (
            <div id="patient-age-error" className="field-error" role="alert">
              {fieldErrors.age}
            </div>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="patient-target-muscle" className="form-label">
            Target muscle (required)
          </label>
          <input
            ref={targetMuscleRef}
            id="patient-target-muscle"
            type="text"
            maxLength={100}
            autoComplete="off"
            readOnly={isSubmitting}
            value={values.target_muscle}
            onChange={handleChange("target_muscle")}
            aria-invalid={fieldErrors.target_muscle ? "true" : undefined}
            aria-describedby={
              fieldErrors.target_muscle
                ? "patient-target-muscle-error patient-target-muscle-hint"
                : "patient-target-muscle-hint"
            }
            className={`form-input ${fieldErrors.target_muscle ? "form-input--error" : ""}`}
          />
          <div id="patient-target-muscle-hint" className="field-hint">
            For example: forearm, biceps, quadriceps.
          </div>
          {fieldErrors.target_muscle && (
            <div id="patient-target-muscle-error" className="field-error" role="alert">
              {fieldErrors.target_muscle}
            </div>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="patient-sessions" className="form-label">
            Planned sessions per week (required)
          </label>
          <input
            ref={sessionsRef}
            id="patient-sessions"
            type="text"
            inputMode="numeric"
            maxLength={2}
            autoComplete="off"
            readOnly={isSubmitting}
            value={values.sessions_per_week}
            onChange={handleChange("sessions_per_week")}
            aria-invalid={fieldErrors.sessions_per_week ? "true" : undefined}
            aria-describedby={
              fieldErrors.sessions_per_week ? "patient-sessions-error" : undefined
            }
            className={`form-input ${fieldErrors.sessions_per_week ? "form-input--error" : ""}`}
          />
          {fieldErrors.sessions_per_week && (
            <div id="patient-sessions-error" className="field-error" role="alert">
              {fieldErrors.sessions_per_week}
            </div>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="patient-notes" className="form-label">
            Notes
          </label>
          <textarea
            ref={notesRef}
            id="patient-notes"
            rows={3}
            maxLength={1000}
            readOnly={isSubmitting}
            value={values.notes}
            onChange={handleChange("notes")}
            aria-invalid={fieldErrors.notes ? "true" : undefined}
            aria-describedby={fieldErrors.notes ? "patient-notes-error" : undefined}
            className={`form-textarea ${fieldErrors.notes ? "form-input--error" : ""}`}
          />
          {fieldErrors.notes && (
            <div id="patient-notes-error" className="field-error" role="alert">
              {fieldErrors.notes}
            </div>
          )}
        </div>

        <div className="form-actions">
          <button
            type="submit"
            disabled={isSubmitting}
            className="btn-primary"
          >
            {submittingMode === "create" ? "Creating..." : "Create patient"}
          </button>
          <button
            type="button"
            onClick={() => navigate("/")}
            className="btn-secondary"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
