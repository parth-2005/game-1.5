using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game15.Editor
{
    /// <summary>Idempotent project settings for Game 1.5. Run via -executeMethod Game15.Editor.ProjectConfigurator.Apply.</summary>
    public static class ProjectConfigurator
    {
        [MenuItem("Game15/Apply Project Settings")]
        public static void Apply()
        {
            PlayerSettings.companyName = "Game15Lab";
            PlayerSettings.productName = "Game15";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.defaultScreenWidth = 1920; PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
            PlayerSettings.runInBackground = true;
            PlayerSettings.enableFrameTimingStats = true;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64, new[] { GraphicsDeviceType.Vulkan });
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
            AssetDatabase.SaveAssets();
            Debug.Log("[G15:config] project settings applied");
        }
    }
}
