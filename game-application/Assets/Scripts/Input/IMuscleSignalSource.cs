using UnityEngine;

public interface IMuscleSignalSource
{
    float Level { get; }      // normalized contraction: 0 = relaxed, 1 = calibrated maximum
    float Peak { get; }       // highest Level seen since ResetPeak()
    bool IsValid { get; }     // false when no fresh data arrived recently (sensor lost)
    bool IsAbnormal { get; }  // true when the signal is saturated or out of range
    void ResetPeak();
}