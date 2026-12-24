using TMPro;
using UnityEngine;
using UnityEngine.UI;

// The patient login on the MainMenu scene. It covers the menu until the login works.
// The login itself is done by BackendClient. This script only handles what is on the screen.
public class LoginScreen : MonoBehaviour
{
    [SerializeField] GameObject root; // the whole login screen
    [SerializeField] TMP_InputField usernameField, passwordField;
    [SerializeField] Button loginButton;
    [SerializeField] TMP_Text loginButtonText, messageText;

    bool submitting;
    float ignoreEnterUntil;

    void Awake()
    {
        loginButton.onClick.AddListener(Submit);
        usernameField.onSubmit.AddListener(OnUsernameEnter);
        passwordField.onSubmit.AddListener(OnPasswordEnter);
    }

    void Start()
    {
        root.SetActive(!BackendClient.IsLoggedIn); // already logged in: coming back from a game
        ShowBusy(false);
        ShowMessage("");
        if (root.activeSelf) Focus(usernameField);
    }

    void Update()
    {
        // If the server ends the login later, ask for it again.
        bool needed = !BackendClient.IsLoggedIn;
        if (root.activeSelf != needed) root.SetActive(needed);

        if (needed && !submitting && Input.GetKeyDown(KeyCode.Tab))
            Focus(usernameField.isFocused ? passwordField : usernameField);
    }

    // Enter in the first box goes to the second, Enter in the second box logs in.
    void OnUsernameEnter(string text)
    {
        ignoreEnterUntil = Time.unscaledTime + 0.2f;
        Focus(passwordField);
    }

    void OnPasswordEnter(string text)
    {
        // Unity can send the same key press to the box that was just selected. Do not log in because of it.
        if (Time.unscaledTime < ignoreEnterUntil) { Focus(passwordField); return; }
        Submit();
    }

    void Submit()
    {
        if (submitting) return;

        string username = usernameField.text.Trim();
        if (username.Length == 0 || passwordField.text.Length == 0)
        {
            ShowMessage("Please enter username and password.");
            return;
        }

        if (BackendClient.Instance == null)
        {
            ShowMessage("Cannot reach the server");
            return;
        }

        ShowBusy(true);
        ShowMessage("");
        BackendClient.Instance.Login(username, passwordField.text, OnLoginAnswer);
    }

    void OnLoginAnswer(bool success, string error)
    {
        if (this == null) return; // the scene was closed while waiting
        ShowBusy(false);
        passwordField.text = ""; // never keep the password
        if (success) return;     // Update hides the screen

        ShowMessage(string.IsNullOrEmpty(error) ? "Cannot reach the server" : error);
        Focus(passwordField);
    }

    void ShowBusy(bool busy)
    {
        submitting = busy;
        usernameField.interactable = passwordField.interactable = loginButton.interactable = !busy;
        loginButtonText.text = busy ? "Logging in..." : "Login";
    }

    void ShowMessage(string message) { messageText.text = message; }

    static void Focus(TMP_InputField field)
    {
        field.Select();
        field.ActivateInputField();
    }
}
