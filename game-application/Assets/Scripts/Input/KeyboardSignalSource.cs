using UnityEngine;
public class KeyboardSignalSource : MonoBehaviour, IMuscleSignalSource
{
    [SerializeField] KeyCode key = KeyCode.Space;
    [SerializeField] float riseSpeed = 4f;   // how fast the fake contraction builds up (per second)
    [SerializeField] float fallSpeed = 3f;   // how fast it relaxes (per second)
    float level, peak;
    public float Level => level;
    public float Peak => peak;
    public bool IsValid => true;
    public bool IsAbnormal => false;
    public void ResetPeak() { peak = 0f; }
    void Update()
    {
        bool held = Input.GetKey(key);
        float speed = held ? riseSpeed : fallSpeed;
        // A real muscle does not jump from 0 to 1 instantly, so the value ramps.
        level = Mathf.MoveTowards(level, held ? 1f : 0f, speed * Time.unscaledDeltaTime);
        if (level > peak) peak = level;
    }
}
