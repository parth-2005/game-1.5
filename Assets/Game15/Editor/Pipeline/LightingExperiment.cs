using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using Game15.Core;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Game15.Editor
{
    /// <summary>E1.2 WS5: 2x2 experiment. Asset quality {E1.1 Western house, kit-v2 building} x lighting {basic, improved}. "Improved" = URP SSAO feature + tri-light ambient + colour grading (white balance, contrast, saturation, vignette).
    /// Each element is independently toggleable so its cost can be measured. CLI: -executeMethod Game15.Editor.LightingExperiment.CaptureCli -g15-out Captures/ws5</summary>
    public static class LightingExperiment
    {
        const string RendererPath = "Assets/Settings/PC_Renderer.asset";

        /// <summary>Adds the SSAO renderer feature to the PC renderer if missing (inactive by default) and returns it.</summary>
        public static ScreenSpaceAmbientOcclusion EnsureSsao()
        {
            var data = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);
            foreach (var f in data.rendererFeatures) if (f is ScreenSpaceAmbientOcclusion s) return s;
            var feat = ScriptableObject.CreateInstance<ScreenSpaceAmbientOcclusion>(); feat.name = "G15 SSAO"; AssetDatabase.AddObjectToAsset(feat, data); data.rendererFeatures.Add(feat);
            var s2 = feat.GetType().GetField("m_Settings", BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(feat); // defaults are sensible; tune radius/intensity below via serialized object
            var so = new SerializedObject(feat); var st = so.FindProperty("m_Settings"); if (st != null) { var r = st.FindPropertyRelative("Radius"); if (r != null) r.floatValue = 0.35f; var i = st.FindPropertyRelative("Intensity"); if (i != null) i.floatValue = 0.9f; var ds = st.FindPropertyRelative("Downsample"); if (ds != null) ds.boolValue = true; so.ApplyModifiedPropertiesWithoutUndo(); }
            typeof(ScriptableRendererData).GetMethod("OnValidate", BindingFlags.Instance | BindingFlags.NonPublic)?.Invoke(data, null); feat.SetActive(false);
            EditorUtility.SetDirty(data); AssetDatabase.SaveAssets(); return feat;
        }

        public static void SetSsao(bool on) { var f = EnsureSsao(); f.SetActive(on); var d = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath); EditorUtility.SetDirty(d); }

        /// <summary>Apply a lighting preset to the open scene: improved = tri-light ambient + graded volume (+SSAO on); basic = skybox ambient + ACES/bloom only (E1.1 look).</summary>
        public static void Apply(bool improved, bool ssao = true, bool grade = true, bool ambient = true)
        {
            foreach (var v in UnityEngine.Object.FindObjectsByType<Volume>(FindObjectsSortMode.None)) UnityEngine.Object.DestroyImmediate(v.gameObject);
            var vol = new GameObject("PostFX"); var vv = vol.AddComponent<Volume>(); vv.isGlobal = true; var prof = ScriptableObject.CreateInstance<VolumeProfile>();
            prof.Add<Tonemapping>().mode.Override(TonemappingMode.ACES); var bl = prof.Add<Bloom>(); bl.intensity.Override(0.15f); bl.threshold.Override(1.1f);
            if (improved && grade)
            {
                var wb = prof.Add<WhiteBalance>(); wb.temperature.Override(12f); wb.tint.Override(-3f);
                var ca = prof.Add<ColorAdjustments>(); ca.contrast.Override(12f); ca.saturation.Override(8f); ca.postExposure.Override(0.1f);
                var vg = prof.Add<Vignette>(); vg.intensity.Override(0.22f); vg.smoothness.Override(0.5f);
            }
            vv.sharedProfile = prof;
            if (improved && ambient) { RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(0.52f, 0.62f, 0.78f); RenderSettings.ambientEquatorColor = new Color(0.50f, 0.47f, 0.42f); RenderSettings.ambientGroundColor = new Color(0.22f, 0.19f, 0.16f); }
            else { RenderSettings.ambientMode = AmbientMode.Skybox; }
            SetSsao(improved && ssao);
        }

        struct V { public string n; public Vector3 p, look; public float fov; public V(string n, Vector3 p, Vector3 l, float f) { this.n = n; this.p = p; look = l; fov = f; } }

        public static void CaptureCli()
        {
            try
            {
                string dir = new CommandLine(Environment.GetCommandLineArgs()).Get("out", "Captures/ws5"); EnsureSsao(); var cam = PreviewRenderer.MakeCam();
                var assets = new List<(string name, Func<GameObject> make, float w, float d, float fx)>
                {
                    ("e11", () => HouseGenerator.BuildHouse(JsonUtility.FromJson<HouseGenerator.Layout>(File.ReadAllText(HouseGenerator.LayoutPath)), "E11"), 8f, 10f, 3f),
                    ("v2", () => BuildingGenerator.Build(JsonUtility.FromJson<BuildingGenerator.BLayout>(File.ReadAllText(BuildingGenerator.LayoutPath(4))), "V2"), 10f, 12f, 0f),
                };
                foreach (var a in assets)
                    foreach (var (cond, improved, ssao, grade, amb) in new[] { ("basic", false, false, false, false), ("improved", true, true, true, true), ("ssao_only", true, true, false, false), ("grade_ambient_only", true, false, true, true) })
                    {
                        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); BuildingGenerator.SetupLighting(a.w, a.d); var house = a.make(); Physics.SyncTransforms(); Apply(improved, ssao, grade, amb);
                        var fd = house.transform.Find("FrontDoor"); float fx = fd != null ? fd.position.x : (a.fx > 0 ? a.fx : 3f); cam = PreviewRenderer.MakeCam();
                        var views = new[] { new V("ext_20m", new Vector3(a.w * 0.1f - 7, 3.2f, -17f), new Vector3(a.w / 2, 3.2f, a.d * 0.4f), 55), new V("close_4m", new Vector3(fx, 1.7f, -4.2f), new Vector3(fx, 1.6f, 0), 62) };
                        foreach (var v in views) { cam.transform.position = v.p; cam.transform.LookAt(v.look); cam.fieldOfView = v.fov; PreviewRenderer.Shot(cam, $"{dir}/{a.name}_{cond}_{v.n}.png", 1600, 900); }
                        var lay = a.name == "v2" ? null : (object)1; var rp = a.name == "v2" ? new Vector3(2.2f, 1.6f, 1.8f) : new Vector3(0.7f, 1.6f, 0.7f); var rl = a.name == "v2" ? new Vector3(3.5f, 1.0f, 3.0f) : new Vector3(3.2f, 1.0f, 3.0f);
                        if (Physics.CheckSphere(rp, 0.35f)) rp += new Vector3(0.4f, 0, 0.4f); cam.transform.position = rp; cam.transform.LookAt(rl); cam.fieldOfView = 80; PreviewRenderer.Shot(cam, $"{dir}/{a.name}_{cond}_interior.png", 1600, 900);
                        UnityEngine.Object.DestroyImmediate(cam.gameObject);
                    }
                SetSsao(false); EditorApplication.Exit(0);
            }
            catch (Exception e) { Debug.LogError("[G15:ws5] " + e); EditorApplication.Exit(1); }
        }
    }
}
