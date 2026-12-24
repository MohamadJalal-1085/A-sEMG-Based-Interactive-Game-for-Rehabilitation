using UnityEngine;

// Put this on the SignalSource object in the MainMenu scene (next to ONE signal source script).
public class PersistentSignal : MonoBehaviour
{
    IMuscleSignalSource self;

    void Awake()
    {
        self = GetComponent<IMuscleSignalSource>();
        // Returning to the menu loads a second copy of this object. Destroy the copy.
        if (SignalHub.Current != null)
        {
            Destroy(gameObject);
            return;
        }

        SignalHub.Current = self;
        DontDestroyOnLoad(gameObject);
    }

    void OnDestroy()
    {
        if (ReferenceEquals(SignalHub.Current, self))
        {
            SignalHub.Current = null;
        }
    }
}