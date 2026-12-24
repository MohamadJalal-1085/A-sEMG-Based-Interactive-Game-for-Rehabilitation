using TMPro;
using UnityEngine;
using UnityEngine.UI;

public class ParkourHud : MonoBehaviour
{
    [SerializeField] ParkourConfig config;
    [SerializeField] TMP_Text timerText;
    [SerializeField] TMP_Text scoreText;
    [SerializeField] TMP_Text percentText;
    [SerializeField] TMP_Text feedbackText;
    [SerializeField] TMP_Text coinText;
    [SerializeField] Slider forceBar;
    [SerializeField] RectTransform targetLine; // child of the force bar[cite: 15]

    float hideFeedbackAt;

    void Start()
    {
        // Place the dashed target line at the target effort height on the bar.[cite: 15]
        targetLine.anchorMin = new Vector2(0f, config.targetEffort);
        targetLine.anchorMax = new Vector2(1f, config.targetEffort);
        targetLine.anchoredPosition = Vector2.zero;
        feedbackText.text = "";
    }

    public void Refresh(float level, float timeLeft, int score)
    {
        forceBar.value = level;
        int minutes = (int)(timeLeft / 60f);
        int seconds = (int)(timeLeft % 60f);
        timerText.text = $"{minutes:00}:{seconds:00}";
        scoreText.text = score.ToString("000");
        int percent = Mathf.Min(100, Mathf.RoundToInt(level / config.targetEffort * 100f));
        percentText.text = $"{percent}% of target";

        if (hideFeedbackAt > 0f && Time.time >= hideFeedbackAt)
        {
            feedbackText.text = "";
            hideFeedbackAt = 0f;
        }
    }

    public void ShowCoins(int coins)
    {
        if (coinText != null) coinText.text = coins.ToString();
    }

    public void ShowFeedback(string message)
    {
        feedbackText.text = message;
        hideFeedbackAt = Time.time + 1.5f;
    }
}