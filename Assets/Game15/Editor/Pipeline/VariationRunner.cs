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
using Debug = UnityEngine.Debug;

namespace Game15.Editor
{
    /// <summary>E1 scalability/variation test (R1/R7): builds many seeded house variants, bakes navigation, validates connectivity, captures one exterior view each.
    /// CLI: -executeMethod Game15.Editor.VariationRunner.Cli -g15-seeds 1,2,3 (layouts in ArtSource/layouts/variants/house_s{seed}.json)</summary>
    public static class VariationRunner
    {
        [Serializable] public class Result { public int seed; public bool ok; public string failure; public double unitySeconds; public int placements, doors, skipped, degraded, rooms, roomsReachable, doorwaysPassable; public float roofRise; public long tris; }
        [Serializable] public class Report { public Result[] results; public double totalUnitySeconds; }

        public static void Cli()
        {
            try
            {
                var cl = new CommandLine(Environment.GetCommandLineArgs()); var seeds = cl.Get("seeds", "1").Split(','); var results = new List<Result>(); double total = 0;
                foreach (var ss in seeds)
                {
                    int seed = int.Parse(ss); var sw = Stopwatch.StartNew(); var r = new Result { seed = seed };
                    try { Run(seed, r); } catch (Exception e) { r.ok = false; r.failure = e.Message; }
                    r.unitySeconds = sw.Elapsed.TotalSeconds; total += r.unitySeconds; results.Add(r);
                    Debug.Log($"[G15:variation] seed {seed}: ok={r.ok} {r.failure} rooms {r.roomsReachable}/{r.rooms} doorways {r.doorwaysPassable}/{r.doors} {r.unitySeconds:F1}s");
                }
                Directory.CreateDirectory("benchmarks");
                File.WriteAllText("benchmarks/E1_variation.json", JsonUtility.ToJson(new Report { results = results.ToArray(), totalUnitySeconds = total }, true));
                bool all = results.TrueForAll(x => x.ok); EditorApplication.Exit(all ? 0 : 2);
            }
            catch (Exception e) { Debug.LogError("[G15:variation] " + e); EditorApplication.Exit(1); }
        }

        static void Run(int seed, Result r)
        {
            var lay = JsonUtility.FromJson<HouseGenerator.Layout>(File.ReadAllText($"ArtSource/layouts/variants/house_s{seed}.json"));
            r.placements = lay.placements.Length; r.rooms = lay.rooms.Length; r.roofRise = lay.roof_rise; r.skipped = lay.skipped_items != null ? lay.skipped_items.Length : 0; r.degraded = lay.degraded != null ? lay.degraded.Length : 0;
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var sun = new GameObject("Sun"); var l = sun.AddComponent<Light>(); l.type = LightType.Directional; l.shadows = LightShadows.Soft; l.intensity = 2f; sun.transform.rotation = Quaternion.Euler(48, -35, 0); RenderSettings.sun = l;
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.position = new Vector3(4, -0.02f, 5); ground.transform.localScale = new Vector3(12, 1, 12);
            ground.GetComponent<MeshRenderer>().sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(G15Paths.Materials + "/g15_concrete.mat");
            var house = HouseGenerator.BuildHouse(lay, $"House_s{seed}"); r.doors = house.GetComponentsInChildren<Door>().Length;
            foreach (var mf in house.GetComponentsInChildren<MeshFilter>()) { if (mf.name.Contains("_LOD") && !mf.name.EndsWith("_LOD0")) continue; for (int s = 0; s < mf.sharedMesh.subMeshCount; s++) r.tris += mf.sharedMesh.GetIndexCount(s) / 3; }
            var nav = new GameObject("Navigation"); var surf = nav.AddComponent<NavMeshSurface>();
            surf.collectObjects = CollectObjects.All; surf.useGeometry = NavMeshCollectGeometry.PhysicsColliders; surf.agentTypeID = 0; surf.minRegionArea = 0f; surf.overrideVoxelSize = true; surf.voxelSize = 0.05f;
            var doors = house.GetComponentsInChildren<Door>(); foreach (var d in doors) d.SetOpen(true, true); Physics.SyncTransforms();
            surf.BuildNavMesh(); foreach (var d in doors) d.SetOpen(false, true); Physics.SyncTransforms();
            var f = new NavMeshQueryFilter { agentTypeID = 0, areaMask = NavMesh.AllAreas };
            // front door position -> outdoor start
            Vector3 startPos = new Vector3(3, 0, -3); foreach (var pl in lay.placements) if (pl.door && pl.yaw == 0 && Mathf.Abs(pl.pos[2]) < 0.01f && pl.pos[1] < 0.1f) startPos = new Vector3(pl.pos[0] + 0.5f, 0, -3);
            if (!NavMesh.SamplePosition(startPos, out var start, 3f, f)) throw new Exception("outdoor start not on navmesh");
            var bad = new List<string>();
            foreach (var room in lay.rooms)
            {
                // a room counts as reachable if ANY point of a 3x3 sample grid snaps to the navmesh and connects to the outdoor start
                bool reach = false;
                for (int gx = 0; gx < 3 && !reach; gx++) for (int gz = 0; gz < 3 && !reach; gz++)
                {
                    var c = new Vector3(Mathf.Lerp(room.x0 + 0.4f, room.x1 - 0.4f, gx / 2f), room.st * 3f + 0.05f, Mathf.Lerp(room.z0 + 0.4f, room.z1 - 0.4f, gz / 2f));
                    if (NavMesh.SamplePosition(c, out var dest, 0.3f, f) && PathComplete(start.position, dest.position, f)) reach = true;
                }
                if (reach) r.roomsReachable++; else bad.Add("room " + room.name);
            }
            foreach (var d in doors)
            {
                var t = d.transform; var a = t.TransformPoint(new Vector3(0.5f, 0.05f, -0.5f)); var b = t.TransformPoint(new Vector3(0.5f, 0.05f, 0.5f));
                if (NavMesh.SamplePosition(a, out var ha, 0.4f, f) && NavMesh.SamplePosition(b, out var hb, 0.4f, f) && PathComplete(ha.position, hb.position, f)) r.doorwaysPassable++; else bad.Add($"door@{t.position:F1}");
            }
            // one exterior view per variant
            var cam = PreviewRenderer.MakeCam(); cam.transform.position = new Vector3(-8, 3.8f, -11); cam.transform.LookAt(new Vector3(4, 3.2f, 5)); cam.fieldOfView = 65;
            PreviewRenderer.Shot(cam, $"Captures/variants/house_s{seed}.png", 960, 540);
            r.ok = bad.Count == 0 && r.skipped == 0; if (!r.ok) r.failure = r.skipped > 0 ? "skipped furniture: " + string.Join(",", lay.skipped_items) : "unreachable: " + string.Join(",", bad);
            UnityEngine.Object.DestroyImmediate(cam.gameObject);
        }

        static bool PathComplete(Vector3 a, Vector3 b, NavMeshQueryFilter f) { var p = new NavMeshPath(); return NavMesh.CalculatePath(a, b, f, p) && p.status == NavMeshPathStatus.PathComplete; }
    }
}
