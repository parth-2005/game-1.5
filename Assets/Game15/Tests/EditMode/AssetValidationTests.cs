using System.Collections.Generic;
using System.IO;
using Game15.Core;
using Game15.Editor;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Game15.Tests
{
    /// <summary>Technical acceptance checks for generated assets (E1): IDs, materials, references, UVs, scale, colliders, texture import.</summary>
    public class AssetValidationTests
    {
        static IEnumerable<string> PrefabPaths() => Directory.GetFiles(G15Paths.Prefabs, "A-*.prefab");

        [Test] public void Prefabs_Exist_And_IdsMatchFileNames_AndAreUnique()
        {
            var seen = new HashSet<string>(); int n = 0;
            foreach (var p in PrefabPaths())
            {
                n++; var go = AssetDatabase.LoadAssetAtPath<GameObject>(p.Replace('\\', '/')); var id = go.GetComponent<AssetId>();
                Assert.IsNotNull(id, p + " has no AssetId");
                StringAssert.StartsWith(id.id + "_", Path.GetFileName(p));
                Assert.IsTrue(seen.Add(id.id), "duplicate id " + id.id);
            }
            Assert.GreaterOrEqual(n, 20);
        }

        [Test] public void Renderers_HaveNoMissingOrDefaultMaterials_AndUseUrpLit()
        {
            foreach (var p in PrefabPaths())
            {
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(p.Replace('\\', '/'));
                foreach (var r in go.GetComponentsInChildren<Renderer>(true))
                {
                    Assert.Greater(r.sharedMaterials.Length, 0, p);
                    foreach (var m in r.sharedMaterials)
                    {
                        Assert.IsNotNull(m, $"{p}: null material on {r.name}");
                        StringAssert.StartsWith("g15_", m.name, $"{p}: non-g15 material '{m.name}' (default/imported fallback?)");
                        Assert.AreEqual("Universal Render Pipeline/Lit", m.shader.name, m.name);
                    }
                }
            }
        }

        [Test] public void Prefabs_HaveNoMissingScriptsOrBrokenNestedPrefabs()
        {
            foreach (var p in PrefabPaths())
            {
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(p.Replace('\\', '/'));
                Assert.AreEqual(0, GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(go), p);
                foreach (var t in go.GetComponentsInChildren<Transform>(true)) Assert.IsFalse(PrefabUtility.IsPrefabAssetMissing(t.gameObject), p);
            }
        }

        [Test] public void Meshes_HaveUVs_Normals_AndSaneBounds()
        {
            foreach (var p in PrefabPaths())
            {
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(p.Replace('\\', '/'));
                if (go.GetComponent<AssetId>().id == "A-0900") continue; // probe
                foreach (var mf in go.GetComponentsInChildren<MeshFilter>(true))
                {
                    var mesh = mf.sharedMesh; Assert.IsNotNull(mesh, p);
                    Assert.Greater(mesh.uv.Length, 0, p + " missing UV0"); Assert.Greater(mesh.normals.Length, 0, p + " missing normals");
                    var s = mesh.bounds.size; Assert.Less(Mathf.Max(s.x, s.y, s.z), int.Parse(go.GetComponent<AssetId>().id.Substring(2)) is (>= 50 and < 70) or (>= 1000) ? 40f : 10f, p);   // modules < 10 m; merged building shells < 40 m Assert.Greater(Mathf.Max(s.x, s.y, s.z), 0.05f, p);
                }
            }
        }

        [Test] public void Scale_Architecture_MatchesRealWorldMetres()
        {
            Bounds B(string id) { var go = AssetDatabase.LoadAssetAtPath<GameObject>(Directory.GetFiles(G15Paths.Prefabs, id + "_*.prefab")[0].Replace('\\', '/'));
                Bounds b = default; bool f = true; foreach (var r in go.GetComponentsInChildren<MeshRenderer>()) { var rb = r.bounds; if (f) { b = rb; f = false; } else b.Encapsulate(rb); } return b; }
            var wall = B("A-0001"); Assert.AreEqual(2.8f, wall.size.y, 0.01f); Assert.AreEqual(2.0f, wall.size.x, 0.01f);
            Assert.That(wall.size.z, Is.InRange(0.19f, 0.25f), "wall thickness");
            Assert.That(B("A-0005").size.y, Is.InRange(0.19f, 0.21f), "slab thickness");
            var st = B("A-0007"); float riser = st.size.y / 15f; Assert.That(riser, Is.InRange(0.15f, 0.20f), "stair riser"); Assert.That(st.size.z / 15f, Is.InRange(0.22f, 0.32f), "stair tread");
            var leaf = B("A-0008"); Assert.That(leaf.size.y, Is.InRange(1.95f, 2.15f), "door height"); Assert.That(leaf.size.x, Is.InRange(0.8f, 1.01f), "door width");
            Assert.That(B("A-0103").size.y, Is.InRange(0.8f, 1.1f), "chair height"); Assert.That(B("A-0102").size.y, Is.InRange(0.7f, 0.8f), "table height");
            Assert.That(B("A-0101").size.x, Is.InRange(1.4f, 1.8f), "bed width");
            Assert.That(B("A-0003").size.y, Is.InRange(2.7f, 2.9f)); // window wall same height as solid wall
            // Axis mapping (ADR-003): Blender (x,y,z) -> Unity (x,z,y); probe is 1.5 x 3 x 2 (X,Y,Z) with origin at 0.
            var probe = B("A-0900"); Assert.AreEqual(1.5f, probe.size.x, 1e-3f); Assert.AreEqual(3f, probe.size.y, 1e-3f); Assert.AreEqual(2f, probe.size.z, 1e-3f);
            Assert.AreEqual(0f, probe.min.x, 1e-3f); Assert.AreEqual(0f, probe.min.y, 1e-3f); Assert.AreEqual(0f, probe.min.z, 1e-3f);
        }

        [Test] public void Colliders_ArePresent_OnArchitectureAndFurniture()
        {
            foreach (var p in PrefabPaths())
            {
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(p.Replace('\\', '/')); string id = go.GetComponent<AssetId>().id;
                if (id == "A-0900") continue;
                Assert.Greater(go.GetComponentsInChildren<Collider>(true).Length, 0, p + " has no collider");
            }
        }

        [Test] public void LodGroups_ExistForDeclaredLodAssets()
        {
            foreach (var id in new[] { "A-0103", "A-0108" })
            {
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(Directory.GetFiles(G15Paths.Prefabs, id + "_*.prefab")[0].Replace('\\', '/'));
                var lg = go.GetComponentInChildren<LODGroup>(true); Assert.IsNotNull(lg, id + " LODGroup");
                Assert.AreEqual(3, lg.lodCount, id);
                int t0 = 0, t2 = 0; foreach (var r in lg.GetLODs()[0].renderers) t0 += r.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3;
                foreach (var r in lg.GetLODs()[2].renderers) t2 += r.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3;
                Assert.Less(t2, t0 * 0.5f, id + " LOD2 should be <50% of LOD0");
            }
        }

        [Test] public void Textures_ImportedWithCorrectColorSpaceAndType()
        {
            foreach (var f in Directory.GetFiles(G15Paths.Textures, "g15_*"))
            {
                if (f.EndsWith(".meta") || f.EndsWith(".json")) continue;
                var ti = (TextureImporter)AssetImporter.GetAtPath(f.Replace('\\', '/')); string n = Path.GetFileNameWithoutExtension(f);
                if (n.EndsWith("_normal")) Assert.AreEqual(TextureImporterType.NormalMap, ti.textureType, f);
                else if (n.EndsWith("_albedo")) Assert.IsTrue(ti.sRGBTexture, f);
                else Assert.IsFalse(ti.sRGBTexture, f + " must be linear");
            }
        }

        [Test] public void Materials_AllDeclared_HaveTexturesAssigned()
        {
            foreach (var m in Directory.GetFiles(G15Paths.Materials, "g15_*.mat"))
            {
                var mat = AssetDatabase.LoadAssetAtPath<Material>(m.Replace('\\', '/'));
                if (mat.name == "g15_glass" || mat.name == "g15_in_grime") continue;   // special (transparent) materials have no PBR set
                if (mat.name.StartsWith("g15_ai_")) { Assert.IsNotNull(mat.GetTexture("_BaseMap"), mat.name + " albedo"); continue; }   // AI assets: baked albedo only (documented limitation)
                Assert.IsNotNull(mat.GetTexture("_BaseMap"), mat.name + " albedo"); Assert.IsNotNull(mat.GetTexture("_BumpMap"), mat.name + " normal");
                Assert.IsNotNull(mat.GetTexture("_MetallicGlossMap"), mat.name + " ms");
            }
        }

        [Test] public void HouseLayout_ReferencesOnlyExistingPrefabs_AndHouseHasExpectedDoors()
        {
            var lay = JsonUtility.FromJson<HouseGenerator.Layout>(File.ReadAllText(HouseGenerator.LayoutPath));
            foreach (var pl in lay.placements) Assert.AreEqual(1, Directory.GetFiles(G15Paths.Prefabs, pl.asset + "_*.prefab").Length, pl.asset);
            int doors = 0; foreach (var pl in lay.placements) if (pl.door) doors++;
            Assert.GreaterOrEqual(doors, 8);
        }
    }
}
