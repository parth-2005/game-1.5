using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Profiling;

namespace Game15.Editor
{
    /// <summary>Static metrics for the two assembly routes (R1/E1 comparison): geometry, draw-call proxies, memory, colliders, file size.</summary>
    public static class HouseMetrics
    {
        [Serializable] public class M
        {
            public string route, prefab; public int gameObjects, meshRenderers, uniqueMeshes, uniqueMaterials, meshColliders, boxColliders, doors;
            public long trianglesDrawn, uniqueMeshTriangles, uniqueMeshVertices, uniqueMeshBytes, prefabFileBytes, lodGroups;
        }
        [Serializable] public class Report { public M modular, blenderShell; }

        static M Measure(string route, string path)
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(path); var m = new M { route = route, prefab = path, prefabFileBytes = new FileInfo(path).Length };
            var meshes = new HashSet<Mesh>(); var mats = new HashSet<Material>();
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) m.gameObjects++;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                m.meshRenderers++; meshes.Add(mf.sharedMesh); foreach (var mt in r.sharedMaterials) mats.Add(mt);
                // LOD0 only counts as "drawn" at close range; skip LOD1+ renderers
                if (r.name.Contains("_LOD") && !r.name.EndsWith("_LOD0")) continue;
                for (int s = 0; s < mf.sharedMesh.subMeshCount; s++) m.trianglesDrawn += mf.sharedMesh.GetIndexCount(s) / 3;
            }
            foreach (var mesh in meshes) { m.uniqueMeshTriangles += mesh.triangles.Length / 3; m.uniqueMeshVertices += mesh.vertexCount; m.uniqueMeshBytes += Profiler.GetRuntimeMemorySizeLong(mesh); }
            m.uniqueMeshes = meshes.Count; m.uniqueMaterials = mats.Count;
            m.meshColliders = go.GetComponentsInChildren<MeshCollider>(true).Length; m.boxColliders = go.GetComponentsInChildren<BoxCollider>(true).Length;
            m.doors = go.GetComponentsInChildren<Game15.Interaction.Door>(true).Length; m.lodGroups = go.GetComponentsInChildren<LODGroup>(true).Length;
            return m;
        }

        public static void Cli()
        {
            try
            {
                var rep = new Report { modular = Measure("A: Unity modular assembly", HouseGenerator.HousePrefab), blenderShell = Measure("B: Blender merged shell", HouseGenerator.HousePrefabB) };
                Directory.CreateDirectory("benchmarks"); File.WriteAllText("benchmarks/E1_house_metrics.json", JsonUtility.ToJson(rep, true));
                Debug.Log("[G15:metrics] " + JsonUtility.ToJson(rep));
                EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:metrics] " + e); EditorApplication.Exit(1); }
        }
    }
}
