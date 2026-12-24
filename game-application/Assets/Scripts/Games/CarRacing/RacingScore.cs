using System;

public class RacingScore
{
    readonly int pointsPerGoal, maxComboBonus;

    public int Points { get; private set; }
    public int GoalsMet { get; private set; }
    public int GoalsTotal { get; private set; }
    public int Combo { get; private set; }

    public RacingScore(int pointsPerGoal, int maxComboBonus)
    {
        this.pointsPerGoal = pointsPerGoal;
        this.maxComboBonus = maxComboBonus;
    }

    public void Report(bool met)
    {
        GoalsTotal++;
        if (met)
        {
            GoalsMet++;
            Combo++;
            Points += pointsPerGoal + Math.Min(Combo, maxComboBonus);
        }
        else
        {
            Combo = 0; // a miss resets the combo but costs nothing else
        }
    }
}