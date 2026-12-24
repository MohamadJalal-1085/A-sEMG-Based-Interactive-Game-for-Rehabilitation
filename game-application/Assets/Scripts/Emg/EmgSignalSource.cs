// EmgSignalSource.cs - the bridge between the EMG board and the games.
// It implements IMuscleSignalSource (the only interface Parkour and Car Racing read), so no game script changes.
//
//   Level   = the board's calibrated percent / 100  (0 = relaxed, 1 = your calibrated full squeeze)
//   IsValid = false when no 'A' line arrived for staleSeconds (cable pulled, stream stopped, board resetting)
//
// The calibration is done by the board (rest + 3 hard squeezes), so Unity needs no Calibrator.
// Put this on the same GameObject as ONE EmgSerialSource (or EmgFakeSource) and the PersistentSignal script.
using EmgGame;
using UnityEngine;

[DefaultExecutionOrder(-90)]
public class EmgSignalSource : MonoBehaviour, IMuscleSignalSource
{
    [SerializeField] EmgSource source;          // leave empty: found on the same GameObject
    [SerializeField] float staleSeconds = 1f;   // SDD 3.6: no data for 1 s means the sensor is lost

    float level, peak;
    float lastDataTime = -1000f;

    public float Level => level;
    public float Peak => peak;
    public bool IsValid => source != null && Time.unscaledTime - lastDataTime < staleSeconds;
    public bool IsAbnormal => false;
    public void ResetPeak() { peak = 0f; }

    public EmgSource Source => source;
    public bool Calibrated => source != null && source.Parser.Calibrated;

    void Awake()
    {
        if (source == null) source = GetComponent<EmgSource>();
        Attach(source);
    }

    public void Attach(EmgSource s)
    {
        if (source != null) source.Parser.Activation -= OnActivation;
        source = s;
        if (source != null) source.Parser.Activation += OnActivation;
    }

    void OnActivation(int percent, bool muscleOn, float envelope)
    {
        level = Mathf.Clamp01(percent / 100f);
        if (level > peak) peak = level;
        lastDataTime = Time.unscaledTime;
    }

    void OnDestroy()
    {
        if (source != null) source.Parser.Activation -= OnActivation;
    }
}
