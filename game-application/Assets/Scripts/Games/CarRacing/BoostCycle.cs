public enum Phase { Rest, Boost }
public enum CycleEvent { None, BoostStarted, GoalMet, GoalMissed }

// Alternates a relax zone and a boost zone. Judges one goal per boost zone.
// Time above the target line is added up, so a noisy signal cannot reset the progress.
public class BoostCycle
{
    readonly float target, holdSeconds, boostSeconds, restSeconds;

    public Phase Phase { get; private set; }
    public float PhaseTimeLeft { get; private set; }
    public float Hold { get; private set; }
    public float HoldProgress { get { return Hold >= holdSeconds ? 1f : Hold / holdSeconds; } }

    public BoostCycle(float target, float holdSeconds, float boostSeconds, float restSeconds, float leadInSeconds)
    {
        this.target = target;
        this.holdSeconds = holdSeconds;
        this.boostSeconds = boostSeconds;
        this.restSeconds = restSeconds;
        Phase = Phase.Rest;
        PhaseTimeLeft = leadInSeconds;
    }

    // Call every frame while the game is running. Returns what happened in this frame.
    public CycleEvent Tick(float level, float dt)
    {
        PhaseTimeLeft -= dt;

        if (Phase == Phase.Rest)
        {
            if (PhaseTimeLeft > 0f) return CycleEvent.None;
            Phase = Phase.Boost;
            PhaseTimeLeft = boostSeconds;
            Hold = 0f;
            return CycleEvent.BoostStarted;
        }

        if (level >= target) Hold += dt;
        if (Hold >= holdSeconds) { StartRest(); return CycleEvent.GoalMet; } // ends the zone early
        if (PhaseTimeLeft <= 0f) { StartRest(); return CycleEvent.GoalMissed; }

        return CycleEvent.None;
    }

    void StartRest()
    {
        Phase = Phase.Rest;
        PhaseTimeLeft = restSeconds;
        Hold = 0f;
    }
}