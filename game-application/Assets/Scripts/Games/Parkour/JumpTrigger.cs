using UnityEngine;

// Fires once when the level rises above "high", then stays quiet until the level falls below "low".
// The gap between the two thresholds (hysteresis) stops a noisy signal from firing repeated jumps.
public class JumpTrigger
{
    readonly float high, low;
    bool armed = true;
    public JumpTrigger(float high, float low)
    {
        this.high = high;
        this.low = low;
    }
    // Call every frame with the current level. Returns true on the frame a jump should start.
    public bool Update(float level)
    {
        if (armed && level >= high) { armed = false; return true; }
        if (!armed && level <= low) armed = true;
        return false;
    }
}
