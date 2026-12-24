// EmgSimulator.cs - produces the same lines as the real board (EMG protocol v1), so the Unity side
// can be developed and tested without the hardware. No Unity code in this file.
using System;
using System.Collections.Generic;
using System.Globalization;

namespace EmgGame
{
    public class EmgSimulator
    {
        public float Squeeze01;            // set by the caller: 0 = relaxed, 1 = full squeeze
        public bool Streaming = true;

        const float Tick = 0.01f;          // 100 'A' lines per second, like the board
        const float JumpWindow = 0.20f;    // the board's decision window after the rising edge
        const float JumpGap = 0.30f;
        const float OnFrac = 0.25f, OffFrac = 0.15f;
        const float RestTop = 5.00f, FullEffort = 12.00f;

        float acc, act, vTimer, calTimer = -1f;
        bool on, calibrated;
        int jstate; float jt, jpeak, jgap;
        string phase = "BOOT";
        readonly Random rnd = new Random(3);

        static string F(float v, string fmt) { return v.ToString(fmt, CultureInfo.InvariantCulture); }

        // lines the board sends right after power-up (quick version of the calibration)
        public List<string> Start()
        {
            calibrated = true; phase = "RUN";
            return new List<string> { "V EMG 1", "S BOOT", "S READY " + F(RestTop, "0.00") + " " + F(FullEffort, "0.00") + " " + F(FullEffort / RestTop, "0.0") };
        }

        public List<string> Command(string cmd)
        {
            var o = new List<string>();
            switch (cmd.Trim().ToUpperInvariant())
            {
                case "CAL": calibrated = false; phase = "REST"; on = false; jstate = 0; calTimer = 1.0f; o.Add("S CAL"); break;
                case "STOP": Streaming = false; o.Add("S STOP"); break;
                case "START": Streaming = true; o.Add("S START"); break;
                case "PING": o.Add("P OK"); break;
                case "STATUS":
                    o.Add("S STATE " + phase + " " + (Streaming ? "1" : "0"));
                    if (calibrated) o.Add("S READY " + F(RestTop, "0.00") + " " + F(FullEffort, "0.00") + " " + F(FullEffort / RestTop, "0.0"));
                    break;
                default: o.Add("E UNKNOWN"); break;
            }
            return o;
        }

        // advance the simulated time by dt seconds; returns the lines produced in that time
        public List<string> Step(float dt)
        {
            var o = new List<string>();
            acc += dt;
            while (acc >= Tick)
            {
                acc -= Tick;
                vTimer += Tick;
                if (vTimer >= 1f) { vTimer = 0; o.Add("V EMG 1"); }
                if (calTimer >= 0f)
                {
                    calTimer -= Tick;
                    if (calTimer < 0f) { calibrated = true; phase = "RUN"; o.Add("S READY " + F(RestTop, "0.00") + " " + F(FullEffort, "0.00") + " " + F(FullEffort / RestTop, "0.0")); }
                    continue;
                }
                if (!calibrated) continue;
                // smooth 'muscle' response, about 60 ms time constant, plus a little noise
                float target = Math.Max(0f, Math.Min(1f, Squeeze01)) * 100f;
                act += (target - act) * 0.15f;
                float shown = Math.Max(0f, Math.Min(100f, act + (float)(rnd.NextDouble() - 0.5) * 1.5f));
                if (!on && shown / 100f > OnFrac) on = true; else if (on && shown / 100f < OffFrac) on = false;
                float env = RestTop - 0.8f + (FullEffort - RestTop + 0.8f) * shown / 100f;
                if (Streaming) o.Add("A " + ((int)(shown + 0.5f)).ToString(CultureInfo.InvariantCulture) + " " + (on ? "1" : "0") + " " + F(env, "0.00"));
                // jump detector, same logic as the board
                if (jgap > 0) jgap -= Tick;
                if (jstate == 0) { if (on && jgap <= 0) { jstate = 1; jt = 0; jpeak = shown; } }
                else if (jstate == 1)
                {
                    if (shown > jpeak) jpeak = shown;
                    jt += Tick;
                    if (jt >= JumpWindow - 1e-4f) { if (Streaming) o.Add("J " + ((int)(jpeak + 0.5f)).ToString(CultureInfo.InvariantCulture)); jstate = 2; jgap = JumpGap; }
                }
                else if (!on) jstate = 0;
            }
            return o;
        }
    }
}
