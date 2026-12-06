using System;
using System.IO;
using Game15.Core;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEngine;

namespace Game15.Editor
{
    /// <summary>Builds one prefab per Blender sidecar JSON, in place (GUIDs preserved). Prefab = root(AssetId) + Model child + colliders.</summary>
    public static class PrefabBuilder
    {
        [Serializable] public class Stats { public int tris; public float[] size; }
        [Serializable] public class Meta { public int steps; public float riser, tread, run; public float[] collider_boxes; }
        [Serializable] public class Sidecar { public string id, name, fbx, origin; public Stats stats; public int[] lod_tris; public Meta meta; }

        public static string PrefabPath(Sidecar s) => $"{G15Paths.Prefabs}/{s.id}_{s.name}.prefab";

        public static int Build()
        {
            Directory.CreateDirectory(G15Paths.Prefabs); int n = 0;
            foreach (var jp in Directory.GetFiles(G15Paths.Models, "A-*.json"))
            {
                var swp = System.Diagnostics.Stopwatch.StartNew(); var s = JsonUtility.FromJson<Sidecar>(File.ReadAllText(jp));
                var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{G15Paths.Models}/{s.fbx}");
                if (model == null) throw new FileNotFoundException("FBX not imported: " + s.fbx);
                var root = new GameObject($"{s.id}_{s.name}");
                var tag = root.AddComponent<AssetId>(); tag.id = s.id; tag.origin = s.origin ?? "procedural";
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(model, root.transform); inst.name = "Model";
                AddColliders(root, inst, s);
                if (s.id != "A-0008" && s.id != "A-0218" && s.id != "A-0900") GameObjectUtility.SetStaticEditorFlags(root, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic | StaticEditorFlags.ContributeGI | StaticEditorFlags.ReflectionProbeStatic);
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath(s)); UnityEngine.Object.DestroyImmediate(root); n++; File.AppendAllText("Logs/unity_prefab_times.tsv", s.id + "\t" + swp.Elapsed.TotalSeconds.ToString("F3") + "\n");
            }
            AssetDatabase.SaveAssets();
            return n;
        }

        static void AddColliders(GameObject root, GameObject inst, Sidecar s)
        {
            int num = int.Parse(s.id.Substring(2));
            var rends = inst.GetComponentsInChildren<MeshRenderer>();
            if (s.id == "A-0900") return;
            if ((num < 100 || num >= 1000) && s.id != "A-0008" && s.id != "A-0011")   // static architecture: exact mesh colliders (LOD0 only)
            {
                foreach (var r in rends) { if (r.name.Contains("_LOD") && !r.name.EndsWith("_LOD0")) continue; if (r.name.EndsWith("_decals")) continue; var mc = r.gameObject.AddComponent<MeshCollider>(); mc.sharedMesh = r.GetComponent<MeshFilter>().sharedMesh; }
            }
            else
            {
                Bounds b = default; bool first = true;
                foreach (var r in rends) { if (r.name.Contains("_LOD") && !r.name.EndsWith("_LOD0")) continue; if (first) { b = r.bounds; first = false; } else b.Encapsulate(r.bounds); }
                if (s.meta != null && s.meta.collider_boxes != null && s.meta.collider_boxes.Length >= 6)   // CoACD compound collider (one BoxCollider per convex hull AABB)
                    for (int i = 0; i + 5 < s.meta.collider_boxes.Length; i += 6) { var cb = root.AddComponent<BoxCollider>(); var q = s.meta.collider_boxes; cb.center = new Vector3(q[i], q[i + 1], q[i + 2]); cb.size = new Vector3(q[i + 3], q[i + 4], q[i + 5]); }
                else { var bc = root.AddComponent<BoxCollider>(); bc.center = root.transform.InverseTransformPoint(b.center); bc.size = b.size; }
            }
        }
    }
}
