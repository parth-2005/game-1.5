using UnityEditor;
using UnityEngine.Rendering.Universal;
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

            // ---- Build/runtime: quality-first, deterministic pacing (ADR-009) ----
            PlayerSettings.bakeCollisionMeshes = true;      // pre-cook physics meshes at build time (faster loads, no first-use hitch)
            PlayerSettings.gcIncremental = true;            // spread GC work over frames
            PlayerSettings.graphicsJobs = true; PlayerSettings.MTRendering = true;
            PlayerSettings.SetManagedStrippingLevel(UnityEditor.Build.NamedBuildTarget.Standalone, ManagedStrippingLevel.Low);

            // ---- Graphics: URP asset (PC): MSAA 4x, 4096 main shadow map, 4 cascades, soft shadows (high), HDR ----
            var urp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/PC_RPAsset.asset");
            if (urp != null)
            {
                Set(urp, "m_MSAA", 4); Set(urp, "m_MainLightShadowmapResolution", 4096); Set(urp, "m_AdditionalLightsShadowmapResolution", 2048);
                Set(urp, "m_ShadowCascadeCount", 4); Set(urp, "m_ShadowDistance", 60f); Set(urp, "m_SoftShadowQuality", 3); Set(urp, "m_SupportsHDR", 1);
                Set(urp, "m_ColorGradingLutSize", 32);
            }

            // ---- Physics: 60 Hz fixed step, more solver iterations (stability for doors/stairs/characters/props) ----
            var time = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TimeManager.asset")[0];
            Set(time, "Fixed Timestep.m_Count", 2352000);   // rational time: rate 141,120,000 ticks/s, so 2,352,000 ticks = 1/60 s
            var dyn = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/DynamicsManager.asset")[0];
            Set(dyn, "m_DefaultSolverIterations", 12); Set(dyn, "m_DefaultSolverVelocityIterations", 4);
            AssetDatabase.SaveAssets();
            Debug.Log("[G15:config] project settings applied");
        }

        static void Set(Object o, string prop, int v) { var so = new SerializedObject(o); var p = so.FindProperty(prop); if (p == null) throw new System.Exception("missing property " + prop); p.intValue = v; so.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(o); }
        static void Set(Object o, string prop, float v) { var so = new SerializedObject(o); var p = so.FindProperty(prop); if (p == null) throw new System.Exception("missing property " + prop); p.floatValue = v; so.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(o); }
    }
}
