using TMPro;
using UnityEngine;
using UnityEngine.UI;

public class CarHud : MonoBehaviour
{
    [SerializeField] CarRacingConfig config;
    [SerializeField] TMP_Text timerText, scoreText, percentText, feedbackText, zoneText;
    [SerializeField] Slider forceBar, holdBar;
    [SerializeField] RectTransform targetLine; // child of the force bar
    [SerializeField] Color boostColor = new Color(0.1f, 0.6f, 0.2f);
    [SerializeField] Color restColor = new Color(0.15f, 0.35f, 0.7f);

    float hideFeedbackAt;

    void Start()
    {
        // Place the dashed target line at the target effort height on the bar.
        targetLine.anchorMin = new Vector2(0f, config.targetEffort);
        targetLine.anchorMax = new Vector2(1f, config.targetEffort);
        targetLine.anchoredPosition = Vector2.zero;
        feedbackText.text = "";
    }

    public void Refresh(float level, float timeLeft, int score, Phase phase, float phaseTimeLeft, float holdProgress)
    {
        forceBar.value = level;

        int minutes = (int)(timeLeft / 60f);
        int seconds = (int)(timeLeft % 60f);
        timerText.text = $"{minutes:00}:{seconds:00}";
        scoreText.text = score.ToString("000");

        int percent = Mathf.Min(100, Mathf.RoundToInt(level / config.targetEffort * 100f));
        percentText.text = $"{percent}% of target";

        bool boost = phase == Phase.Boost;
        holdBar.gameObject.SetActive(boost);
        holdBar.value = holdProgress;

        zoneText.color = boost ? boostColor : restColor;
        zoneText.text = boost ? "BOOST! Reach the line" : $"Relax... next boost in {Mathf.CeilToInt(phaseTimeLeft)}";

        if (hideFeedbackAt > 0f && Time.time >= hideFeedbackAt)
        {
            feedbackText.text = "";
            hideFeedbackAt = 0f;
        }
    }

    public void ShowFeedback(string message)
    {
        feedbackText.text = message;
        hideFeedbackAt = Time.time + 1.5f;
    }
}