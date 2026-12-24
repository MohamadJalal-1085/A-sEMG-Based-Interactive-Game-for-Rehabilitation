using System;
using TMPro;
using UnityEngine;

// Shows 3, 2, 1, GO! before a session starts. SessionRunner starts it and is told when it reaches GO.
// It does not know which game is running, so both games use the same script.
public class Countdown : MonoBehaviour
{
    [SerializeField] GameObject panel;      // dark background and the hint, hidden at GO
    [SerializeField] TMP_Text numberText;
    [SerializeField] int startNumber = 3;
    [SerializeField] float goSeconds = 0.8f; // how long "GO!" stays while the game is already running
    [SerializeField] AudioSource audioSource;
    [SerializeField] AudioClip tickClip, goClip;

    Action onGo;
    float timeLeft, hideGoIn;
    int shown;
    bool paused;

    public bool Counting { get; private set; }

    public void Begin(Action whenDone)
    {
        onGo = whenDone;
        timeLeft = startNumber;
        shown = 0;
        paused = false;
        Counting = true;
        panel.SetActive(true);
        numberText.gameObject.SetActive(true);
        ShowNumber();
    }

    public void TogglePause()
    {
        if (!Counting) return;
        paused = !paused;
        numberText.text = paused ? "Paused" : shown.ToString();
    }

    void Update()
    {
        if (Counting)
        {
            if (paused) return;
            timeLeft -= Time.deltaTime;
            if (timeLeft > 0f) ShowNumber();
            else Go();
        }
        else if (hideGoIn > 0f)
        {
            hideGoIn -= Time.deltaTime; // stops during Pause, because the game time stops
            if (hideGoIn <= 0f) numberText.gameObject.SetActive(false);
        }
    }

    void ShowNumber()
    {
        int number = Mathf.CeilToInt(timeLeft);
        if (number == shown) return;
        shown = number;
        numberText.text = number.ToString();
        Play(tickClip);
    }

    void Go()
    {
        Counting = false;
        panel.SetActive(false);
        numberText.text = "GO!";
        hideGoIn = goSeconds;
        Play(goClip);
        onGo?.Invoke();
    }

    void Play(AudioClip clip)
    {
        if (audioSource != null && clip != null) audioSource.PlayOneShot(clip);
    }
}
