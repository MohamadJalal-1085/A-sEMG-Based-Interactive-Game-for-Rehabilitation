using System.Collections.Generic;
using System.IO;
using UnityEngine;

public static class LocalSessionStore
{
    static string Folder
    {
        get
        {
            string dir = Path.Combine(Application.persistentDataPath, "sessions");
            Directory.CreateDirectory(dir);
            return dir;
        }
    }

    static string PathFor(string id) { return Path.Combine(Folder, id + ".json"); }

    public static void Save(SessionData data)
    {
        string path = PathFor(data.session_id);
        string temp = path + ".tmp";
        File.WriteAllText(temp, JsonUtility.ToJson(data)); // write to a temp file first...[cite: 19]
        if (File.Exists(path)) File.Delete(path);
        File.Move(temp, path); // ...then swap, so a crash cannot corrupt it[cite: 19]
    }

    public static List<SessionData> LoadAll()
    {
        var list = new List<SessionData>();
        foreach (string file in Directory.GetFiles(Folder, "*.json"))
        {
            try { list.Add(JsonUtility.FromJson<SessionData>(File.ReadAllText(file))); }
            catch { /* skip a damaged file instead of crashing the game */ }
        }
        return list;
    }

    public static List<SessionData> LoadPending()
    {
        return LoadAll().FindAll(s => s.pending_sync);
    }

    public static void MarkSynced(string sessionId)
    {
        string path = PathFor(sessionId);
        if (!File.Exists(path)) return;
        var data = JsonUtility.FromJson<SessionData>(File.ReadAllText(path));
        data.pending_sync = false;
        Save(data);
    }

    // Call once at launch. A session still "in_progress" means the game crashed or lost power:[cite: 19]
    // mark it stopped early and queue it for upload (SDD 3.7, unexpected termination).[cite: 19]
    public static void RecoverUnfinished()
    {
        foreach (var data in LoadAll())
        {
            if (data.status != "in_progress") continue;
            data.status = "stopped_early";
            data.pending_sync = true;
            Save(data);
        }
    }
}