using System;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

public class BackendClient : MonoBehaviour
{
    public static BackendClient Instance { get; private set; }
    public static bool IsLoggedIn => Instance != null && !string.IsNullOrEmpty(Instance.accessToken);

    public static event Action<string> SessionSynced;

    string accessToken;
    string refreshToken;
    bool isLoggingIn;
    bool isUploading;
    bool uploadPendingRequested;

    [Serializable]
    class LoginRequest
    {
        public string username;
        public string password;
        public string role;
    }

    [Serializable]
    class LoginResponse
    {
        public string access;
        public string refresh;
        public string role;
    }

    [Serializable]
    class RefreshRequest
    {
        public string refresh;
    }

    [Serializable]
    class RefreshResponse
    {
        public string access;
        public string refresh;
    }

    [Serializable]
    public class RecentSession
    {
        public string session_id; // may be absent in the answer
        public string date_time;
        public int duration_seconds;
        public int score;
        public float peak_force;
        public string status;
    }

    [Serializable]
    class RecentSessionsResponse
    {
        public RecentSession[] sessions;
    }

    [Serializable]
    class ErrorResponse
    {
        public string detail;
    }

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Bootstrap()
    {
        if (Instance != null) return;
        var go = new GameObject("BackendClient");
        Instance = go.AddComponent<BackendClient>();
        DontDestroyOnLoad(go);
    }

    void Awake()
    {
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }
        Instance = this;
        DontDestroyOnLoad(gameObject);
    }

    public void Login(string username, string password, Action<bool, string> onComplete = null)
    {
        if (isLoggingIn)
        {
            onComplete?.Invoke(false, "Login already in progress.");
            return;
        }
        StartCoroutine(LoginRoutine(username, password, onComplete));
    }

    public void UploadPending()
    {
        if (!IsLoggedIn) return;

        uploadPendingRequested = true;
        if (!isUploading)
            StartCoroutine(UploadPendingRoutine());
    }

    // GET /api/sessions/?limit=N with the patient token (same auth and 401 refresh as the upload).
    // onDone is always called once; with an empty list if anything goes wrong.
    public void FetchRecentSessions(int limit, Action<List<RecentSession>> onDone)
    {
        if (!IsLoggedIn)
        {
            onDone?.Invoke(new List<RecentSession>());
            return;
        }
        StartCoroutine(FetchRecentSessionsRoutine(limit, onDone));
    }

    IEnumerator FetchRecentSessionsRoutine(int limit, Action<List<RecentSession>> onDone)
    {
        string url = CombineUrl("/api/sessions/?limit=" + limit);
        long responseCode = 0;
        string body = null;

        using (var req = CreateGet(url, accessToken))
        {
            yield return req.SendWebRequest();
            responseCode = req.responseCode;
            body = req.downloadHandler != null ? req.downloadHandler.text : null;
        }

        if (responseCode == 401)
        {
            bool refreshed = false;
            yield return RefreshTokenRoutine((ok, noAnswer) => refreshed = ok);

            if (refreshed)
            {
                using (var retryReq = CreateGet(url, accessToken))
                {
                    yield return retryReq.SendWebRequest();
                    responseCode = retryReq.responseCode;
                    body = retryReq.downloadHandler != null ? retryReq.downloadHandler.text : null;
                }
            }
        }

        var result = new List<RecentSession>();
        if (IsSuccessStatus(responseCode) && !string.IsNullOrEmpty(body))
        {
            try
            {
                var res = JsonUtility.FromJson<RecentSessionsResponse>(body);
                if (res != null && res.sessions != null)
                    foreach (var s in res.sessions)
                        if (s != null) result.Add(s);
            }
            catch (Exception e)
            {
                Debug.LogWarning("Could not read recent sessions: " + e.Message);
                result.Clear();
            }
        }

        onDone?.Invoke(result);
    }

    IEnumerator LoginRoutine(string username, string password, Action<bool, string> onComplete)
    {
        isLoggingIn = true;

        var payload = new LoginRequest
        {
            username = username,
            password = password,
            role = "patient"
        };

        string url = CombineUrl("/api/auth/login/");
        string json = JsonUtility.ToJson(payload);

        using (var req = CreateJsonPost(url, json))
        {
            yield return req.SendWebRequest();

            isLoggingIn = false;

            if (req.responseCode == 0)
            {
                onComplete?.Invoke(false, "Cannot reach the server");
                yield break;
            }

            if (IsSuccessStatus(req.responseCode))
            {
                LoginResponse res = null;
                try
                {
                    res = JsonUtility.FromJson<LoginResponse>(req.downloadHandler.text);
                }
                catch
                {
                    res = null;
                }

                if (res == null || string.IsNullOrEmpty(res.access) || string.IsNullOrEmpty(res.refresh))
                {
                    onComplete?.Invoke(false, "Invalid login response from server.");
                    yield break;
                }

                accessToken = res.access;
                refreshToken = res.refresh;

                onComplete?.Invoke(true, null);
                UploadPending();
                yield break;
            }

            string detail = ExtractDetail(req.downloadHandler != null ? req.downloadHandler.text : null);
            onComplete?.Invoke(false, !string.IsNullOrEmpty(detail) ? detail : $"Login failed (HTTP {req.responseCode}).");
        }
    }

    IEnumerator UploadPendingRoutine()
    {
        isUploading = true;

        do
        {
            uploadPendingRequested = false;

            List<SessionData> pending = LocalSessionStore.LoadPending();
            for (int i = 0; i < pending.Count; i++)
            {
                if (!IsLoggedIn) break;

                SessionData data = pending[i];
                if (data == null || string.IsNullOrEmpty(data.session_id)) continue;
                if (data.status == "in_progress") continue;

                bool uploaded = false;
                bool networkLost = false;

                yield return UploadSingleSession(data, (ok, noAnswer) =>
                {
                    uploaded = ok;
                    networkLost = noAnswer;
                });

                if (uploaded)
                {
                    LocalSessionStore.MarkSynced(data.session_id);
                    SessionSynced?.Invoke(data.session_id);
                }
                else if (networkLost || !IsLoggedIn)
                {
                    break;
                }
            }
        }
        while (uploadPendingRequested && IsLoggedIn);

        isUploading = false;
    }

    IEnumerator UploadSingleSession(SessionData data, Action<bool, bool> onDone)
    {
        SessionUploadDto dto = SessionUploadDto.FromSessionData(data);
        string url = CombineUrl("/api/sessions/");
        string json = JsonUtility.ToJson(dto);

        long responseCode = 0;
        using (var req = CreateJsonPost(url, json, accessToken))
        {
            yield return req.SendWebRequest();
            responseCode = req.responseCode;
        }

        if (IsSuccessStatus(responseCode))
        {
            onDone(true, false);
            yield break;
        }

        if (responseCode == 401)
        {
            bool refreshed = false;
            bool refreshNoAnswer = false;

            yield return RefreshTokenRoutine((ok, noAnswer) =>
            {
                refreshed = ok;
                refreshNoAnswer = noAnswer;
            });

            if (!refreshed)
            {
                onDone(false, refreshNoAnswer);
                yield break;
            }

            using (var retryReq = CreateJsonPost(url, json, accessToken))
            {
                yield return retryReq.SendWebRequest();
                onDone(IsSuccessStatus(retryReq.responseCode), retryReq.responseCode == 0);
                yield break;
            }
        }

        onDone(false, responseCode == 0);
    }

    IEnumerator RefreshTokenRoutine(Action<bool, bool> onDone)
    {
        if (string.IsNullOrEmpty(refreshToken))
        {
            accessToken = null;
            onDone(false, false);
            yield break;
        }

        var payload = new RefreshRequest { refresh = refreshToken };
        string url = CombineUrl("/api/auth/refresh/");
        string json = JsonUtility.ToJson(payload);

        using (var req = CreateJsonPost(url, json))
        {
            yield return req.SendWebRequest();

            if (req.responseCode == 0)
            {
                onDone(false, true);
                yield break;
            }

            if (IsSuccessStatus(req.responseCode))
            {
                RefreshResponse res = null;
                try
                {
                    res = JsonUtility.FromJson<RefreshResponse>(req.downloadHandler.text);
                }
                catch
                {
                    res = null;
                }

                if (res != null && !string.IsNullOrEmpty(res.access) && !string.IsNullOrEmpty(res.refresh))
                {
                    accessToken = res.access;
                    refreshToken = res.refresh;
                    onDone(true, false);
                    yield break;
                }
            }

            if (req.responseCode == 400 || req.responseCode == 401 || req.responseCode == 403)
            {
                accessToken = null;
                refreshToken = null;
            }

            onDone(false, false);
        }
    }

    static UnityWebRequest CreateJsonPost(string url, string json, string bearerToken = null)
    {
        byte[] bodyRaw = Encoding.UTF8.GetBytes(json);
        var req = new UnityWebRequest(url, UnityWebRequest.kHttpVerbPOST);
        req.uploadHandler = new UploadHandlerRaw(bodyRaw);
        req.downloadHandler = new DownloadHandlerBuffer();
        req.SetRequestHeader("Content-Type", "application/json");
        if (!string.IsNullOrEmpty(bearerToken))
            req.SetRequestHeader("Authorization", "Bearer " + bearerToken);
        return req;
    }

    static UnityWebRequest CreateGet(string url, string bearerToken)
    {
        var req = UnityWebRequest.Get(url);
        if (!string.IsNullOrEmpty(bearerToken))
            req.SetRequestHeader("Authorization", "Bearer " + bearerToken);
        return req;
    }

    static string CombineUrl(string path)
    {
        string baseUrl = BackendConfig.ServerUrl != null ? BackendConfig.ServerUrl.TrimEnd('/') : string.Empty;
        return baseUrl + path;
    }

    static bool IsSuccessStatus(long responseCode)
    {
        return responseCode >= 200 && responseCode < 300;
    }

    static string ExtractDetail(string body)
    {
        if (string.IsNullOrEmpty(body)) return null;
        try
        {
            var err = JsonUtility.FromJson<ErrorResponse>(body);
            return err != null ? err.detail : null;
        }
        catch
        {
            return null;
        }
    }
}
