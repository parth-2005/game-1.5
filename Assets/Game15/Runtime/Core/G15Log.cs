using UnityEngine;

namespace Game15.Core
{
    /// <summary>Thin tagged logger so Player.log can be grepped per subsystem.</summary>
    public static class G15Log
    {
        public static void Info(string channel, string msg) => Debug.Log($"[G15:{channel}] {msg}");
        public static void Warn(string channel, string msg) => Debug.LogWarning($"[G15:{channel}] {msg}");
        public static void Error(string channel, string msg) => Debug.LogError($"[G15:{channel}] {msg}");
    }
}
