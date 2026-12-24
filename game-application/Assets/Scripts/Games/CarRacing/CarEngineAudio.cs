using UnityEngine;

// The car's two sounds, both looping all the time while only their volume and pitch change:
//   engine - always on while driving, gets higher and louder with the speed
//   boost  - fades in only while the patient holds the line in a boost zone
// It only listens to the game. It never changes the speed, goals or score.
public class CarEngineAudio : MonoBehaviour
{
    [SerializeField] CarRacingGame game;
    [SerializeField] AudioSource engine, boost;

    [Header("Engine")]
    [SerializeField, Range(0f, 1f)] float slowVolume = 0.25f;
    [SerializeField, Range(0f, 1f)] float fastVolume = 0.45f;
    [SerializeField] float slowPitch = 0.7f;
    [SerializeField] float fastPitch = 1.7f;

    [Header("Boost")]
    [SerializeField, Range(0f, 1f)] float boostVolume = 0.5f;

    [SerializeField] float smoothing = 4f; // higher = reacts faster, lower = smoother with a noisy signal

    float speed; // smoothed, 0 = slowest, 1 = fastest

    void Update()
    {
        // Real time, not game time, so the sound also fades out during Pause.
        float step = smoothing * Time.unscaledDeltaTime;
        bool driving = game.Running;

        if (driving) speed = Mathf.MoveTowards(speed, game.SpeedFraction, step);

        engine.pitch = Mathf.Lerp(slowPitch, fastPitch, speed);
        Fade(engine, driving ? Mathf.Lerp(slowVolume, fastVolume, speed) : 0f, step);
        Fade(boost, driving && game.Boosting ? boostVolume : 0f, step);
    }

    static void Fade(AudioSource source, float target, float step)
    {
        source.volume = Mathf.MoveTowards(source.volume, target, step);
    }
}
