using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using Game15.Core;
using Game15.Interaction;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Debug = UnityEngine.Debug;

namespace Game15.Editor
{
    /// <summary>E1.2 kit v2: assembles a building = merged shell (Blender) + Interior group (furniture, interior doors, lights) + perimeter doors from ArtSource/layouts/v2/building_sN.json,
    /// bakes navigation with doors open, verifies connectivity, and renders exterior/interior views. CLI: -executeMethod Game15.Editor.BuildingGenerator.VerifyCli -g15-seeds 1,2,3</summary>
    public static class BuildingGenerator
    {
        [Serializable] public class Pl { public string asset; public float[] pos; public float yaw; public bool door; public float open_angle; public string fabric; }
        [Serializable] public class Lt { public float[] pos; public float range, intensity; public float[] color; }
        [Serializable] public class Rm { public string name; public float x0, z0, x1, z1; public int st; }
        [Serializable] public class Pal { public string plaster, accent, steel; }
        [Serializable] public class BLayout { public int seed, Nx, Nz, storeys, enter_storeys; public string kind, roof; public float[] footprint_m; public Pal palette; public Pl[] placements; public Lt[] lights; public Rm[] rooms; public string[] skipped_items, degraded; }
        [Serializable] public class Result { public int seed; public string kind, roof; public float w, d; public int storeys, rooms, roomsReachable, doors, doorwaysPassable, skipped, degraded; public bool ok; public string failure; public double seconds; }
        [Serializable] public class Report { public Result[] results; }

        public static string LayoutPath(int seed) => $"ArtSource/layouts/v2/building_s{seed}.json";
        static GameObject Load(string id) { var h = Directory.GetFiles(G15Paths.Prefabs, id + "_*.prefab"); if (h.Length != 1) throw new FileNotFoundException($"prefab {id}: {h.Length}"); return AssetDatabase.LoadAssetAtPath<GameObject>(h[0].Replace('\\', '/')); }

        public static GameObject Build(BLayout lay, string name, bool exteriorOnly = false)
        {
            var root = new GameObject(name); var shell = new GameObject("Shell"); var interior = new GameObject("Interior"); shell.transform.SetParent(root.transform, false); interior.transform.SetParent(root.transform, false);
            string sid = $"A-{1000 + lay.seed:D4}"; var sh = (GameObject)PrefabUtility.InstantiatePrefab(Load(sid), shell.transform); sh.transform.localPosition = Vector3.zero;
            float W = lay.footprint_m[0], D = lay.footprint_m[1]; float fx = 3f; var cache = new Dictionary<string, GameObject>();
            foreach (var p in lay.placements)
            {
                bool perim = p.door && (Mathf.Abs(p.pos[2]) < 0.01f || Mathf.Abs(p.pos[2] - D) < 0.01f || Mathf.Abs(p.pos[0]) < 0.01f || Mathf.Abs(p.pos[0] - W) < 0.01f);
                if (p.door && p.yaw == 0 && Mathf.Abs(p.pos[2]) < 0.01f && p.pos[1] < 0.1f) fx = p.pos[0] + 0.5f;
                if (exteriorOnly) continue;
                bool furniture = p.asset.StartsWith("A-01"); if (!furniture && !p.door) continue;   // everything else is inside the merged shell
                if (!cache.TryGetValue(p.asset, out var pf)) cache[p.asset] = pf = Load(p.asset);
                Transform parent = (p.door && perim) ? shell.transform : interior.transform; var pos = new Vector3(p.pos[0], p.pos[1], p.pos[2]); var rot = Quaternion.Euler(0, p.yaw, 0);
                if (p.door)
                {
                    var hinge = new GameObject("DoorHinge"); hinge.transform.SetParent(parent, false); hinge.transform.SetPositionAndRotation(pos, rot);
                    var leaf = (GameObject)PrefabUtility.InstantiatePrefab(pf, hinge.transform); leaf.transform.localPosition = Vector3.zero; leaf.transform.localRotation = Quaternion.identity;
                    var d = hinge.AddComponent<Door>(); d.leaf = leaf.transform; d.openAngle = p.open_angle; d.leafCollider = leaf.GetComponent<Collider>(); continue;
                }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(pf, parent); go.transform.SetPositionAndRotation(pos, rot);
                if (!string.IsNullOrEmpty(p.fabric) && p.fabric != "g15_fabric")   // per-instance colour variant (shared textures; breaks only SRP-batcher state, not draw count)
                {
                    var variant = AssetDatabase.LoadAssetAtPath<Material>($"{G15Paths.Materials}/{p.fabric}.mat");
                    if (variant != null) foreach (var r in go.GetComponentsInChildren<MeshRenderer>()) { var ms = r.sharedMaterials; for (int i = 0; i < ms.Length; i++) if (ms[i] != null && ms[i].name == "g15_fabric") ms[i] = variant; r.sharedMaterials = ms; }
                }
            }
            if (!exteriorOnly) foreach (var l in lay.lights) { var g = new GameObject("RoomLight"); g.transform.SetParent(interior.transform, false); g.transform.position = new Vector3(l.pos[0], l.pos[1], l.pos[2]); var li = g.AddComponent<Light>(); li.type = LightType.Point; li.range = l.range; li.intensity = l.intensity; li.color = new Color(l.color[0], l.color[1], l.color[2]); li.shadows = LightShadows.Soft; li.shadowResolution = LightShadowResolution.Medium; }
            var m = new GameObject("FrontDoor"); m.transform.SetParent(root.transform, false); m.transform.position = new Vector3(fx, 0, 0); root.AddComponent<AssetId>().id = $"H-{lay.kind}{lay.seed}"; return root;
        }

        static void Bake(GameObject house, out NavMeshSurface surf)
        {
            var nav = new GameObject("Navigation"); surf = nav.AddComponent<NavMeshSurface>(); surf.collectObjects = CollectObjects.All; surf.useGeometry = NavMeshCollectGeometry.PhysicsColliders; surf.agentTypeID = 0; surf.minRegionArea = 0f; surf.overrideVoxelSize = true; surf.voxelSize = 0.05f;
            var doors = house.GetComponentsInChildren<Door>(true); foreach (var d in doors) d.SetOpen(true, true); Physics.SyncTransforms(); surf.BuildNavMesh(); foreach (var d in doors) d.SetOpen(false, true); Physics.SyncTransforms();
        }
        static bool PathOk(Vector3 a, Vector3 b, NavMeshQueryFilter f) { var p = new NavMeshPath(); return NavMesh.CalculatePath(a, b, f, p) && p.status == NavMeshPathStatus.PathComplete; }

        public static void VerifyCli()
        {
            try
            {
                var cl = new CommandLine(Environment.GetCommandLineArgs()); var seeds = cl.Get("seeds", "1").Split(','); var res = new List<Result>(); bool shots = cl.Has("shots");
                foreach (var ss in seeds)
                {
                    int seed = int.Parse(ss); var sw = Stopwatch.StartNew(); var r = new Result { seed = seed };
                    try { Verify(seed, r, shots); } catch (Exception e) { r.ok = false; r.failure = e.Message; }
                    r.seconds = sw.Elapsed.TotalSeconds; res.Add(r); Debug.Log($"[G15:bld] seed {seed} {r.kind} {r.w}x{r.d} {r.storeys}st ok={r.ok} {r.failure} rooms {r.roomsReachable}/{r.rooms} doorways {r.doorwaysPassable}/{r.doors} {r.seconds:F1}s");
                }
                Directory.CreateDirectory("benchmarks"); File.WriteAllText(cl.Get("report", "benchmarks/E12_v2_variation.json"), JsonUtility.ToJson(new Report { results = res.ToArray() }, true));
                EditorApplication.Exit(res.TrueForAll(x => x.ok) ? 0 : 2);
            }
            catch (Exception e) { Debug.LogError("[G15:bld] " + e); EditorApplication.Exit(1); }
        }

        static void Verify(int seed, Result r, bool shots)
        {
            var lay = JsonUtility.FromJson<BLayout>(File.ReadAllText(LayoutPath(seed))); r.kind = lay.kind; r.roof = lay.roof; r.w = lay.footprint_m[0]; r.d = lay.footprint_m[1]; r.storeys = lay.storeys; r.rooms = lay.rooms.Length; r.skipped = lay.skipped_items.Length; r.degraded = lay.degraded.Length;
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); SetupLighting(r.w, r.d);
            var house = Build(lay, $"B{seed}"); Bake(house, out var surf); var f = new NavMeshQueryFilter { agentTypeID = 0, areaMask = NavMesh.AllAreas };
            Vector3 fd = house.transform.Find("FrontDoor").position; NavMesh.SamplePosition(new Vector3(fd.x, 0, -3), out var start, 3f, f); var bad = new List<string>();
            foreach (var rm in lay.rooms)
            {
                bool reach = false;
                for (int gx = 0; gx < 3 && !reach; gx++) for (int gz = 0; gz < 3 && !reach; gz++)
                { var c = new Vector3(Mathf.Lerp(rm.x0 + 0.4f, rm.x1 - 0.4f, gx / 2f), rm.st * 3f + 0.05f, Mathf.Lerp(rm.z0 + 0.4f, rm.z1 - 0.4f, gz / 2f)); if (NavMesh.SamplePosition(c, out var dst, 0.3f, f) && PathOk(start.position, dst.position, f)) reach = true; }
                if (reach) r.roomsReachable++; else bad.Add("room " + rm.name);
            }
            foreach (var d in house.GetComponentsInChildren<Door>(true))
            {
                r.doors++; var t = d.transform; var a = t.TransformPoint(new Vector3(0.5f, 0.05f, -0.5f)); var b = t.TransformPoint(new Vector3(0.5f, 0.05f, 0.5f));
                if (NavMesh.SamplePosition(a, out var ha, 0.4f, f) && NavMesh.SamplePosition(b, out var hb, 0.4f, f) && PathOk(ha.position, hb.position, f)) r.doorwaysPassable++; else bad.Add($"door@{t.position:F1}");
            }
            r.ok = bad.Count == 0 && r.skipped == 0; if (!r.ok) r.failure = r.skipped > 0 ? "skipped: " + string.Join(",", lay.skipped_items) : "unreachable: " + string.Join(",", bad);
            if (shots) { var cam = PreviewRenderer.MakeCam(); float cx = r.w / 2, cz = r.d / 2; float R = Mathf.Max(r.w, r.d) * 0.9f + 6f; float hy = 2.2f + r.storeys * 1.0f;
                cam.transform.position = new Vector3(cx - R * 0.55f, hy, -R * 0.85f); cam.transform.LookAt(new Vector3(cx, r.storeys * 1.4f, cz)); cam.fieldOfView = 55; PreviewRenderer.Shot(cam, $"Captures/v2/b{seed}_{lay.kind}_front.png", 1280, 720);
                cam.transform.position = new Vector3(cx + R * 0.55f, hy, cz + R * 0.85f + 4); cam.transform.LookAt(new Vector3(cx, r.storeys * 1.4f, cz)); PreviewRenderer.Shot(cam, $"Captures/v2/b{seed}_{lay.kind}_back.png", 1280, 720);
                UnityEngine.Object.DestroyImmediate(cam.gameObject); }
        }

        public const string Stress2ScenePath = "Assets/Game15/Scenes/Stress2.unity";
        /// <summary>E1.2 WS1 on kit v2: 12 building prefabs (full: shell + Interior group) and 12 exterior-only prefabs, and the Stress2 scene (reuses StressSpawner reps: M all-active, J inactive interiors, E exterior-only).</summary>
        public static void GenerateStress2Cli()
        {
            try
            {
                Directory.CreateDirectory(G15Paths.Prefabs + "/Stress2"); var full = new GameObject[12]; var ext = new GameObject[12];
                for (int i = 0; i < 12; i++)
                {
                    int seed = i + 1; var lay = JsonUtility.FromJson<BLayout>(File.ReadAllText(LayoutPath(seed)));
                    var g = Build(lay, $"B{seed}"); full[i] = PrefabUtility.SaveAsPrefabAsset(g, $"{G15Paths.Prefabs}/Stress2/B{seed}.prefab"); UnityEngine.Object.DestroyImmediate(g);
                    var root = new GameObject($"BE{seed}"); var shell = new GameObject("Shell"); shell.transform.SetParent(root.transform, false); var sh = (GameObject)PrefabUtility.InstantiatePrefab(Load($"A-{2000 + seed:D4}"), shell.transform); sh.transform.localPosition = Vector3.zero;
                    var fdm = new GameObject("FrontDoor"); fdm.transform.SetParent(root.transform, false); fdm.transform.position = new Vector3(3f, 0, 0); ext[i] = PrefabUtility.SaveAsPrefabAsset(root, $"{G15Paths.Prefabs}/Stress2/BE{seed}.prefab"); UnityEngine.Object.DestroyImmediate(root);
                }
                var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                var cam = new GameObject("Main Camera") { tag = "MainCamera" }; var c = cam.AddComponent<Camera>(); c.fieldOfView = 60; c.farClipPlane = 600; cam.AddComponent<AudioListener>(); cam.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = true;
                SetupLighting(0, 0); var gnd = GameObject.Find("Ground"); gnd.transform.position = new Vector3(100, -0.02f, 120); gnd.transform.localScale = new Vector3(60, 1, 60);
                var boot = new GameObject("Bootstrap"); boot.AddComponent<Benchmark.BenchmarkRunner>(); boot.AddComponent<Benchmark.DebugPanel>().visible = false; var sp = boot.AddComponent<Benchmark.StressSpawner>(); sp.modular = full; sp.merged = full; sp.exteriorOnly = ext;
                var vol = new GameObject("PostFX"); var v = vol.AddComponent<Volume>(); v.isGlobal = true; var prof = ScriptableObject.CreateInstance<VolumeProfile>(); prof.Add<Tonemapping>().mode.Override(TonemappingMode.ACES); var bl = prof.Add<Bloom>(); bl.intensity.Override(0.15f); bl.threshold.Override(1.1f);
                string vp = G15Paths.Generated + "/Settings/Stress2_Volume.asset"; if (AssetDatabase.LoadAssetAtPath<VolumeProfile>(vp) != null) AssetDatabase.DeleteAsset(vp); AssetDatabase.CreateAsset(prof, vp); v.sharedProfile = prof;
                EditorSceneManager.SaveScene(scene, Stress2ScenePath); Debug.Log("[G15:bld] generated " + Stress2ScenePath); EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:bld] " + e); EditorApplication.Exit(1); }
        }

        /// <summary>Saves baked review/test scenes Assets/Game15/Scenes/V2/Bld_sN.unity (navmesh asset alongside, doors closed). CLI: -g15-seeds 1,4,5,9</summary>
        public static void GenerateScenesCli()
        {
            try
            {
                var cl = new CommandLine(Environment.GetCommandLineArgs()); Directory.CreateDirectory("Assets/Game15/Scenes/V2");
                foreach (var ss in cl.Get("seeds", "1,4,5,9").Split(','))
                {
                    int seed = int.Parse(ss); var lay = JsonUtility.FromJson<BLayout>(File.ReadAllText(LayoutPath(seed))); var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                    var cam = new GameObject("Main Camera") { tag = "MainCamera" }; cam.AddComponent<Camera>(); cam.AddComponent<AudioListener>(); SetupLighting(lay.footprint_m[0], lay.footprint_m[1]);
                    var house = Build(lay, $"B{seed}"); Bake(house, out var surf);
                    string navPath = $"{G15Paths.Generated}/Settings/Bld_s{seed}_NavMesh.asset"; if (AssetDatabase.LoadAssetAtPath<NavMeshData>(navPath) != null) AssetDatabase.DeleteAsset(navPath); AssetDatabase.CreateAsset(surf.navMeshData, navPath);
                    EditorSceneManager.SaveScene(scene, $"Assets/Game15/Scenes/V2/Bld_s{seed}.unity"); Debug.Log($"[G15:bld] scene s{seed} saved");
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:bld] " + e); EditorApplication.Exit(1); }
        }

        /// <summary>Close-ups (door/window at 4 m, balcony, roof) and one collision-free interior view per room; CLI: -g15-seeds 1,4,5,9 -g15-out Captures/v2d</summary>
        public static void DetailShotsCli()
        {
            try
            {
                var cl = new CommandLine(Environment.GetCommandLineArgs()); string dir = cl.Get("out", "Captures/v2d");
                foreach (var ss in cl.Get("seeds", "4").Split(','))
                {
                    int seed = int.Parse(ss); var lay = JsonUtility.FromJson<BLayout>(File.ReadAllText(LayoutPath(seed))); float W = lay.footprint_m[0], D = lay.footprint_m[1];
                    EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); SetupLighting(W, D); var house = Build(lay, $"B{seed}"); Physics.SyncTransforms(); var cam = PreviewRenderer.MakeCam(); float fx = house.transform.Find("FrontDoor").position.x;
                    void Shot(string n, Vector3 p, Vector3 look, float fov) { cam.transform.position = p; cam.transform.LookAt(look); cam.fieldOfView = fov; PreviewRenderer.Shot(cam, $"{dir}/s{seed}_{lay.kind}_{n}.png", 1600, 900); }
                    Shot("close_door", new Vector3(fx, 1.7f, -4.2f), new Vector3(fx, 1.6f, 0), 62); Shot("close_facade", new Vector3(W * 0.3f, 1.8f, -6.5f), new Vector3(W * 0.35f, 3.2f, 0), 62);
                    if (lay.storeys >= 2) Shot("close_upper", new Vector3(W * 0.5f, 4.2f, -7f), new Vector3(W * 0.5f, 4.6f, 0), 58);
                    Shot("roof", new Vector3(W / 2, lay.storeys * 3f + 9f, -9f), new Vector3(W / 2, lay.storeys * 3f, D * 0.45f), 60); Shot("corner", new Vector3(-5f, 2.5f, -5f), new Vector3(1.5f, 2.2f, 1.5f), 65);
                    foreach (var rm in lay.rooms)
                    {
                        if (rm.name != "living" && rm.name != "kitchen" && rm.name != "bed_a" && rm.name != "hall") continue; float y = rm.st * 3f; var c = new Vector3((rm.x0 + rm.x1) / 2, y + 1.0f, (rm.z0 + rm.z1) / 2);
                        foreach (var (fx2, fz2) in new[] { (0f, 0f), (1f, 1f), (1f, 0f), (0f, 1f) })
                        { var p = new Vector3(Mathf.Lerp(rm.x0 + 0.5f, rm.x1 - 0.5f, fx2), y + 1.6f, Mathf.Lerp(rm.z0 + 0.5f, rm.z1 - 0.5f, fz2)); if (Physics.CheckSphere(p, 0.35f) || Physics.CheckCapsule(p - Vector3.up * 1.1f, p, 0.3f)) continue; Shot("room_" + rm.name, p, c, 78); break; }
                    }
                    UnityEngine.Object.DestroyImmediate(cam.gameObject);
                }
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:bld] " + e); EditorApplication.Exit(1); }
        }

        public static void SetupLighting(float w, float d)
        {
            var sun = new GameObject("Sun"); var l = sun.AddComponent<Light>(); l.type = LightType.Directional; l.shadows = LightShadows.Soft; l.intensity = 2.0f; l.color = new Color(1f, 0.96f, 0.9f); sun.transform.rotation = Quaternion.Euler(48, -35, 0); RenderSettings.sun = l;
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.name = "Ground"; ground.transform.position = new Vector3(w / 2, -0.02f, d / 2); ground.transform.localScale = new Vector3(12, 1, 12); ground.isStatic = true;
            ground.GetComponent<MeshRenderer>().sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(G15Paths.Materials + "/g15_concrete.mat");
        }
    }
}
