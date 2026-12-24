// EmgCalibrationFlow.cs - turns the board's calibration lines into one simple state: what to tell the
// patient right now, and whether the games may start. Pure C# (no Unity code), so it is tested without Unity.
using System;

namespace EmgGame
{
    public enum CalStage { Connecting, Starting, Rest, Squeeze, Relax, Ready, TooWeak }

    public class EmgCalibrationFlow
    {
        readonly EmgParser parser;
        public float MinRatio;                       // below this the calibration is "too weak" (the board warns at 2.0)

        public CalStage Stage { get; private set; }
        public int SqueezeNumber { get; private set; }
        public float Ratio { get; private set; }

        public EmgCalibrationFlow(EmgParser parser, float minRatio)
        {
            this.parser = parser;
            MinRatio = minRatio;
            parser.Cue += OnCue;
            parser.Ready += OnReady;
            // we may be created after the calibration already finished (back from a game to the menu)
            if (parser.Calibrated) { Ratio = parser.LastRatio; Stage = Ratio >= MinRatio ? CalStage.Ready : CalStage.TooWeak; }
            else Stage = CalStage.Connecting;
        }

        public void Dispose() { parser.Cue -= OnCue; parser.Ready -= OnReady; }

        void OnCue(string what, int n)
        {
            switch (what)
            {
                case "BOOT": case "CAL": Stage = CalStage.Starting; break;
                case "REST": Stage = CalStage.Rest; break;
                case "SQUEEZE": Stage = CalStage.Squeeze; SqueezeNumber = n; break;
                case "RELAX": Stage = CalStage.Relax; SqueezeNumber = n; break;
            }
        }

        void OnReady(float restTop, float full, float ratio)
        {
            Ratio = ratio;
            Stage = ratio >= MinRatio ? CalStage.Ready : CalStage.TooWeak;
        }

        public bool Busy { get { return Stage == CalStage.Starting || Stage == CalStage.Rest || Stage == CalStage.Squeeze || Stage == CalStage.Relax; } }
        public bool GamesMayStart { get { return Stage == CalStage.Ready; } }

        public string Title
        {
            get
            {
                switch (Stage)
                {
                    case CalStage.Connecting: return "Connecting to the sensor...";
                    case CalStage.Starting: return "Get ready. Keep your arm still.";
                    case CalStage.Rest: return "RELAX your arm and keep still";
                    case CalStage.Squeeze: return "SQUEEZE HARD!  (" + SqueezeNumber + " of 3)";
                    case CalStage.Relax: return "Relax";
                    case CalStage.Ready: return "Ready to play";
                    default: return "Squeeze was too weak";
                }
            }
        }

        public string Detail
        {
            get
            {
                switch (Stage)
                {
                    case CalStage.Connecting: return "Plug in the sensor. If nothing happens, press Calibrate.";
                    case CalStage.Rest: return "Measuring your relaxed level (5 seconds).";
                    case CalStage.Squeeze: return "As hard as is comfortable. Stop if it hurts.";
                    case CalStage.Ready: return "Signal quality: " + Quality + " (" + Ratio.ToString("0.0") + ")";
                    case CalStage.TooWeak: return "Quality " + Ratio.ToString("0.0") + ", needs " + MinRatio.ToString("0.0") + " or more. Rest the arm, check the pads, squeeze harder, then press Calibrate.";
                    default: return "";
                }
            }
        }

        public string Quality { get { return Ratio >= 3f ? "great" : Ratio >= 2.5f ? "good" : "okay"; } }
    }
}
