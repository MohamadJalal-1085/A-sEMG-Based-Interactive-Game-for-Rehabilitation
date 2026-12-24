using UnityEngine;

[RequireComponent(typeof(AudioSource))]
public class GameAudioFeedback : MonoBehaviour
{
    [Header("Shared UI & Session Clips")]
    [SerializeField] private AudioClip buttonClickClip;
    [SerializeField] private AudioClip sessionEndClip;

    [Header("Gameplay Clips")]
    [SerializeField] private AudioClip jumpOrBoostClip;
    [SerializeField] private AudioClip scoreOrGoalClip;
    [SerializeField] private AudioClip hitOrMissClip;

    [Range(0f, 1f)]
    [SerializeField] private float sfxVolume = 0.8f;

    private AudioSource audioSource;

    private void Awake()
    {
        audioSource = GetComponent<AudioSource>();
        audioSource.playOnAwake = false;
    }

    public void PlayButtonClick() => PlayClip(buttonClickClip);
    public void PlaySessionEnd() => PlayClip(sessionEndClip);
    public void PlayJumpOrBoost() => PlayClip(jumpOrBoostClip);
    public void PlayScoreOrGoal() => PlayClip(scoreOrGoalClip);
    public void PlayHitOrMiss() => PlayClip(hitOrMissClip);

    private void PlayClip(AudioClip clip)
    {
        if (clip != null && audioSource != null)
        {
            audioSource.PlayOneShot(clip, sfxVolume);
        }
    }
}