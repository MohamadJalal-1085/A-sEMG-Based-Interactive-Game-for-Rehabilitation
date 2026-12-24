using System;
using UnityEngine;


public class ParkourGame : MonoBehaviour, IEnvironment
{
    [SerializeField] ParkourConfig config;
    [SerializeField] MonoBehaviour signalBehaviour;
    [SerializeField] ObstacleSpawner spawner;
    [SerializeField] ParkourHud hud;
    [SerializeField] AudioSource audioSource;
    [SerializeField] AudioClip clearClip, stumbleClip, coinClip;

    static readonly string[] Praise = { "Great effort!", "Nice jump!", "Well done!", "Keep going!" };
    IMuscleSignalSource signal;
    ParkourScore score;
    float timeLeft;
    float nextWarningTime;

    public bool Running { get; private set; }
    public event Action TimerFinished;
    public int Score => score.Points;
    public int ObstaclesCleared => score.ObstaclesCleared;
    public int ObstaclesTotal => score.ObstaclesTotal;
    public float ElapsedSeconds => config.sessionSeconds - timeLeft;
    public float PeakLevel => signal.Peak;
    public int BestEffortPercent => Mathf.Min(100, Mathf.RoundToInt(signal.Peak / config.targetEffort * 100f));

    public int GoalsMet => score.ObstaclesCleared;
    public int GoalsTotal => score.ObstaclesTotal;
    public void ShowMessage(string text) { hud.ShowFeedback(text); }

    public void Load()
    {
        signal = (IMuscleSignalSource)signalBehaviour;
        score = new ParkourScore(config);
        timeLeft = config.sessionSeconds;
        Running = false;
        if (hud != null) hud.ShowCoins(0);
    }

    public void Begin()
    {
        signal.ResetPeak();
        Time.timeScale = 1f;
        Running = true;
        spawner.StartSpawning();
    }

    public void Pause() { Running = false; Time.timeScale = 0f; }
    public void Resume() { Time.timeScale = 1f; Running = true; }
    public void End()
    {
        Running = false;
        spawner.StopSpawning();
        Time.timeScale = 1f;
    }

    void Update()
    {
        if (signal == null || hud == null) return; // Added safety check for hud
        hud.Refresh(signal.Level, timeLeft, score.Points);
        if (!Running) return;

        timeLeft -= Time.deltaTime;
        if (timeLeft <= 0f)
        {
            timeLeft = 0f;
            Running = false;
            TimerFinished?.Invoke();
            return;
        }

        if (signal.IsAbnormal && Time.time >= nextWarningTime)
        {
            hud.ShowFeedback("Signal problem - check the electrodes");
            nextWarningTime = Time.time + 5f;
        }
    }
    public void ReportObstacle(bool cleared)
    {
        score.Report(cleared);
        if (cleared)
        {
            Play(clearClip);
            hud.ShowFeedback(Praise[UnityEngine.Random.Range(0, Praise.Length)]);
        }
        else
        {
            Play(stumbleClip);
            hud.ShowFeedback("Almost! Relax and try again");
        }
    }

    // Called by a coin when the player touches it.
    public void CollectCoin()
    {
        score.AddCoin();
        hud.ShowCoins(score.Coins);
        Play(coinClip);
    }

    void Play(AudioClip clip)
    {
        if (audioSource != null && clip != null) audioSource.PlayOneShot(clip);
    }

    void OnDestroy() { Time.timeScale = 1f; }
}