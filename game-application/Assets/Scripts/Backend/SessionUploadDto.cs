using System;
using UnityEngine;

[Serializable]
public class SessionUploadDto
{
    public string session_id;
    public string date_time;
    public int duration_seconds;
    public int score;
    public float peak_force;
    public string status;

    public static SessionUploadDto FromSessionData(SessionData data)
    {
        float clampedPeak = float.IsNaN(data.peak_force) ? 0f : Mathf.Clamp01(data.peak_force);
        return new SessionUploadDto
        {
            session_id = data.session_id,
            date_time = data.date_time,
            duration_seconds = data.duration_seconds,
            score = data.score,
            peak_force = clampedPeak,
            status = data.status
        };
    }
}
