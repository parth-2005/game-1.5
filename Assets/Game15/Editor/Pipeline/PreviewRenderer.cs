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

        static readonly View[] ExteriorViews =
        {
            new View("ext_front_left",  new Vector3(-8, 3.5f, -11), new Vector3(4, 3.2f, 5)),
            new View("ext_front_right", new Vector3(16, 3.5f, -11), new Vector3(4, 3.2f, 5)),
            new View("ext_back_left",   new Vector3(-8, 3.5f, 21), new Vector3(4, 3.2f, 5)),
            new View("ext_back_right",  new Vector3(16, 3.5f, 21), new Vector3(4, 3.2f, 5)),
        };

        public static Camera MakeCam()
        {
            var go = new GameObject("PreviewCam"); var c = go.AddComponent<Camera>(); c.nearClipPlane = 0.05f; c.farClipPlane = 300; c.clearFlags = CameraClearFlags.Skybox;
            go.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = true; return c;
        }

        public static void Shot(Camera cam, string path, int w, int h)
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
                var cl = new CommandLine(Environment.GetCommandLineArgs());
                EditorSceneManager.OpenScene(cl.Get("scenepath", HouseGenerator.ScenePath), OpenSceneMode.Single);
                var lay = JsonUtility.FromJson<HouseGenerator.Layout>(File.ReadAllText(cl.Get("layout", HouseGenerator.LayoutPath)));
                string dir = Out("Captures/house"); var cam = MakeCam(); Physics.SyncTransforms(); int n = 0;
                foreach (var v in ExteriorViews) { cam.transform.position = v.pos; cam.transform.LookAt(v.look); cam.fieldOfView = v.fov; Shot(cam, $"{dir}/{v.name}.png", 1920, 1080); n++; }
                // front door: closed, then open (instant), from outside
                Door front = null; foreach (var d in UnityEngine.Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) if (d.transform.position.y < 0.1f && Mathf.Abs(d.transform.position.z) < 0.01f) front = d;
                if (front != null)
                {
                    var c0 = front.transform.position + new Vector3(0.5f, 0, 0); cam.fieldOfView = 70;
                    cam.transform.position = c0 + new Vector3(0.3f, 1.7f, -4.5f); cam.transform.LookAt(c0 + new Vector3(0, 1.2f, 0)); Shot(cam, $"{dir}/ext_front_door_closed.png", 1920, 1080);
                    front.SetOpen(true, true); Physics.SyncTransforms(); Shot(cam, $"{dir}/ext_front_door_open.png", 1920, 1080); front.SetOpen(false, true); Physics.SyncTransforms(); n += 2;
                }
                // one collision-free eye-height view per room: try the four corners, look at the room centre
                foreach (var r in lay.rooms)
                {
                    float y = r.st * 3f; var centre = new Vector3((r.x0 + r.x1) / 2, y + 1.0f, (r.z0 + r.z1) / 2); bool done = false;
                    foreach (var (fx, fz) in new[] { (0f, 0f), (1f, 1f), (1f, 0f), (0f, 1f) })
                    {
                        var p = new Vector3(Mathf.Lerp(r.x0 + 0.5f, r.x1 - 0.5f, fx), y + 1.6f, Mathf.Lerp(r.z0 + 0.5f, r.z1 - 0.5f, fz));
                        if (Physics.CheckSphere(p, 0.35f) || Physics.CheckCapsule(p - Vector3.up * 1.1f, p, 0.3f)) continue;
                        cam.transform.position = p; cam.transform.LookAt(centre); cam.fieldOfView = 80; Shot(cam, $"{dir}/room_{r.name}.png", 1920, 1080); n++; done = true; break;
                    }
                    if (!done) Debug.LogWarning($"[G15:preview] no collision-free camera for room {r.name}");
                }
                // stairs from the foot landing
                cam.transform.position = new Vector3(1.0f, 1.6f, 9.4f); cam.transform.LookAt(new Vector3(1.0f, 2.2f, 5.0f)); cam.fieldOfView = 75; Shot(cam, $"{dir}/stairs_from_foot.png", 1920, 1080); n++;
                Debug.Log($"[G15:preview] {n} views -> {dir}");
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
                var idf = new CommandLine(Environment.GetCommandLineArgs()).Get("ids", ""); var idl = idf.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
                foreach (var pp in Directory.GetFiles(G15Paths.Prefabs, "A-*.prefab"))
                {
                    if (idl.Length > 0 && !Array.Exists(idl, x => Path.GetFileName(pp).StartsWith(x))) continue;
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
