using System;

public class ParkourScore
{
    readonly ParkourConfig config;
    public int Points { get; private set; }
    public int ObstaclesCleared { get; private set; }
    public int ObstaclesTotal { get; private set; }
    public int Combo { get; private set; }
    public int Coins { get; private set; }

    public ParkourScore(ParkourConfig config) { this.config = config; }

    // Coins are a small extra. They do not change the goals or the combo.
    public void AddCoin()
    {
        Coins++;
        Points += config.pointsPerCoin;
    }

    public void Report(bool cleared)
    {
        ObstaclesTotal++;
        if (cleared)
        {
            ObstaclesCleared++;
            Combo++;
            Points += config.pointsPerObstacle + Math.Min(Combo, config.maxComboBonus);
        }
        else
        {
            Combo = 0; // a stumble resets the combo but costs nothing else[cite: 14]
        }
    }
}