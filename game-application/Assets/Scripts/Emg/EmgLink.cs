// EmgLink.cs - keeps a serial port to the board open on a background thread: USB cable or Bluetooth.
// Opens the port, reads lines, and if the link drops (Bluetooth out of range, board off, cable pulled)
// closes it and tries again every few seconds. Pure C# (no Unity code), so it is tested without Unity.
//
// Bluetooth on Windows: pair "EMG-Sensor" in Settings > Bluetooth, then open
// "More Bluetooth settings" > COM Ports and use the port marked "Outgoing".
using System;
using System.Collections.Concurrent;
using System.IO.Ports;
using System.Threading;

namespace EmgGame
{
    // the few port operations the link needs (a SerialPort in the game, a fake in the tests)
    public interface ILinePort
    {
        void Open();
        string ReadLine();      // throws TimeoutException when no full line arrived in time
        void Write(string text);
        void Close();
    }

    public class SerialLinePort : ILinePort
    {
        readonly SerialPort p;
        public SerialLinePort(string name, int baud, bool holdResetLinesLow)
        {
            p = new SerialPort(name, baud) { NewLine = "\n", ReadTimeout = 200, WriteTimeout = 500 };
            if (holdResetLinesLow) { p.DtrEnable = false; p.RtsEnable = false; }
        }
        public void Open() { p.Open(); }
        public string ReadLine() { return p.ReadLine(); }
        public void Write(string text) { p.Write(text); }
        public void Close() { if (p.IsOpen) p.Close(); }
    }

    public class EmgLink
    {
        public readonly string PortName;
        public readonly int Baud;
        public bool HoldResetLinesLow;
        public int RetrySeconds = 3;
        public double SilenceProbeSeconds = 2;    // quiet this long: ask STATUS (calibration has quiet gaps of up to 5 s)
        public double SilenceDropSeconds = 6;     // quiet this long even after asking: link is dead, reconnect

        public readonly ConcurrentQueue<string> Lines = new ConcurrentQueue<string>();
        public readonly ConcurrentQueue<string> Log = new ConcurrentQueue<string>();   // connection messages for the Console
        public volatile bool Connected;
        public Func<ILinePort> MakePort;          // leave null: a SerialPort on PortName

        ILinePort port;
        Thread thread;
        volatile bool running;
        readonly object portLock = new object();

        public EmgLink(string portName, int baud) { PortName = portName; Baud = baud; }

        public void Start()
        {
            if (running) return;
            running = true;
            thread = new Thread(Run) { IsBackground = true, Name = "EmgLink" };
            thread.Start();
        }

        public void Stop()
        {
            running = false;
            Close();
            if (thread != null) thread.Join(1000);
        }

        public void Send(string command)
        {
            lock (portLock)
            {
                if (port == null) return;
                try { port.Write(command + "\n"); }
                catch (Exception e) { Log.Enqueue("send failed: " + e.Message); }
            }
        }

        void Run()
        {
            bool reportedFail = false;
            while (running)
            {
                if (!Open(ref reportedFail)) { Sleep(RetrySeconds); continue; }
                reportedFail = false;
                Send("STATUS");                     // board may already be calibrated: ask where it is
                DateTime last = DateTime.UtcNow, probed = DateTime.MinValue;
                while (running)
                {
                    try
                    {
                        Lines.Enqueue(port.ReadLine());
                        last = DateTime.UtcNow;
                        Connected = true;
                    }
                    catch (TimeoutException) { }
                    catch (Exception e) { if (running) Log.Enqueue("link lost: " + e.Message); break; }
                    double quiet = (DateTime.UtcNow - last).TotalSeconds;
                    if (quiet > SilenceDropSeconds) { Log.Enqueue("no data for " + (int)quiet + " s, reconnecting"); break; }
                    if (quiet > SilenceProbeSeconds && (DateTime.UtcNow - probed).TotalSeconds > SilenceProbeSeconds)
                    {
                        Send("STATUS");
                        probed = DateTime.UtcNow;
                    }
                }
                Close();
                if (running) Sleep(1);
            }
        }

        bool Open(ref bool reportedFail)
        {
            try
            {
                ILinePort p = MakePort != null ? MakePort() : new SerialLinePort(PortName, Baud, HoldResetLinesLow);
                p.Open();                           // Bluetooth: this connects, can take a few seconds
                lock (portLock) port = p;
                Log.Enqueue("connected on " + PortName);
                return true;
            }
            catch (Exception e)
            {
                if (!reportedFail) Log.Enqueue("cannot open " + PortName + ": " + e.Message + " (retrying every " + RetrySeconds + " s)");
                reportedFail = true;
                return false;
            }
        }

        void Close()
        {
            Connected = false;
            lock (portLock)
            {
                if (port == null) return;
                try { port.Close(); } catch (Exception) { }
                port = null;
            }
        }

        void Sleep(int seconds)
        {
            for (int i = 0; i < seconds * 10 && running; i++) Thread.Sleep(100);
        }
    }
}
