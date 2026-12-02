import "./PatientListPage.css";

/**
 * Patient List page placeholder.
 * Conforms to RAD section 3.4.4, Figure 7 (patient list mockup).
 */
export default function PatientListPage() {
  return (
    <div className="patient-list-page">
      {/* Top title and action bar (RAD section 3.4.4, Figure 7 (patient list mockup)) */}
      <div className="patient-header">
        <div>
          <span className="patient-eyebrow">PATIENTS</span>
          <h1 className="patient-title">My Patients</h1>
        </div>
        <button
          type="button"
          disabled
          title="Available in a later stage"
          className="btn-add-patient"
        >
          Add new patient
        </button>
      </div>

      {/* Disabled search input */}
      <div className="patient-search-bar">
        <label htmlFor="patient-search" className="search-label">
          Search
        </label>
        <input
          id="patient-search"
          type="text"
          placeholder="Search by name or ID..."
          disabled
          className="search-input"
        />
      </div>

      {/* Patient table frame */}
      <div className="patient-table-wrapper">
        <table className="patient-table">
          <thead>
            <tr>
              <th>Patient</th>
              <th>Last session</th>
              <th>This week</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colSpan={4} className="no-patients-cell">
                No patients yet.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
