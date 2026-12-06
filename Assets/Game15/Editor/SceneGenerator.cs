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
        public static void GenerateBaseline() => GenerateBaseline(BaselinePath, true);

        /// <summary>Generates the baseline scene at <paramref name="path"/>. Output is semantically deterministic
        /// (see <see cref="Signature"/>) but not byte-identical: Unity assigns random fileIDs on creation.</summary>
        public static void GenerateBaseline(string path, bool registerInBuild)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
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

            EditorSceneManager.SaveScene(scene, path);
            if (registerInBuild) EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(path, true) };
            Debug.Log("[G15:scene] generated " + path);
        }

        /// <summary>Order-independent semantic fingerprint: names, transforms, component types, key light/camera values.</summary>
        public static string Signature(Scene scene)
        {
            var lines = new System.Collections.Generic.List<string>();
            foreach (var root in scene.GetRootGameObjects())
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                {
                    var comps = new System.Collections.Generic.List<string>();
                    foreach (var c in t.GetComponents<Component>()) if (c != null) comps.Add(c.GetType().Name);
                    comps.Sort();
                    var l = t.GetComponent<Light>();
                    lines.Add($"{t.name}|{t.position:F3}|{t.rotation.eulerAngles:F2}|{t.localScale:F3}|{string.Join(",", comps)}|{(l != null ? l.type + "/" + l.shadows + "/" + l.intensity : "")}");
                }
            lines.Sort();
            return string.Join("\n", lines);
        }
    }
}
