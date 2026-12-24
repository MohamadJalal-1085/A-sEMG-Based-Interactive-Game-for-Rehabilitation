using UnityEngine;

[CreateAssetMenu(fileName = "CarRacingConfig", menuName = "EMG/Car Racing Config")]
public class CarRacingConfig : ScriptableObject
{
    [Header("Muscle input (fractions of the calibrated maximum)")]
    [Range(0f, 1f)] public float targetEffort = 0.7f; // the dashed line; a goal needs Level at or above it

    [Header("Zones")]
    public float holdSeconds = 1.5f;   // total time above the line needed for one goal
    public float boostSeconds = 5f;    // longest a boost zone can last
    public float restSeconds = 4f;     // guaranteed relax time after every boost zone
    public float leadInSeconds = 3f;   // relax time before the first boost zone

    [Header("Road")]
    public float idleSpeed = 1f;       // road speed at Level 0 (units per second)
    public float maxSpeed = 12f;     // road speed at Level 1

    [Header("Session")]
    public float sessionSeconds = 300f;
    public int pointsPerGoal = 20;
    public int maxComboBonus = 5;

    void OnValidate()
    {
        holdSeconds = Mathf.Clamp(holdSeconds, 0.5f, boostSeconds - 0.5f);
        maxSpeed = Mathf.Max(maxSpeed, idleSpeed + 1f);
    }
}