using System;

[Serializable]
public class SessionData
{
    public string session_id;       // GUID created when session starts (prevents duplicate uploads)[cite: 18]
    public string date_time;        // start time, ISO 8601, UTC[cite: 18]
    public int duration_seconds;
    public int score;
    public float peak_force;        // fraction of calibrated maximum[cite: 18]
    public string status;           // "in_progress", "completed" or "stopped_early"[cite: 18]
    public bool pending_sync;       // true until backend confirms upload[cite: 18]
}