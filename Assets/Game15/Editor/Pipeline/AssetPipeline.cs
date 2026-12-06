using System.IO;
using UnityEditor;
using UnityEngine;

namespace Game15.Editor
{
    /// <summary>Source-to-prefab pipeline entry. CLI: -executeMethod Game15.Editor.AssetPipeline.RunCli</summary>
    public static class AssetPipeline
    {
        [MenuItem("Game15/Run Asset Pipeline")]
        public static void Run()
        {
            AssetDatabase.Refresh();
            int mats = MaterialBuilder.Build(); AssetDatabase.Refresh(); mats += MaterialBuilder.BuildExtra();
            var tsv = new System.Text.StringBuilder("file\timport_seconds\n");
            foreach (var f in Directory.GetFiles(G15Paths.Models, "*.fbx")) { var sw = System.Diagnostics.Stopwatch.StartNew(); AssetDatabase.ImportAsset(f.Replace('\\', '/'), ImportAssetOptions.ForceUpdate); tsv.Append(Path.GetFileName(f)).Append('\t').Append(sw.Elapsed.TotalSeconds.ToString("F3")).Append('\n'); }
            Directory.CreateDirectory("Logs"); File.WriteAllText("Logs/unity_import_times.tsv", tsv.ToString());
            int prefabs = PrefabBuilder.Build();
            AssetDatabase.SaveAssets(); AssetDatabase.Refresh();
            Debug.Log($"[G15:pipeline] materials={mats} prefabs={prefabs}");
        }

        public static void RunCli()
        {
            try { Run(); EditorApplication.Exit(0); }
            catch (System.Exception e) { Debug.LogError("[G15:pipeline] " + e); EditorApplication.Exit(1); }
        }

        /// <summary>Logs imported bounds of the orientation probe (Blender: X=1(+0.5 marker), Y=2, Z=3 m).</summary>
        public static void ProbeCli()
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>($"{G15Paths.Models}/A-0900_orientation_probe.fbx");
            var inst = Object.Instantiate(go); Bounds b = default; bool f = true;
            foreach (var r in inst.GetComponentsInChildren<MeshRenderer>()) { if (f) { b = r.bounds; f = false; } else b.Encapsulate(r.bounds); }
            Debug.Log($"[G15:probe] bounds center={b.center:F3} size={b.size:F3} min={b.min:F3} max={b.max:F3} rootRot={inst.transform.rotation.eulerAngles} rootScale={inst.transform.localScale}");
            foreach (var mf in inst.GetComponentsInChildren<MeshFilter>()) Debug.Log($"[G15:probe] mesh {mf.name} local bounds {mf.sharedMesh.bounds.center:F3} {mf.sharedMesh.bounds.size:F3} childRot={mf.transform.localRotation.eulerAngles} childScale={mf.transform.localScale}");
            EditorApplication.Exit(0);
        }
    }
}
