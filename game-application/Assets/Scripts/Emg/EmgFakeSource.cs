// EmgFakeSource.cs - the same events as the real board, but made up. Use it to build and test the game
// without the hardware. Hold SPACE for a full squeeze, LEFT SHIFT for a light one, or drive 'squeeze'
// from another script or the Inspector slider.
using System;
using UnityEngine;

namespace EmgGame
{
    [DefaultExecutionOrder(-100)]
    public class EmgFakeSource : EmgSource
    {
        [Range(0f, 1f)] public float squeeze = 0f;
        public KeyCode fullSqueezeKey = KeyCode.Space;
        public KeyCode lightSqueezeKey = KeyCode.LeftShift;

        readonly EmgSimulator sim = new EmgSimulator();

        void Start()
        {
            foreach (string line in sim.Start()) Parser.Feed(line);
        }

        void Update()
        {
            float s = squeeze;
            try
            {
                if (Input.GetKey(fullSqueezeKey)) s = 1f;
                else if (Input.GetKey(lightSqueezeKey)) s = Mathf.Max(s, 0.4f);
            }
            catch (InvalidOperationException) { }   // project uses only the new Input System: use the slider instead
            sim.Squeeze01 = s;
            foreach (string line in sim.Step(Mathf.Min(Time.deltaTime, 0.25f))) Parser.Feed(line);
        }

        public override void Send(string command)
        {
            foreach (string line in sim.Command(command)) Parser.Feed(line);
        }
    }
}
