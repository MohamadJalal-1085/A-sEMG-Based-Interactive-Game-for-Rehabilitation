using System;
using UnityEngine;
using UnityEngine.SceneManagement;

// Temporary stand-in for the SDD Session Manager, so Parkour can be played and tested on its own.[cite: 21]
public class ParkourSessionRunner : MonoBehaviour
{
    [SerializeField] ParkourGame game;
    [SerializeField] MonoBehaviour signalBehaviour;
    [SerializeField] SummaryPanel summary;
    [SerializeField] ParkourHud hud;

    const float CheckpointSeconds = 10f;
    IMuscleSignalSource signal;
    string sessionId;
    DateTime startUtc;
    float nextCheckpoint;
    bool active, paused;

    void Start()
    {
        signal = (IMuscleSignalSource)signalBehaviour;
        LocalSessionStore.RecoverUnfinished(); // SDD 3.7[cite: 21]
        BackendClient.SessionSynced += OnSessionSynced;
        game.TimerFinished += () => Finish("completed");
        game.Load();
        StartSession();
    }

    void StartSession()
    {
        sessionId = Guid.NewGuid().ToString();
        startUtc = DateTime.UtcNow;
        nextCheckpoint = CheckpointSeconds;
        paused = false;
        active = true;
        game.Begin();
    }

    void Update()
    {
        if (!active) return;

        // SDD 3.6: no valid value for 1 s means the sensor is gone. Pause (RAD requires within 2 s).[cite: 21]
        if (!paused && !signal.IsValid) { Pause("Sensor connection lost"); return; }

        if (game.ElapsedSeconds >= nextCheckpoint)
        {
            Save("in_progress", false); // crash protection[cite: 21]
            nextCheckpoint += CheckpointSeconds;
        }
    }

    public void TogglePause() // hook to the Pause button[cite: 21]
    {
        if (!active) return;
        if (paused) { game.Resume(); paused = false; }
        else Pause("Paused");
    }

    void Pause(string message)
    {
        game.Pause();
        paused = true;
        hud.ShowFeedback(message);
    }

    public void StopEarly() // hook to the Stop button[cite: 21]
    {
        if (active) Finish("stopped_early");
    }

    public void PlayAgain() // hook to the "Play again" button[cite: 21]
    {
        SceneManager.LoadScene(SceneManager.GetActiveScene().name);
    }

    void Finish(string status)
    {
        if (!active) return;
        active = false;
        game.End();

        SessionData data = Save(status, true); // saved on the device FIRST — upload comes later[cite: 22]
        if (BackendClient.Instance != null)
            BackendClient.Instance.UploadPending();

        // shown immediately, never waits for the upload[cite: 22]
        summary.Show(data.score, data.duration_seconds, game.ObstaclesCleared, game.ObstaclesTotal,
                     game.BestEffortPercent, true);
    }

    SessionData Save(string status, bool pendingSync)
    {
        var data = new SessionData
        {
            date_time = startUtc.ToString("o"),
            session_id = sessionId,
            duration_seconds = Mathf.RoundToInt(game.ElapsedSeconds),
            peak_force = game.PeakLevel,
            score = game.Score,
            status = status,
            pending_sync = pendingSync
        };
        LocalSessionStore.Save(data);
        return data;
    }

    void OnDestroy()
    {
        BackendClient.SessionSynced -= OnSessionSynced;
    }

    void OnSessionSynced(string syncedSessionId)
    {
        if (!active && syncedSessionId == sessionId && summary != null)
        {
            summary.SetSynced();
            summary.ShowPreviousSessions(sessionId, startUtc.ToString("o")); // 3 earlier sessions
        }
    }
}