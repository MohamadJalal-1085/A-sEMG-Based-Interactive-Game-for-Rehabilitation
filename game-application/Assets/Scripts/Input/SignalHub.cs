using UnityEngine;

public static class SignalHub
{
    public static IMuscleSignalSource Current;

    // Keeps the value clean if "Enter Play Mode without domain reload" is enabled.
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    static void Reset()
    {
        Current = null;
    }
}