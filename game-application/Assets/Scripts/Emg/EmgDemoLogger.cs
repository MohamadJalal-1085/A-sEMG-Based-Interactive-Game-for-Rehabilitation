// EmgDemoLogger.cs - drop on any GameObject, assign 'source' (EmgSerialSource or EmgFakeSource).
// Logs the events and draws a small panel: the muscle percent, the state, and buttons for the commands.
using UnityEngine;

namespace EmgGame
{
    public class EmgDemoLogger : MonoBehaviour
    {
        public EmgSource source;
        string cue = "";
        int percent;
        bool on;
        int lastJump = -1;

        void OnEnable()
        {
            if (source == null) return;
            source.Parser.Activation += OnActivation;
            source.Parser.Jump += OnJump;
            source.Parser.Cue += OnCue;
            source.Parser.Ready += OnReady;
            source.Parser.Weak += OnWeak;
        }

        void OnDisable()
        {
            if (source == null) return;
            source.Parser.Activation -= OnActivation;
            source.Parser.Jump -= OnJump;
            source.Parser.Cue -= OnCue;
            source.Parser.Ready -= OnReady;
            source.Parser.Weak -= OnWeak;
        }

        void OnActivation(int pct, bool isOn, float env) { percent = pct; on = isOn; }
        void OnJump(int strength) { lastJump = strength; Debug.Log("EMG jump, strength " + strength); }
        void OnCue(string what, int n) { cue = what == "SQUEEZE" ? "SQUEEZE HARD (" + n + " of 3)" : what == "RELAX" ? "relax" : what; }
        void OnReady(float restTop, float full, float ratio) { cue = "ready (ratio " + ratio.ToString("0.0") + ")"; }
        void OnWeak() { cue = "weak squeeze: try again (press Calibrate)"; }

        void OnGUI()
        {
            if (source == null) return;
            GUI.Box(new Rect(10, 10, 270, 120), "EMG");
            GUI.Label(new Rect(20, 35, 250, 20), "cue: " + cue);
            GUI.Label(new Rect(20, 55, 250, 20), "muscle: " + percent + "%  " + (on ? "ON" : "off"));
            GUI.Label(new Rect(20, 75, 250, 20), "last jump: " + (lastJump < 0 ? "-" : lastJump + "%"));
            if (GUI.Button(new Rect(20, 98, 70, 24), "Calibrate")) source.Calibrate();
            if (GUI.Button(new Rect(95, 98, 70, 24), "Stop")) source.StopStream();
            if (GUI.Button(new Rect(170, 98, 70, 24), "Start")) source.StartStream();
        }
    }
}
