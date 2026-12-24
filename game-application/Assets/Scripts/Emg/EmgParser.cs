// EmgParser.cs - parses the lines the ESP32 sends (EMG protocol v1). No Unity code in this file.
//
// Lines (text, one per line):
//   V EMG 1                         protocol version, repeated every second
//   S BOOT | S CAL                  board is starting / recalibrating: keep still for 2 s
//   S REST 5                        calibration: relax for 5 s
//   S SQUEEZE n | S RELAX n         calibration: squeeze hard / relax, n = 1..3
//   S READY restTop fullEffort ratio   calibration finished, 'A' lines follow
//   S WEAK                          the calibration squeezes were weak (ratio below 2)
//   S STATE phase streaming         answer to STATUS (phase = BOOT/REST/SQUEEZE/RUN, streaming = 0/1)
//   S STOP | S START                answers to STOP / START
//   P OK                            answer to PING
//   E UNKNOWN                       the board did not understand a command
//   A percent state envelope        100 times per second: percent 0..100, state 1 = muscle ON
//   J strength                      one per squeeze: jump strength 0..100
//   # text                          comment, ignored
// Anything else (boot noise, broken lines) is ignored and counted in IgnoredLines.
using System;
using System.Globalization;

namespace EmgGame
{
    public class EmgParser
    {
        public event Action<int, bool, float> Activation;   // percent (0..100), muscle on, envelope
        public event Action<int> Jump;                       // strength (0..100)
        public event Action<string, int> Cue;                // "BOOT"/"CAL"/"REST"/"SQUEEZE"/"RELAX", number (seconds or 1..3)
        public event Action<float, float, float> Ready;      // rest top, full effort, ratio
        public event Action Weak;
        public event Action<string, bool> State;             // phase, streaming
        public event Action Stopped;
        public event Action Started;
        public event Action Pong;
        public event Action<int> Version;
        public event Action<string> Error;

        public int IgnoredLines { get; private set; }
        public int ParsedLines { get; private set; }
        public bool Calibrated { get; private set; }
        public float LastRatio { get; private set; }          // full effort / rest top of the last calibration (0 = none yet)
        public int LastPercent { get; private set; }
        public bool MuscleOn { get; private set; }

        static readonly char[] Trim = { '\0', '\r', '\n', ' ', '\t' };

        public void Feed(string raw)
        {
            if (raw == null) return;
            string line = raw.Trim(Trim);
            if (line.Length == 0) return;
            if (line[0] == '#') return;                      // comment
            string[] p = line.Split(' ');
            bool ok = false;
            switch (p[0])
            {
                case "A": ok = ParseA(p); break;
                case "J": ok = ParseJ(p); break;
                case "S": ok = ParseS(p); break;
                case "V": ok = ParseV(p); break;
                case "P": if (p.Length == 2 && p[1] == "OK") { ok = true; if (Pong != null) Pong(); } break;
                case "E": if (p.Length == 2) { ok = true; if (Error != null) Error(p[1]); } break;
            }
            if (ok) ParsedLines++; else IgnoredLines++;
        }

        bool ParseA(string[] p)
        {
            int pct, st; float env;
            if (p.Length != 4 || !int.TryParse(p[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out pct)
                || !int.TryParse(p[2], NumberStyles.Integer, CultureInfo.InvariantCulture, out st)
                || !float.TryParse(p[3], NumberStyles.Float, CultureInfo.InvariantCulture, out env)) return false;
            if (pct < 0 || pct > 100 || (st != 0 && st != 1)) return false;
            LastPercent = pct; MuscleOn = st == 1;
            if (Activation != null) Activation(pct, st == 1, env);
            return true;
        }

        bool ParseJ(string[] p)
        {
            int s;
            if (p.Length != 2 || !int.TryParse(p[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out s) || s < 0 || s > 100) return false;
            if (Jump != null) Jump(s);
            return true;
        }

        bool ParseV(string[] p)
        {
            int v;
            if (p.Length != 3 || p[1] != "EMG" || !int.TryParse(p[2], NumberStyles.Integer, CultureInfo.InvariantCulture, out v)) return false;
            if (Version != null) Version(v);
            return true;
        }

        bool ParseS(string[] p)
        {
            if (p.Length < 2) return false;
            int n;
            switch (p[1])
            {
                case "BOOT": case "CAL":
                    Calibrated = false; LastRatio = 0f;
                    if (Cue != null) Cue(p[1], 2); return p.Length == 2;
                case "REST":
                    if (p.Length != 3 || !int.TryParse(p[2], NumberStyles.Integer, CultureInfo.InvariantCulture, out n)) return false;
                    if (Cue != null) Cue("REST", n); return true;
                case "SQUEEZE": case "RELAX":
                    if (p.Length != 3 || !int.TryParse(p[2], NumberStyles.Integer, CultureInfo.InvariantCulture, out n)) return false;
                    if (Cue != null) Cue(p[1], n); return true;
                case "READY":
                    float a, b, c;
                    if (p.Length != 5 || !float.TryParse(p[2], NumberStyles.Float, CultureInfo.InvariantCulture, out a)
                        || !float.TryParse(p[3], NumberStyles.Float, CultureInfo.InvariantCulture, out b)
                        || !float.TryParse(p[4], NumberStyles.Float, CultureInfo.InvariantCulture, out c)) return false;
                    Calibrated = true; LastRatio = c;
                    if (Ready != null) Ready(a, b, c); return true;
                case "WEAK": if (Weak != null) Weak(); return p.Length == 2;
                case "STOP": if (Stopped != null) Stopped(); return p.Length == 2;
                case "START": if (Started != null) Started(); return p.Length == 2;
                case "STATE":
                    if (p.Length != 4) return false;
                    if (State != null) State(p[2], p[3] == "1"); return true;
            }
            return false;
        }
    }
}
