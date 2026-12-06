using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Game15.Editor
{
    /// <summary>Creates/updates URP Lit materials from Textures/materials.json in place (GUIDs preserved).</summary>
    public static class MaterialBuilder
    {
        [Serializable] class Entry { public string name; public float tile_m = 1; public float[] tint = { 1, 1, 1 }; public string special, textureOf; public bool hasAo; }
        [Serializable] class Root { public Entry[] materials; }

        public static int Build()
        {
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(G15Paths.Textures + "/materials.json");
            if (json == null) throw new FileNotFoundException("materials.json missing; run Tools/assets/pack_textures.py");
            var root = JsonUtility.FromJson<Root>(json.text);
            Directory.CreateDirectory(G15Paths.Materials);
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            foreach (var e in root.materials)
            {
                string path = $"{G15Paths.Materials}/{e.name}.mat";
                var m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (m == null) { m = new Material(shader); AssetDatabase.CreateAsset(m, path); }
                m.shader = shader;
                if (e.special == "glass") { Glass(m); EditorUtility.SetDirty(m); continue; }
                if (e.special == "grime") { Grime(m); EditorUtility.SetDirty(m); continue; }
                string tn = string.IsNullOrEmpty(e.textureOf) ? e.name : e.textureOf;   // colour variants share one texture set
                Tex(m, "_BaseMap", tn + "_albedo.jpg"); Tex(m, "_BumpMap", tn + "_normal.jpg"); Tex(m, "_MetallicGlossMap", tn + "_ms.png");
                m.EnableKeyword("_NORMALMAP"); m.EnableKeyword("_METALLICSPECGLOSSMAP");
                if (e.hasAo) { Tex(m, "_OcclusionMap", tn + "_ao.jpg"); m.EnableKeyword("_OCCLUSIONMAP"); }
                var s = new Vector2(1f / e.tile_m, 1f / e.tile_m);
                m.SetTextureScale("_BaseMap", s); m.SetTextureScale("_BumpMap", s); m.SetTextureScale("_MetallicGlossMap", s); m.SetTextureScale("_OcclusionMap", s);
                m.SetColor("_BaseColor", new Color(e.tint[0], e.tint[1], e.tint[2], 1)); m.SetFloat("_Smoothness", 1f); m.SetFloat("_Metallic", 1f);
                EditorUtility.SetDirty(m);
            }
            AssetDatabase.SaveAssets();
            return root.materials.Length;
        }

        [Serializable] class Extra { public string name, albedo, normal, ms, ao; public float smooth, metal; }
        [Serializable] class ExtraRoot { public Extra[] materials; }
        /// <summary>AI-generated and licensed assets: materials from materials_extra.json (written by Tools/assets/prep_extra_materials.py).</summary>
        public static int BuildExtra()
        {
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(G15Paths.Textures + "/materials_extra.json"); if (json == null) return 0; var root = JsonUtility.FromJson<ExtraRoot>(json.text); var shader = Shader.Find("Universal Render Pipeline/Lit");
            foreach (var e in root.materials)
            {
                string path = $"{G15Paths.Materials}/{e.name}.mat"; var m = AssetDatabase.LoadAssetAtPath<Material>(path); if (m == null) { m = new Material(shader); AssetDatabase.CreateAsset(m, path); } m.shader = shader;
                Tex(m, "_BaseMap", e.albedo); m.SetColor("_BaseColor", Color.white);
                if (!string.IsNullOrEmpty(e.normal)) { Tex(m, "_BumpMap", e.normal); m.EnableKeyword("_NORMALMAP"); }
                if (!string.IsNullOrEmpty(e.ms)) { Tex(m, "_MetallicGlossMap", e.ms); m.EnableKeyword("_METALLICSPECGLOSSMAP"); m.SetFloat("_Metallic", 1f); m.SetFloat("_Smoothness", 1f); } else { m.SetFloat("_Metallic", e.metal); m.SetFloat("_Smoothness", e.smooth); }
                if (!string.IsNullOrEmpty(e.ao)) { Tex(m, "_OcclusionMap", e.ao); m.EnableKeyword("_OCCLUSIONMAP"); }
                EditorUtility.SetDirty(m);
            }
            AssetDatabase.SaveAssets(); return root.materials.Length;
        }

        static void Tex(Material m, string prop, string file) => m.SetTexture(prop, AssetDatabase.LoadAssetAtPath<Texture2D>($"{G15Paths.Textures}/{file}"));

        static void Grime(Material m)   // alpha-blended weathering streaks: unlit-ish, no shadows, drawn after opaque
        {
            m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(G15Paths.Textures + "/g15_in_grime_albedo.png")); m.SetColor("_BaseColor", Color.white);
            m.SetFloat("_Surface", 1); m.SetFloat("_Blend", 0); m.SetFloat("_SrcBlend", 5); m.SetFloat("_DstBlend", 10); m.SetFloat("_ZWrite", 0); m.SetFloat("_Smoothness", 0.05f); m.SetFloat("_Metallic", 0f);
            m.SetOverrideTag("RenderType", "Transparent"); m.renderQueue = 3000; m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); m.SetShaderPassEnabled("ShadowCaster", false);
            m.SetFloat("_ZTest", 4); m.SetFloat("_Cull", 2);
        }

        static void Glass(Material m)
        {
            m.SetFloat("_Surface", 1); m.SetFloat("_Blend", 0); m.SetFloat("_SrcBlend", 5); m.SetFloat("_DstBlend", 10); m.SetFloat("_ZWrite", 0);
            m.SetOverrideTag("RenderType", "Transparent"); m.renderQueue = 3000; m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.SetColor("_BaseColor", new Color(0.75f, 0.88f, 0.95f, 0.14f)); m.SetFloat("_Smoothness", 0.97f); m.SetFloat("_Metallic", 0f);
            m.SetShaderPassEnabled("ShadowCaster", false);
        }
    }
}
