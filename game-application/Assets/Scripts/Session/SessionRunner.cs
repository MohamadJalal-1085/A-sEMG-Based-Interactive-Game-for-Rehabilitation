using System;
using UnityEngine;
using UnityEngine.SceneManagement;

// Temporary stand-in for the SDD Session Manager. Works with any IEnvironment.
public class SessionRunner : MonoBehaviour
{
    [SerializeField] MonoBehaviour environmentBehaviour; // the game: implements IEnvironment
    [SerializeField] MonoBehaviour signalBehaviour;      // the SignalBridge
    [SerializeField] SummaryPanel summary;
    [SerializeField] Countdown countdown;                // optional: 3-2-1 before the session starts
    [SerializeField] string menuScene = "MainMenu";

    const float CheckpointSeconds = 10f;

    IEnvironment env;
    IMuscleSignalSource signal;
    string sessionId;
    DateTime startUtc;
    float nextCheckpoint;
    bool active, paused;

    bool CountingDown => countdown != null && countdown.Counting;

    void Start()
    {
        env = (IEnvironment)environmentBehaviour;
        signal = (IMuscleSignalSource)signalBehaviour;

        LocalSessionStore.RecoverUnfinished(); // SDD 3.7 (harmless if the menu already did it)
        BackendClient.SessionSynced += OnSessionSynced;

        env.TimerFinished += OnTimerFinished;
        env.Load();

        // The session (timer, score, saved data) starts only when the countdown reaches GO.
        if (countdown != null) countdown.Begin(StartSession);
        else StartSession();
    }

    void OnDestroy()
    {
        BackendClient.SessionSynced -= OnSessionSynced;
        if (env != null) env.TimerFinished -= OnTimerFinished;
    }

    void OnSessionSynced(string syncedSessionId)
    {
        if (!active && syncedSessionId == sessionId && summary != null)
        {
            summary.SetSynced();
            summary.ShowPreviousSessions(sessionId, startUtc.ToString("o")); // 3 earlier sessions
        }
    }

    void OnTimerFinished() { Finish("completed"); }

    void StartSession()
    {
        sessionId = Guid.NewGuid().ToString();
        startUtc = DateTime.UtcNow;
        nextCheckpoint = CheckpointSeconds;
        paused = false;
        active = true;
        env.Begin();
    }

    void Update()
    {
        if (!active) return;

        // SDD 3.6: no valid value for 1 s means the sensor is gone. Pause (RAD requires within 2 s).
        if (!paused && !signal.IsValid) { Pause("Sensor connection lost"); return; }

        if (env.ElapsedSeconds >= nextCheckpoint) // crash protection
        {
            Save("in_progress", false);
            nextCheckpoint += CheckpointSeconds;
        }
    }

    public void TogglePause() // hook to the Pause button
    {
        if (CountingDown) { countdown.TogglePause(); return; }
        if (!active) return;
        if (paused) { env.Resume(); paused = false; }
        else Pause("Paused");
    }

    void Pause(string message)
    {
        env.Pause();
        paused = true;
        env.ShowMessage(message);
    }

    public void StopEarly() // hook to the Stop button
    {
        if (CountingDown) { BackToMenu(); return; } // nothing played yet, so there is nothing to save
        if (active) Finish("stopped_early");
    }

    public void PlayAgain() // hook to "Play again"
    {
        SceneManager.LoadScene(SceneManager.GetActiveScene().name);
    }

    public void BackToMenu() // hook to "Main menu"
    {
        SceneManager.LoadScene(menuScene);
    }

    void Finish(string status)
    {
        if (!active) return;
        active = false;
        env.End();

        SessionData data = Save(status, true); // saved on the device FIRST; upload comes later
        if (BackendClient.Instance != null)
            BackendClient.Instance.UploadPending();
        summary.Show(data.score, data.duration_seconds, env.GoalsMet, env.GoalsTotal,
            env.BestEffortPercent, true); // shown immediately, never waits for the upload
    }

    SessionData Save(string status, bool pendingSync)
    {
        var data = new SessionData
        {
            session_id = sessionId,
            date_time = startUtc.ToString("o"),
            duration_seconds = Mathf.RoundToInt(env.ElapsedSeconds),
            score = env.Score,
            peak_force = env.PeakLevel,
            status = status,
            pending_sync = pendingSync
        };
        LocalSessionStore.Save(data);
        return data;
    }
}