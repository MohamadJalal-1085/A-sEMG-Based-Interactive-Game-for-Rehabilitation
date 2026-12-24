using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

public class SummaryPanel : MonoBehaviour
{
    [SerializeField] GameObject root; // the whole panel — keep it inactive in the scene
    [SerializeField] TMP_Text scoreText, durationText, goalsText, effortText, noteText;

    // Optional. If left empty, a small "Previous sessions" card is built at runtime
    // next to the panel (copying noteText's font), so no scene change is needed.
    [SerializeField] TMP_Text historyText;

    const int HistoryCount = 3;
    bool historyRequested;
    GameObject historyCard;

    public void Show(int score, int seconds, int cleared, int total,
                     int bestEffortPercent, bool syncPending)
    {
        if (root != null)
            root.SetActive(true);

        if (scoreText != null)
            scoreText.text = $"Score: {score:N0}";

        if (durationText != null)
            durationText.text = $"Duration: {seconds / 60:00}:{seconds % 60:00}";

        if (goalsText != null)
            goalsText.text = $"Goals Cleared: {cleared} of {total}";

        if (effortText != null)
            effortText.text = $"Best Effort: {bestEffortPercent}%";

        if (noteText != null)
            noteText.text = syncPending ? "Note: Syncing is pending" : "Note: Synced";
    }

    public void SetSynced()
    {
        if (noteText != null)
            noteText.text = "Note: Synced";
    }

    // Called after the session just played was uploaded. Asks the backend for the latest
    // sessions and shows the 3 before this one. Any failure leaves the normal page as it is.
    public void ShowPreviousSessions(string currentSessionId, string currentDateTime)
    {
        if (historyRequested || BackendClient.Instance == null) return;
        historyRequested = true;

        BackendClient.Instance.FetchRecentSessions(HistoryCount + 1, sessions =>
        {
            if (this == null) return; // the scene was left before the answer came back
            try
            {
                FillHistory(sessions, currentSessionId, currentDateTime);
            }
            catch (Exception e)
            {
                Debug.LogWarning("Could not show previous sessions: " + e.Message);
                if (historyCard != null) historyCard.SetActive(false);
            }
        });
    }

    void FillHistory(List<BackendClient.RecentSession> sessions, string currentSessionId, string currentDateTime)
    {
        if (sessions == null || sessions.Count == 0) return;

        var earlier = new List<BackendClient.RecentSession>();
        foreach (var s in sessions)
        {
            if (IsCurrentSession(s, currentSessionId, currentDateTime)) continue;
            earlier.Add(s);
            if (earlier.Count == HistoryCount) break;
        }
        if (earlier.Count == 0) return;

        TMP_Text target = historyText != null ? historyText : BuildHistoryCard();
        if (target == null) return;

        var sb = new StringBuilder("<b>Previous sessions</b>\n");
        foreach (var s in earlier)
        {
            float peak = float.IsNaN(s.peak_force) ? 0f : Mathf.Clamp01(s.peak_force);
            sb.Append($"\n{FormatDate(s.date_time)}\nScore: {s.score:N0}   Peak force: {Mathf.RoundToInt(peak * 100f)}%\n");
        }

        target.text = sb.ToString();
        if (historyCard != null) historyCard.SetActive(true);
        else target.gameObject.SetActive(true);
    }

    static bool IsCurrentSession(BackendClient.RecentSession s, string currentId, string currentDateTime)
    {
        if (!string.IsNullOrEmpty(s.session_id) && !string.IsNullOrEmpty(currentId))
            return s.session_id == currentId;

        // No id in the answer: compare start times (the server may change the precision).
        if (TryParseDate(s.date_time, out DateTime a) && TryParseDate(currentDateTime, out DateTime b))
            return Math.Abs((a - b).TotalSeconds) < 1.0;

        return s.date_time == currentDateTime;
    }

    static bool TryParseDate(string text, out DateTime value)
    {
        return DateTime.TryParse(text, CultureInfo.InvariantCulture,
            DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out value);
    }

    static string FormatDate(string text)
    {
        if (TryParseDate(text, out DateTime utc))
            return utc.ToLocalTime().ToString("dd MMM yyyy, HH:mm", CultureInfo.InvariantCulture);
        return string.IsNullOrEmpty(text) ? "Unknown date" : text;
    }

    // A card at the right edge of the screen (the panel itself is 900 wide and already full).
    // Anchored to the edge, so it also fits narrower 3:2 and 16:10 laptop screens.
    TMP_Text BuildHistoryCard()
    {
        if (historyCard != null) return historyCard.GetComponentInChildren<TMP_Text>(true);
        if (root == null || noteText == null) return null;

        historyCard = new GameObject("PreviousSessionsCard", typeof(RectTransform), typeof(Image));
        historyCard.transform.SetParent(root.transform, false);
        var cardRect = (RectTransform)historyCard.transform;
        cardRect.anchorMin = cardRect.anchorMax = new Vector2(1f, 0.5f);
        cardRect.pivot = new Vector2(1f, 0.5f);
        cardRect.anchoredPosition = new Vector2(-24f, 0f);
        cardRect.sizeDelta = new Vector2(400f, 400f);
        var bg = historyCard.GetComponent<Image>();
        bg.color = new Color(0f, 0f, 0f, 0.6f);
        bg.raycastTarget = false;

        TMP_Text text = Instantiate(noteText, historyCard.transform, false);
        text.name = "PreviousSessionsText";
        var textRect = text.rectTransform;
        textRect.anchorMin = Vector2.zero;
        textRect.anchorMax = Vector2.one;
        textRect.pivot = new Vector2(0.5f, 0.5f);
        textRect.offsetMin = new Vector2(20f, 20f);
        textRect.offsetMax = new Vector2(-20f, -20f);
        text.enableAutoSizing = true;
        text.fontSizeMin = 14f;
        text.fontSizeMax = 30f;
        text.alignment = TextAlignmentOptions.TopLeft;
        text.richText = true;
        text.raycastTarget = false;
        text.gameObject.SetActive(true);

        historyCard.SetActive(false);
        return text;
    }
}
