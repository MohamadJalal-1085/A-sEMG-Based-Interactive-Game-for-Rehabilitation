// EmgSource.cs - base class for the two ways of getting EMG data into Unity:
// EmgSerialSource (the real ESP32) and EmgFakeSource (no hardware needed).
// Game scripts only use the Parser events and the command methods, so they work with either one.
using UnityEngine;

namespace EmgGame
{
    public abstract class EmgSource : MonoBehaviour
    {
        public readonly EmgParser Parser = new EmgParser();

        public abstract void Send(string command);   // one of: CAL, STOP, START, PING, STATUS

        public void Calibrate()   { Send("CAL"); }
        public void StopStream()  { Send("STOP"); }
        public void StartStream() { Send("START"); }
        public void Ping()        { Send("PING"); }
        public void RequestStatus() { Send("STATUS"); }
    }
}
