using System.IO;
using UnityEditor;
using UnityEngine;

namespace Game15.Editor
{
    /// <summary>Import rules for generated textures/models. Settings are derived from naming conventions so re-imports are deterministic.</summary>
    public sealed class G15AssetPostprocessor : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(G15Paths.Textures)) return;
            var ti = (TextureImporter)assetImporter; string n = Path.GetFileNameWithoutExtension(assetPath);
            if (n.EndsWith("_normal")) ti.textureType = TextureImporterType.NormalMap;
            else { ti.textureType = TextureImporterType.Default; ti.sRGBTexture = n.EndsWith("_albedo"); }
            ti.maxTextureSize = 2048; ti.mipmapEnabled = true; ti.anisoLevel = 8; ti.streamingMipmaps = true;
            ti.textureCompression = TextureImporterCompression.CompressedHQ; ti.alphaIsTransparency = false;
            ti.alphaSource = (n.EndsWith("_ms") || n.Contains("_grime")) ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None; if (n.Contains("_grime")) { ti.alphaIsTransparency = true; ti.mipmapEnabled = true; ti.wrapMode = TextureWrapMode.Clamp; }
        }

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(G15Paths.Models)) return;
            var mi = (ModelImporter)assetImporter;
            mi.globalScale = 1f; mi.useFileScale = true; mi.importCameras = false; mi.importLights = false; mi.importVisibility = false;
            mi.importBlendShapes = false; mi.isReadable = false; mi.addCollider = false; mi.meshCompression = ModelImporterMeshCompression.Off;
            mi.generateSecondaryUV = true; mi.importNormals = ModelImporterNormals.Import; mi.importTangents = ModelImporterTangents.CalculateMikk;
            mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard; mi.materialLocation = ModelImporterMaterialLocation.InPrefab;
        }

        /// <summary>Assign project materials by FBX material name (g15_*). Missing materials are caught by validators, not hidden.</summary>
        Material OnAssignMaterialModel(Material material, Renderer renderer)
        {
            if (!assetPath.StartsWith(G15Paths.Models)) return null;
            return AssetDatabase.LoadAssetAtPath<Material>($"{G15Paths.Materials}/{material.name}.mat");
        }
    }
}
