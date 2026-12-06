using System.IO;
using Game15.Benchmark;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game15.Editor
{
    /// <summary>Deterministically (re)generates scenes. E0 baseline = ground + sun + camera + bench harness.</summary>
    public static class SceneGenerator
    {
        public const string BaselinePath = "Assets/Game15/Scenes/Baseline_Empty.unity";

        [MenuItem("Game15/Generate Baseline Scene")]
        public static void GenerateBaseline()
        {
            Directory.CreateDirectory("Assets/Game15/Scenes");
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            var cam = new GameObject("Main Camera") { tag = "MainCamera" };
            var c = cam.AddComponent<Camera>(); c.fieldOfView = 60; c.nearClipPlane = 0.1f; c.farClipPlane = 500f;
            cam.AddComponent<AudioListener>();
            cam.transform.position = new Vector3(25, 6, 0);

            var sun = new GameObject("Sun"); var l = sun.AddComponent<Light>();
            l.type = LightType.Directional; l.shadows = LightShadows.Soft; l.intensity = 1.2f;
            sun.transform.rotation = Quaternion.Euler(50, -30, 0);

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "Ground"; ground.transform.localScale = new Vector3(40, 1, 40);

            var boot = new GameObject("Bootstrap");
            var runner = boot.AddComponent<BenchmarkRunner>();
            runner.cameraRig = cam.transform;
            boot.AddComponent<DebugPanel>();

            EditorSceneManager.SaveScene(scene, BaselinePath);
            var scenes = new[] { new EditorBuildSettingsScene(BaselinePath, true) };
            EditorBuildSettings.scenes = scenes;
            Debug.Log("[G15:scene] generated " + BaselinePath);
        }
    }
}
