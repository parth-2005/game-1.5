using System;
using System.Collections.Generic;
using System.IO;
using Game15.Benchmark;
using Game15.Core;
using Game15.Interaction;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Unity.AI.Navigation;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Game15.Editor
{
    /// <summary>Route A: Unity modular assembly from ArtSource/layouts/*.json into a house prefab, plus the E1 review scene.</summary>
    public static class HouseGenerator
    {
        [Serializable] public class Placement { public string asset; public float[] pos; public float yaw; public bool door; public float open_angle; public float roof_rise, roof_span; }
        [Serializable] public class LightDef { public float[] pos; public float range, intensity; public float[] color; }
        [Serializable] public class Room { public string name; public float x0, z0, x1, z1; public int st; }
        [Serializable] public class Layout { public int seed; public float roof_rise; public Placement[] placements; public LightDef[] lights; public Room[] rooms; public string[] skipped_items, degraded; }

        public const string LayoutPath = "ArtSource/layouts/house_01.json";
        public const string HousePrefab = G15Paths.Generated + "/Prefabs/House_Modular.prefab";
        public const string ScenePath = "Assets/Game15/Scenes/E1_House.unity";

        static GameObject LoadPrefab(string id)
        {
            var hits = Directory.GetFiles(G15Paths.Prefabs, id + "_*.prefab");
            if (hits.Length != 1) throw new FileNotFoundException($"prefab for {id}: {hits.Length} matches");
            return AssetDatabase.LoadAssetAtPath<GameObject>(hits[0].Replace('\\', '/'));
        }

        public static GameObject BuildHouse(Layout lay, string name, HashSet<string> skipAssets = null, string shellId = null)
        {
            var root = new GameObject(name); var cache = new Dictionary<string, GameObject>(); int doors = 0;
            if (shellId != null) { var shell = (GameObject)PrefabUtility.InstantiatePrefab(LoadPrefab(shellId), root.transform); shell.transform.localPosition = Vector3.zero; }
            foreach (var p in lay.placements)
            {
                if (skipAssets != null && skipAssets.Contains(p.asset)) continue;
                if (!cache.TryGetValue(p.asset, out var pf)) cache[p.asset] = pf = LoadPrefab(p.asset);
                var pos = new Vector3(p.pos[0], p.pos[1], p.pos[2]); var rot = Quaternion.Euler(0, p.yaw, 0);
                if (p.door)
                {
                    var hinge = new GameObject("DoorHinge"); hinge.transform.SetParent(root.transform, false); hinge.transform.SetPositionAndRotation(pos, rot);
                    var leaf = (GameObject)PrefabUtility.InstantiatePrefab(pf, hinge.transform); leaf.transform.localPosition = Vector3.zero; leaf.transform.localRotation = Quaternion.identity;
                    var d = hinge.AddComponent<Door>(); d.leaf = leaf.transform; d.openAngle = p.open_angle; d.leafCollider = leaf.GetComponent<Collider>(); doors++;
                    continue;
                }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(pf, root.transform); go.transform.SetPositionAndRotation(pos, rot);
                if (p.roof_rise > 0) go.transform.localScale = new Vector3(1, p.roof_rise / 2.4f, p.roof_span > 0 ? p.roof_span / 8f : 1f);
            }
            foreach (var l in lay.lights)
            {
                var g = new GameObject("RoomLight"); g.transform.SetParent(root.transform, false); g.transform.position = new Vector3(l.pos[0], l.pos[1], l.pos[2]);
                var li = g.AddComponent<Light>(); li.type = LightType.Point; li.range = l.range; li.intensity = l.intensity; li.color = new Color(l.color[0], l.color[1], l.color[2]); li.shadows = LightShadows.Soft; li.shadowResolution = UnityEngine.Rendering.LightShadowResolution.Medium;
            }
            var id = root.AddComponent<AssetId>(); id.id = "H-0001"; id.origin = "procedural";
            Debug.Log($"[G15:house] {name}: placements={lay.placements.Length} doors={doors}");
            return root;
        }

        [MenuItem("Game15/Generate E1 House + Scene")]
        public static void Generate()
        {
            var lay = JsonUtility.FromJson<Layout>(File.ReadAllText(LayoutPath));
            var house = BuildHouse(lay, "House_Modular");
            PrefabUtility.SaveAsPrefabAsset(house, HousePrefab); UnityEngine.Object.DestroyImmediate(house);
            BuildScene(HousePrefab, ScenePath, "E1_NavMesh", true);
        }

        public static readonly HashSet<string> ArchAssets = new HashSet<string> { "A-0001", "A-0002", "A-0003", "A-0004", "A-0005", "A-0006", "A-0007", "A-0009", "A-0010", "A-0011", "A-0012" };
        public const string HousePrefabB = G15Paths.Generated + "/Prefabs/House_BlenderShell.prefab";
        public const string ScenePathB = "Assets/Game15/Scenes/E1_House_Blender.unity";

        /// <summary>Route B: static architecture from the merged Blender shell (A-0050); furniture and doors are the same instanced prefabs as route A.</summary>
        public static void GenerateBlenderRoute()
        {
            try
            {
                var lay = JsonUtility.FromJson<Layout>(File.ReadAllText(LayoutPath));
                var house = BuildHouse(lay, "House_BlenderShell", ArchAssets, "A-0050");
                PrefabUtility.SaveAsPrefabAsset(house, HousePrefabB); UnityEngine.Object.DestroyImmediate(house);
                BuildScene(HousePrefabB, ScenePathB, "E1B_NavMesh", true);
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:house] " + e); EditorApplication.Exit(1); }
        }

        public static void GenerateCli() { try { Generate(); EditorApplication.Exit(0); } catch (Exception e) { Debug.LogError("[G15:house] " + e); EditorApplication.Exit(1); } }

        /// <summary>Build list = every existing generated scene (E1 modular, E1 Blender route, baseline), in that order.</summary>
        static void RegisterScenes()
        {
            var l = new List<EditorBuildSettingsScene>();
            foreach (var sp in new[] { ScenePath, ScenePathB, SceneGenerator.BaselinePath }) if (File.Exists(sp)) l.Add(new EditorBuildSettingsScene(sp, true));
            EditorBuildSettings.scenes = l.ToArray();
        }

        public static void BuildScene(string housePrefab, string scenePath, string navName, bool setBuildList)
        {
            var lay = JsonUtility.FromJson<Layout>(File.ReadAllText(LayoutPath));
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var cam = new GameObject("Preview Camera") { tag = "MainCamera" }; var c = cam.AddComponent<Camera>(); c.fieldOfView = 60; c.farClipPlane = 300;
            cam.AddComponent<AudioListener>(); cam.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = true;
            cam.transform.position = new Vector3(4, 6, -16);

            var sun = new GameObject("Sun"); var l = sun.AddComponent<Light>(); l.type = LightType.Directional; l.shadows = LightShadows.Soft; l.intensity = 2.0f; l.color = new Color(1f, 0.96f, 0.9f);
            sun.transform.rotation = Quaternion.Euler(48, -35, 0); RenderSettings.sun = l;

            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.name = "Ground"; ground.transform.position = new Vector3(4, -0.02f, 4); ground.transform.localScale = new Vector3(12, 1, 12);
            ground.GetComponent<MeshRenderer>().sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(G15Paths.Materials + "/g15_concrete.mat");
            ground.isStatic = true;

            var house = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(housePrefab));

            var player = new GameObject("Player"); player.transform.position = new Vector3(3, 0.1f, -4);
            var cc = player.AddComponent<CharacterController>(); cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0, 0.9f, 0); cc.stepOffset = 0.3f;
            var pivot = new GameObject("CameraPivot"); pivot.transform.SetParent(player.transform, false); pivot.transform.localPosition = new Vector3(0, 1.62f, 0);
            var w = player.AddComponent<DebugWalker>(); w.cameraPivot = pivot.transform;
            cam.transform.SetParent(pivot.transform, false); cam.transform.localPosition = Vector3.zero; cam.transform.localRotation = Quaternion.identity; cam.name = "Main Camera";

            var boot = new GameObject("Bootstrap"); var runner = boot.AddComponent<BenchmarkRunner>(); runner.cameraRig = null; boot.AddComponent<DebugPanel>().visible = false;
            runner.routeLookAt = new Vector3(4, 3, 5);
            // Interior route: in through the front door, living room, through the hall door, down the hall to the stair foot, then back (closed loop).
            float fx = 3f; foreach (var pl in lay.placements) if (pl.door && pl.yaw == 0 && Mathf.Abs(pl.pos[2]) < 0.01f && pl.pos[1] < 0.1f) fx = pl.pos[0] + 0.5f;
            var fwd = new[] { new Vector3(fx, 1.6f, -6f), new Vector3(fx, 1.6f, 1.2f), new Vector3(3f, 1.6f, 2.4f), new Vector3(3f, 1.6f, 5.5f), new Vector3(3f, 1.6f, 9f) };
            var loopPts = new List<Vector3>(fwd); for (int i = fwd.Length - 2; i >= 1; i--) loopPts.Add(fwd[i]);
            runner.routeInterior = loopPts.ToArray();

            var vol = new GameObject("PostFX"); var v = vol.AddComponent<Volume>(); v.isGlobal = true;
            var prof = ScriptableObject.CreateInstance<VolumeProfile>();
            var tm = prof.Add<Tonemapping>(); tm.mode.Override(TonemappingMode.ACES);
            var bl = prof.Add<Bloom>(); bl.intensity.Override(0.15f); bl.threshold.Override(1.1f);
            Directory.CreateDirectory(G15Paths.Generated + "/Settings");
            var existing = AssetDatabase.LoadAssetAtPath<VolumeProfile>(G15Paths.Generated + "/Settings/" + navName + "_Volume.asset");
            if (existing != null) AssetDatabase.DeleteAsset(G15Paths.Generated + "/Settings/" + navName + "_Volume.asset");
            AssetDatabase.CreateAsset(prof, G15Paths.Generated + "/Settings/" + navName + "_Volume.asset"); v.sharedProfile = prof;

            // Editor-baked navmesh for the character-sized default agent (radius 0.3 m, height 1.8 m, climb 0.4 m; see ProjectSettings/NavMeshAreas.asset).
            var nav = new GameObject("Navigation"); var surf = nav.AddComponent<NavMeshSurface>();
            surf.collectObjects = CollectObjects.All; surf.useGeometry = NavMeshCollectGeometry.PhysicsColliders; surf.agentTypeID = 0; surf.minRegionArea = 0f; surf.overrideVoxelSize = true; surf.voxelSize = 0.05f;   // 0.05 m voxels resolve the ~0.25 m walkable window beside an open door leaf
            ground.name = "Ground";
            // Navigation convention: bake with every door in its OPEN pose so paths route around the swung leaf; closed doors are the
            // agents' responsibility to open (Door.Interact). Doors are restored to closed before saving.
            var doorsInScene = UnityEngine.Object.FindObjectsByType<Door>(FindObjectsSortMode.None);
            foreach (var dr in doorsInScene) dr.SetOpen(true, true);
            Physics.SyncTransforms();
            surf.BuildNavMesh();
            foreach (var dr in doorsInScene) dr.SetOpen(false, true);
            if (surf.navMeshData != null)
            {
                string navPath = G15Paths.Generated + "/Settings/" + navName + ".asset";
                if (AssetDatabase.LoadAssetAtPath<NavMeshData>(navPath) != null) AssetDatabase.DeleteAsset(navPath);
                AssetDatabase.CreateAsset(surf.navMeshData, navPath);
            }
            else throw new Exception("navmesh bake produced no data");
            EditorSceneManager.SaveScene(scene, scenePath);
            if (setBuildList) RegisterScenes();
            Debug.Log("[G15:scene] generated " + scenePath);
        }
    }
}
