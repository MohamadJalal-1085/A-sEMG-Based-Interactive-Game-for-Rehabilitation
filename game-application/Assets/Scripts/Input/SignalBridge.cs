using UnityEngine;

// Every game scene points its "signalBehaviour" fields at this component.
// It forwards to the persistent sensor, or to a fallback (keyboard) when the scene is played on its own.
public class SignalBridge : MonoBehaviour, IMuscleSignalSource
{
    [SerializeField] MonoBehaviour fallbackBehaviour; // for example the KeyboardSignalSource in this scene

    IMuscleSignalSource Source => SignalHub.Current ?? (IMuscleSignalSource)fallbackBehaviour;

    public float Level => Source.Level;
    public float Peak => Source.Peak;
    public bool IsValid => Source.IsValid;
    public bool IsAbnormal => Source.IsAbnormal;
    public void ResetPeak()
    {
        Source.ResetPeak();
    }
}