using System;
using System.Collections.Generic;
using System.IO;
using Game15.Core;
using Game15.Interaction;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Game15.Editor
{
    /// <summary>Automated visual capture for agent self-inspection and human review: fixed-camera views and asset turntables.
    /// CLI: -executeMethod Game15.Editor.PreviewRenderer.HouseViewsCli / TurntablesCli  [-g15-out DIR]. Needs a graphics-capable editor (no -nographics).</summary>
    public static class PreviewRenderer
    {
        struct View { public string name; public Vector3 pos, look; public float fov; public View(string n, Vector3 p, Vector3 l, float f = 65) { name = n; pos = p; look = l; fov = f; } }

        static readonly View[] HouseViews =
        {
            new View("ext_front_left",  new Vector3(-7, 3.5f, -10), new Vector3(4, 3.2f, 4)),
            new View("ext_front_right", new Vector3(15, 3.5f, -10), new Vector3(4, 3.2f, 4)),
            new View("ext_back_left",   new Vector3(-7, 3.5f, 18), new Vector3(4, 3.2f, 4)),
            new View("ext_front_door",  new Vector3(3, 1.7f, -5), new Vector3(3, 1.5f, 0), 70),
            new View("int_living",      new Vector3(0.6f, 1.6f, 0.6f), new Vector3(3.2f, 1.0f, 3.0f), 80),
            new View("int_kitchen",     new Vector3(4.5f, 1.6f, 0.5f), new Vector3(6.8f, 1.0f, 2.6f), 80),
            new View("int_hall_stairs", new Vector3(3.5f, 1.6f, 4.6f), new Vector3(0.8f, 1.6f, 7.0f), 80),
            new View("int_study",       new Vector3(7.5f, 1.6f, 4.5f), new Vector3(5.5f, 1.0f, 7.0f), 80),
            new View("up_bedroom_a",    new Vector3(3.0f, 4.6f, 3.4f), new Vector3(1.0f, 3.7f, 1.2f), 80),
            new View("up_bedroom_b",    new Vector3(4.5f, 4.6f, 0.5f), new Vector3(6.8f, 3.8f, 2.0f), 80),
        };

        static Camera MakeCam()
        {
            var go = new GameObject("PreviewCam"); var c = go.AddComponent<Camera>(); c.nearClipPlane = 0.05f; c.farClipPlane = 300; c.clearFlags = CameraClearFlags.Skybox;
            go.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = true; return c;
        }

        static void Shot(Camera cam, string path, int w, int h)
        {
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 1 };
            QualitySettings.streamingMipmapsActive = false;   // capture must not depend on async mip streaming
            cam.targetTexture = rt; cam.Render(); cam.Render();   // first pass warms shaders/textures; second is kept
            RenderTexture.active = rt;
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            Directory.CreateDirectory(Path.GetDirectoryName(path)); File.WriteAllBytes(path, tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(tex);
        }

        static string Out(string def) => new CommandLine(Environment.GetCommandLineArgs()).Get("out", def);

        public static void HouseViewsCli()
        {
            try
            {
                string scenePath = new CommandLine(Environment.GetCommandLineArgs()).Get("scenepath", HouseGenerator.ScenePath);
                EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
                string dir = Out("Captures/house"); var cam = MakeCam();
                // open one interior door for the open-state check
                foreach (var d in UnityEngine.Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) { if (d.transform.position.y < 0.5f && d.transform.position.z > 3.9f && d.transform.position.z < 4.1f) d.SetOpen(true, true); }
                foreach (var v in HouseViews)
                {
                    cam.transform.position = v.pos; cam.transform.LookAt(v.look); cam.fieldOfView = v.fov; Shot(cam, $"{dir}/{v.name}.png", 1920, 1080);
                }
                Debug.Log($"[G15:preview] {HouseViews.Length} views -> {dir}");
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:preview] " + e); EditorApplication.Exit(1); }
        }

        public static void TurntablesCli()
        {
            try
            {
                string dir = Out("Captures/turntables");
                var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                var sun = new GameObject("Sun"); var l = sun.AddComponent<Light>(); l.type = LightType.Directional; l.intensity = 2f; l.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(45, -40, 0);
                var fill = new GameObject("Fill"); var fl = fill.AddComponent<Light>(); fl.type = LightType.Directional; fl.intensity = 0.6f; fill.transform.rotation = Quaternion.Euler(30, 140, 0);
                var floor = GameObject.CreatePrimitive(PrimitiveType.Plane); floor.transform.localScale = new Vector3(2, 1, 2);
                floor.GetComponent<MeshRenderer>().sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(G15Paths.Materials + "/g15_concrete.mat");
                var cam = MakeCam(); int n = 0;
                foreach (var pp in Directory.GetFiles(G15Paths.Prefabs, "A-*.prefab"))
                {
                    var pf = AssetDatabase.LoadAssetAtPath<GameObject>(pp.Replace('\\', '/')); var inst = (GameObject)PrefabUtility.InstantiatePrefab(pf);
                    var rs = inst.GetComponentsInChildren<Renderer>(); Bounds b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
                    float rad = Mathf.Max(b.extents.magnitude * 1.7f, 0.8f);
                    string id = Path.GetFileNameWithoutExtension(pp);
                    floor.transform.position = new Vector3(0, b.min.y - 0.001f, 0); floor.transform.localScale = Vector3.one * Mathf.Max(1f, rad * 0.4f);
                    for (int k = 0; k < 4; k++)
                    {
                        float a = (k * 90f + 35f) * Mathf.Deg2Rad;
                        cam.transform.position = b.center + new Vector3(Mathf.Sin(a) * rad, rad * 0.35f, -Mathf.Cos(a) * rad); cam.transform.LookAt(b.center); cam.fieldOfView = 40;
                        Shot(cam, $"{dir}/{id}_{k}.png", 512, 512);
                    }
                    UnityEngine.Object.DestroyImmediate(inst); n++;
                }
                Debug.Log($"[G15:preview] turntables for {n} prefabs -> {dir}");
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:preview] " + e); EditorApplication.Exit(1); }
        }
    }
}
