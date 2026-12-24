// EmgSerialSource.cs - the real ESP32, over Bluetooth or a USB cable. Both show up in Windows as a COM port:
//   Bluetooth: pair "EMG-Sensor", then use the "Outgoing" COM port (Bluetooth settings > More Bluetooth settings > COM Ports)
//   USB:       the port the Arduino IDE uses
// The link runs on a background thread and reconnects by itself if it drops. Lines are parsed on the main thread.
//
// Unity setup: Project Settings > Player > Other Settings > Api Compatibility Level = ".NET Framework"
// (or ".NET Standard 2.1" with the System.IO.Ports package), otherwise System.IO.Ports is missing.
// Close the Arduino Serial Monitor and live_act.py first: only one program can open the port.
using UnityEngine;

namespace EmgGame
{
    [DefaultExecutionOrder(-100)]
    public class EmgSerialSource : EmgSource
    {
        public string portName = "COM6";
        public int baud = 921600;                 // ignored by Bluetooth, needed for USB
        // USB only: opening the port normally restarts the ESP32. Tick this to keep DTR and RTS low.
        public bool holdResetLinesLow = false;
        public int maxLinesPerFrame = 500;
        public bool logStatusLines = true;        // write 'S ...' lines into the Console

        public bool Connected => link != null && link.Connected;

        EmgLink link;
        static EmgSerialSource instance;
        bool duplicate;

        void Awake()
        {
            // Returning to the menu loads a second copy of this object; PersistentSignal destroys it.
            // The copy must not try to open the port that the first one already holds.
            if (instance != null && instance != this) { duplicate = true; return; }
            instance = this;
        }

        void Start()
        {
            if (duplicate) return;
            link = new EmgLink(portName, baud) { HoldResetLinesLow = holdResetLinesLow };
            link.Start();
        }

        void Update()
        {
            if (link == null) return;
            string line;
            while (link.Log.TryDequeue(out line)) Debug.Log("EMG: " + line);
            int n = 0;
            while (n < maxLinesPerFrame && link.Lines.TryDequeue(out line))
            {
                if (logStatusLines && line.Length > 1 && line[0] == 'S' && line[1] == ' ') Debug.Log("EMG << " + line.Trim());
                Parser.Feed(line);
                n++;
            }
        }

        public override void Send(string command)
        {
            if (link != null) link.Send(command);
        }

        void OnDestroy()
        {
            if (duplicate) return;
            if (instance == this) instance = null;
            if (link != null) link.Stop();
        }
    }
}
