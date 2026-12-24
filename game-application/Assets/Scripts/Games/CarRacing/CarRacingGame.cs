using System;
using System.Collections;
using UnityEngine;

public class CarRacingGame : MonoBehaviour, IEnvironment
{
    [SerializeField] CarRacingConfig config;
    [SerializeField] MonoBehaviour signalBehaviour; // the SignalBridge
    [SerializeField] CarHud hud;
    [SerializeField] SpriteRenderer carSprite;
    [SerializeField] AudioSource audioSource;
    [SerializeField] AudioClip goalClip, missClip;

    static readonly string[] Praise = { "Great effort!", "Nice one!", "Well done!", "Keep going!" };

    IMuscleSignalSource signal;
    RacingScore score;
    BoostCycle cycle;
    float timeLeft;
    float nextWarningTime;

    public bool Running { get; private set; }
    public float Speed { get; private set; } // read by RoadScroller
    public float SpeedFraction => Mathf.InverseLerp(config.idleSpeed, config.maxSpeed, Speed); // 0 = slowest, 1 = fastest
    public bool Boosting { get; private set; } // true while the patient holds the line in a boost zone. Read by CarEngineAudio

    public event Action TimerFinished;

    public int Score => score.Points;
    public int GoalsMet => score.GoalsMet;
    public int GoalsTotal => score.GoalsTotal;
    public float ElapsedSeconds => config.sessionSeconds - timeLeft;
    public float PeakLevel => signal.Peak;
    public int BestEffortPercent => Mathf.Min(100, Mathf.RoundToInt(signal.Peak / config.targetEffort * 100f));

    public void Load()
    {
        signal = (IMuscleSignalSource)signalBehaviour;
        score = new RacingScore(config.pointsPerGoal, config.maxComboBonus);
        cycle = new BoostCycle(config.targetEffort, config.holdSeconds, config.boostSeconds, config.restSeconds, config.leadInSeconds);
        timeLeft = config.sessionSeconds;
        Running = false;
        Speed = 0f;
    }

    public void Begin()
    {
        signal.ResetPeak();
        Time.timeScale = 1f;
        Running = true;
    }

    public void Pause() { Running = false; Time.timeScale = 0f; } // freezes the timer and the zones
    public void Resume() { Time.timeScale = 1f; Running = true; }

    public void End()
    {
        Running = false;
        Speed = 0f;
        Time.timeScale = 1f;
    }

    public void ShowMessage(string text) { hud.ShowFeedback(text); }

    void Update()
    {
        if (signal == null) return;

        float level = signal.Level;
        hud.Refresh(level, timeLeft, score.Points, cycle.Phase, cycle.PhaseTimeLeft, cycle.HoldProgress);

        Boosting = Running && cycle.Phase == Phase.Boost && level >= config.targetEffort;

        if (!Running) { Speed = 0f; return; }

        // Proportional control: the road speed follows the latest Level in the same frame.
        Speed = Mathf.Lerp(config.idleSpeed, config.maxSpeed, level);

        timeLeft -= Time.deltaTime;
        if (timeLeft <= 0f)
        {
            timeLeft = 0f;
            Running = false;
            Speed = 0f;
            TimerFinished?.Invoke(); // a boost zone cut off by the timer is not counted
            return;
        }

        switch (cycle.Tick(level, Time.deltaTime))
        {
            case CycleEvent.GoalMet: OnGoal(true); break;
            case CycleEvent.GoalMissed: OnGoal(false); break;
        }

        // UC-05 ALT 5d: warn about a noisy or saturated signal, but keep the session going.
        if (signal.IsAbnormal && Time.time >= nextWarningTime)
        {
            hud.ShowFeedback("Signal problem - check the electrodes");
            nextWarningTime = Time.time + 5f;
        }
    }

    void OnGoal(bool met)
    {
        score.Report(met);
        if (met)
        {
            Play(goalClip);
            hud.ShowFeedback(Praise[UnityEngine.Random.Range(0, Praise.Length)]);
            Flash(new Color(0.4f, 1f, 0.4f));
        }
        else
        {
            Play(missClip);
            hud.ShowFeedback("Almost! Relax, then try again");
            Flash(new Color(1f, 0.75f, 0.35f));
        }
    }

    void Flash(Color c)
    {
        StopAllCoroutines();
        StartCoroutine(FlashRoutine(c));
    }

    IEnumerator FlashRoutine(Color c)
    {
        carSprite.color = c;
        yield return new WaitForSeconds(0.4f);
        carSprite.color = Color.white;
    }

    void Play(AudioClip clip)
    {
        if (audioSource != null && clip != null)
            audioSource.PlayOneShot(clip);
    }

    // Never leave the game frozen after a scene change.
    void OnDestroy() { Time.timeScale = 1f; }
}