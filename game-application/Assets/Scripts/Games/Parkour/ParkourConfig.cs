using UnityEngine;
[CreateAssetMenu(fileName = "ParkourConfig", menuName = "EMG/Parkour Config")]
public class ParkourConfig : ScriptableObject
{
    [Header("Muscle input (fractions of the calibrated maximum)")]
    [Range(0f, 1f)] public float jumpThreshold = 0.6f;    // contract above this to jump
    [Range(0f, 1f)] public float rearmThreshold = 0.3f;   // relax below this before the next jump
    [Range(0f, 1f)] public float targetEffort = 0.8f;     // therapy target shown on the force bar
    [Header("Movement")]
    public float runSpeed = 5f;        // how fast obstacles approach (units per second)
    public float jumpVelocity = 8f;
    public float gravityScale = 2f;
    [Header("Obstacles")]
    public float obstacleWidth = 0.6f;
    public float obstacleHeight = 0.7f;
    public float minGapSeconds = 3f;          // minimum time between obstacles = guaranteed rest
    public float maxExtraGapSeconds = 2f;     // random extra time added to each gap
    [Header("Coins")]
    public int pointsPerCoin = 2;
    [Range(0f, 1f)] public float coinChance = 0.6f; // how many obstacles have coins above them: 0 = none, 1 = all
    [Header("Session")]
    public float sessionSeconds = 300f;
    public int pointsPerObstacle = 10;
    public int maxComboBonus = 5;
    void OnValidate()
    {
        rearmThreshold = Mathf.Min(rearmThreshold, jumpThreshold - 0.05f);
    }
}