using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public class MainMenuController : MonoBehaviour
{
    [SerializeField] string parkourSceneName = "Parkour";
    [SerializeField] string carRacingSceneName = "CarRacing";
    [SerializeField] Button parkourButton;
    [SerializeField] Button carRacingButton;

    void Awake()
    {
        Time.timeScale = 1f;

        if (parkourButton != null)
            parkourButton.onClick.AddListener(StartParkour);

        if (carRacingButton != null)
            carRacingButton.onClick.AddListener(StartCarRacing);
    }

    void OnDestroy()
    {
        if (parkourButton != null)
            parkourButton.onClick.RemoveListener(StartParkour);

        if (carRacingButton != null)
            carRacingButton.onClick.RemoveListener(StartCarRacing);
    }

    public void StartParkour()
    {
        if (!BackendClient.IsLoggedIn) return;
        LoadGameScene(parkourSceneName);
    }

    public void StartCarRacing()
    {
        if (!BackendClient.IsLoggedIn) return;
        LoadGameScene(carRacingSceneName);
    }

    void LoadGameScene(string sceneName)
    {
        if (string.IsNullOrWhiteSpace(sceneName))
        {
            Debug.LogWarning("Scene name is empty on MainMenuController.");
            return;
        }

        Time.timeScale = 1f;
        SceneManager.LoadScene(sceneName);
    }
}