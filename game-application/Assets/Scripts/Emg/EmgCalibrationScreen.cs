// EmgCalibrationScreen.cs - the calibration panel of the MainMenu scene.
//  - shows the cues from the board (relax / squeeze hard / ready / too weak) in big text
//  - shows the 3 squeezes as dots, so the patient sees how many are left
//  - has a Calibrate button
//  - keeps the game start buttons switched off until the calibration is good
// Put it on its OWN GameObject in the MainMenu scene (NOT on the SignalSource object, which survives scene changes).
// Drag everything that starts a game into 'startButtons'.
using EmgGame;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

public class EmgCalibrationScreen : MonoBehaviour
{
    [SerializeField] Button[] startButtons;
    [SerializeField] float minRatio = 2.0f;        // quality needed to start a game
    [SerializeField] bool allowWeakStart = false;  // tick only while testing: lets you start even with a weak calibration

    [Header("Panel")]
    [SerializeField] GameObject panel;
    [SerializeField] TMP_Text titleText, detailText;
    [SerializeField] Button calibrateButton;
    [SerializeField] Image stripe;  // colored line on the left edge
    [SerializeField] Image[] dots;  // one for each squeeze

    static readonly Color Grey = new Color(0.45f, 0.48f, 0.56f);
    static readonly Color Blue = new Color(0.60f, 0.82f, 1f);     // relax
    static readonly Color Gold = new Color(1f, 0.80f, 0.31f);     // squeeze now
    static readonly Color Green = new Color(0.35f, 0.82f, 0.47f); // done
    static readonly Color Orange = new Color(1f, 0.60f, 0.30f);   // try again

    float nextSync;
    EmgCalibrationFlow flow;
    EmgSignalSource signal;

    void Start()
    {
        signal = SignalHub.Current as EmgSignalSource;
        if (signal == null || signal.Source == null)
        {
            Debug.LogWarning("EmgCalibrationScreen: no EmgSignalSource found. Is the SignalSource object in MainMenu?");
            panel.SetActive(false);
            return;
        }
        flow = new EmgCalibrationFlow(signal.Source.Parser, minRatio);
        calibrateButton.onClick.AddListener(Calibrate);
    }

    void OnDestroy() { if (flow != null) flow.Dispose(); }

    void Calibrate() { signal.Source.Calibrate(); }

    void Update()
    {
        if (flow == null) return;
        flow.MinRatio = minRatio;
        // Safety net: if the panel still shows a calibration step but the board is already streaming
        // (it finished and the 'ready' line did not reach us), ask the board for its status.
        // The board answers with the calibration result, and the panel catches up.
        if (flow.Busy && signal.IsValid && Time.unscaledTime >= nextSync)
        {
            signal.Source.RequestStatus();
            nextSync = Time.unscaledTime + 1f;
        }
        bool ok = flow.GamesMayStart || (allowWeakStart && flow.Stage == CalStage.TooWeak);
        for (int i = 0; i < startButtons.Length; i++)
            if (startButtons[i] != null) startButtons[i].interactable = ok;

        ShowPanel();
    }

    void ShowPanel()
    {
        Color color = StageColor(flow.Stage);
        titleText.text = flow.Title;
        titleText.color = color;
        stripe.color = color;
        detailText.text = flow.Detail;
        calibrateButton.interactable = !flow.Busy;
        for (int i = 0; i < dots.Length; i++) dots[i].color = DotColor(i + 1);
    }

    static Color StageColor(CalStage stage)
    {
        switch (stage)
        {
            case CalStage.Connecting: return Grey;
            case CalStage.Squeeze: return Gold;
            case CalStage.Ready: return Green;
            case CalStage.TooWeak: return Orange;
            default: return Blue; // keep still / relax
        }
    }

    // Green = squeeze done, gold = squeeze now, grey = still to do.
    Color DotColor(int number)
    {
        switch (flow.Stage)
        {
            case CalStage.Ready: return Green;
            case CalStage.Relax: return number <= flow.SqueezeNumber ? Green : Grey;
            case CalStage.Squeeze:
                if (number == flow.SqueezeNumber) return Gold;
                return number < flow.SqueezeNumber ? Green : Grey;
            default: return Grey;
        }
    }
}
