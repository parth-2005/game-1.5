using System.Collections;
using System.Collections.Generic;
using Game15.Interaction;
using NUnit.Framework;
using Unity.AI.Navigation;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Game15.Tests
{
    /// <summary>Physical traversal: bake a navmesh over the house colliders, then walk a real CharacterController along the paths.</summary>
    public class HouseTraversalTests
    {
        static readonly (string name, Vector3 pos)[] Destinations =
        {
            ("living", new Vector3(2.0f, 0.1f, 1.8f)), ("kitchen", new Vector3(6.2f, 0.1f, 3.2f)), ("hall", new Vector3(3.2f, 0.1f, 5.5f)), ("study", new Vector3(7.0f, 0.1f, 5.0f)),
            ("bed_a", new Vector3(2.8f, 3.1f, 2.7f)), ("bed_b", new Vector3(5.0f, 3.1f, 2.2f)), ("bed_c", new Vector3(6.0f, 3.1f, 6.0f)), ("landing", new Vector3(3.0f, 3.1f, 6.0f)),
        };

        IEnumerator Load()
        {
            yield return SceneManager.LoadSceneAsync("Assets/Game15/Scenes/E1_House.unity", LoadSceneMode.Single);
            yield return null;
            var player = GameObject.Find("Player"); if (player != null) Object.Destroy(player);   // we drive our own walker
            yield return null;
        }

        static readonly NavMeshQueryFilter _filter = new NavMeshQueryFilter { agentTypeID = 0, areaMask = NavMesh.AllAreas };

        static CharacterController MakeWalker(Vector3 p)
        {
            var g = new GameObject("TestWalker"); g.layer = 0; var cc = g.AddComponent<CharacterController>();
            cc.height = 1.8f; cc.radius = 0.27f; cc.center = new Vector3(0, 0.9f, 0); cc.stepOffset = 0.3f; cc.skinWidth = 0.02f;   // capsule radius + skin < navmesh agent radius (0.3), the usual convention
            cc.minMoveDistance = 0f;   // batch-mode frames are ~1 ms; default 0.001 m would discard the tiny per-frame moves
            g.transform.position = p; Physics.SyncTransforms(); return cc;
        }

        static IEnumerator Follow(CharacterController cc, Vector3[] corners, float timeout, System.Action<bool> done)
        {
            float t = 0; int i = 1; var last = cc.transform.position;
            while (i < corners.Length && t < timeout)
            {
                var target = corners[i]; var d = target - cc.transform.position; d.y = 0;
                if (d.magnitude < 0.25f) { i++; continue; }
                cc.Move((d.normalized * 2.5f + Vector3.down * 2f) * Time.deltaTime); t += Time.deltaTime; yield return null;
            }
            done(i >= corners.Length);
        }

        /// <summary>Top-down raster of navmesh triangles in a height band (white = walkable), door hinges in red. Visual self-inspection aid.</summary>
        static void DumpNavMesh(string path, float yMin, float yMax)
        {
            const float ppm = 80f; const float x0 = -2f, z0 = -2f; int w = (int)(12 * ppm), h = (int)(12 * ppm);
            var tex = new Texture2D(w, h, TextureFormat.RGB24, false); var px = new Color32[w * h]; for (int i = 0; i < px.Length; i++) px[i] = new Color32(30, 30, 30, 255);
            var tri = NavMesh.CalculateTriangulation();
            for (int i = 0; i + 2 < tri.indices.Length; i += 3)
            {
                Vector3 a = tri.vertices[tri.indices[i]], b = tri.vertices[tri.indices[i + 1]], c = tri.vertices[tri.indices[i + 2]];
                float y = (a.y + b.y + c.y) / 3f; if (y < yMin || y > yMax) continue;
                int minx = Mathf.Max(0, (int)((Mathf.Min(a.x, b.x, c.x) - x0) * ppm)), maxx = Mathf.Min(w - 1, (int)((Mathf.Max(a.x, b.x, c.x) - x0) * ppm));
                int miny = Mathf.Max(0, (int)((Mathf.Min(a.z, b.z, c.z) - z0) * ppm)), maxy = Mathf.Min(h - 1, (int)((Mathf.Max(a.z, b.z, c.z) - z0) * ppm));
                for (int yy = miny; yy <= maxy; yy++) for (int xx = minx; xx <= maxx; xx++)
                {
                    float X = x0 + (xx + 0.5f) / ppm, Z = z0 + (yy + 0.5f) / ppm;
                    float d = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z); if (Mathf.Abs(d) < 1e-9f) continue;
                    float l1 = ((b.z - c.z) * (X - c.x) + (c.x - b.x) * (Z - c.z)) / d, l2 = ((c.z - a.z) * (X - c.x) + (a.x - c.x) * (Z - c.z)) / d, l3 = 1 - l1 - l2;
                    if (l1 >= 0 && l2 >= 0 && l3 >= 0) px[yy * w + xx] = new Color32(235, 235, 235, 255);
                }
            }
            foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None))
            {
                float dy = d.transform.position.y; if (dy < yMin - 0.5f || dy > yMax + 0.5f) continue;
                for (float t = 0; t <= 1.0f; t += 0.01f) { var pt = d.transform.position + d.transform.right * t; int xx = (int)((pt.x - x0) * ppm), yy = (int)((pt.z - z0) * ppm);
                    for (int k = -1; k <= 1; k++) for (int m = -1; m <= 1; m++) if (xx + k >= 0 && xx + k < w && yy + m >= 0 && yy + m < h) px[(yy + m) * w + xx + k] = new Color32(230, 30, 30, 255); }
            }
            tex.SetPixels32(px); tex.Apply(); System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path)); System.IO.File.WriteAllBytes(path, tex.EncodeToPNG());
        }

        static IEnumerator Push(CharacterController cc, float seconds)
        {
            float t = 0; while (t < seconds) { cc.Move(new Vector3(0, -1f, 2.5f) * Time.deltaTime); t += Time.deltaTime; yield return null; }
        }

        [UnityTest] public IEnumerator EveryDoorway_IsPassable_ByNavMesh_BothDirections()
        {
            yield return Load();
            foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) d.SetOpen(true, true);
            Physics.SyncTransforms(); for (int i = 0; i < 10; i++) yield return null;
            {   // fine ASCII zoom of the (2.5,0,4.0) partition doorway: '#' navmesh, 'C' collider (non-ground) present, '.' neither
                var sb = new System.Text.StringBuilder("\nZOOM x 1.6..3.6 (cols, 0.05) / z 5.0..3.0 (rows)\n");
                for (float z = 5.0f; z >= 3.0f; z -= 0.05f) { for (float x = 1.6f; x <= 3.6f; x += 0.05f)
                    { bool nm = NavMesh.SamplePosition(new Vector3(x, 0.02f, z), out _, 0.03f, _filter); bool col = Physics.CheckBox(new Vector3(x, 1.0f, z), new Vector3(0.02f, 0.5f, 0.02f)); sb.Append(nm ? '#' : (col ? 'C' : '.')); } sb.Append('\n'); }
                Debug.Log(sb.ToString());
                foreach (var cx in Physics.OverlapBox(new Vector3(3.3f, 1.0f, 4.35f), new Vector3(0.2f, 0.5f, 0.1f)))
                    Debug.Log($"[BLOCKER] {cx.name} parent={cx.transform.parent?.name} root={cx.transform.root.name} id={cx.GetComponentInParent<Game15.Core.AssetId>()?.id} bounds={cx.bounds}");
            }
            DumpNavMesh("Captures/navmesh_ground.png", 0f, 1.5f); DumpNavMesh("Captures/navmesh_upper.png", 2.5f, 3.5f);
            var bad = new List<string>(); int n = 0;
            foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None))
            {
                n++; var t = d.transform; var c = t.TransformPoint(new Vector3(0.5f, 0.05f, 0));          // centre of the opening
                var a = t.TransformPoint(new Vector3(0.5f, 0.05f, -0.5f)); var b = t.TransformPoint(new Vector3(0.5f, 0.05f, 0.5f));   // 0.5 m either side (stairs descend away from the stair-top door)
                bool oa = NavMesh.SamplePosition(a, out var ha, 0.4f, _filter), ob = NavMesh.SamplePosition(b, out var hb, 0.4f, _filter);
                if (!oa || !ob) { bad.Add($"{t.position:F2} yaw{t.eulerAngles.y:F0} ang{d.openAngle}: side points off navmesh a={oa} b={ob}"); continue; }
                var path = new NavMeshPath();
                if (!NavMesh.CalculatePath(ha.position, hb.position, _filter, path) || path.status != NavMeshPathStatus.PathComplete) {
                    var probe = new System.Text.StringBuilder();
                    for (float lz = -1.2f; lz <= 1.21f; lz += 0.3f) for (float lx = 0.3f; lx <= 0.91f; lx += 0.3f)
                    { bool on = NavMesh.SamplePosition(t.TransformPoint(new Vector3(lx, 0.05f, lz)), out var hh, 0.08f, _filter); probe.Append(on ? '#' : '.'); }
                    probe.Append("  (rows lz -1.2..+1.2, cols lx .3 .6 .9)");
                    bad.Add($"{t.position:F2} yaw{t.eulerAngles.y:F0} ang{d.openAngle}: no path through doorway; navmesh probe {probe}");
                }
            }
            Assert.Greater(n, 8); Assert.IsEmpty(bad, string.Join("\n", bad));
        }

        [UnityTest] public IEnumerator EveryRoom_Reachable_ByNavMeshPath_AndByWalking()
        {
            yield return Load();
            foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) d.SetOpen(true, true);
            Physics.SyncTransforms();   // navmesh is baked in the Editor and saved with the scene
            for (int i = 0; i < 10; i++) yield return null;   // let open-door carving apply
            Assert.Greater(NavMesh.CalculateTriangulation().indices.Length, 100, "navmesh baked");
            Assert.IsTrue(NavMesh.SamplePosition(new Vector3(3, 0, -3), out var start, 3f, _filter), "outdoor start on navmesh");
            var failures = new List<string>();
            foreach (var (name, pos) in Destinations)
            {
                if (!NavMesh.SamplePosition(pos, out var dest, 1.5f, _filter)) { failures.Add(name + ": destination off navmesh"); continue; }
                var path = new NavMeshPath();
                if (!NavMesh.CalculatePath(start.position, dest.position, _filter, path) || path.status != NavMeshPathStatus.PathComplete) { failures.Add(name + ": no complete path"); continue; }
                var cc = MakeWalker(start.position + Vector3.up * 0.05f); bool ok = false;
                yield return Follow(cc, path.corners, 30f, r => ok = r);   // longest route (outside -> bed B) is ~35 m at 2.5 m/s
                float dist = Vector3.Distance(cc.transform.position, dest.position);
                if (!ok || dist > 0.6f) {
                    var near = new List<string>(); foreach (var h in Physics.OverlapCapsule(cc.transform.position + Vector3.up * 0.3f, cc.transform.position + Vector3.up * 1.5f, 0.45f))
                        if (h.gameObject != cc.gameObject) near.Add($"{h.name}[{h.GetComponentInParent<Game15.Core.AssetId>()?.id}]@{h.bounds.center:F2}/{h.bounds.size:F2}");
                    failures.Add($"{name}: walker stopped {dist:F2} m short at {cc.transform.position:F2}; touching: {string.Join("; ", near)}; corners=" + string.Join(" ", System.Array.ConvertAll(path.corners, c => c.ToString("F2"))));
                }
                Object.Destroy(cc.gameObject); yield return null;
            }
            Assert.IsEmpty(failures, string.Join("\n", failures));
        }

        [UnityTest] public IEnumerator ClosedDoor_Blocks_OpenDoor_Passes()
        {
            yield return Load();
            Door front = null; foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) if (d.transform.position.y < 0.1f && Mathf.Abs(d.transform.position.z) < 0.01f) front = d;
            Assert.IsNotNull(front, "front door");
            front.SetOpen(false, true); Physics.SyncTransforms();
            Vector3 hinge = front.transform.position; var doorX = hinge.x + 0.5f;           // centre of the opening
            var cc = MakeWalker(new Vector3(doorX, 0.05f, -1.5f));
            yield return Push(cc, 2.0f);   // 2 s of game time at 2.5 m/s: would cover 5 m if unobstructed
            Assert.Greater(cc.transform.position.z, -1.0f, "walker should have reached the door");
            Assert.Less(cc.transform.position.z, 0.0f, "closed door must block the doorway");
            front.Interact(cc.transform); yield return new WaitForSeconds(1.0f);   // WaitForSeconds uses game time
            Assert.IsTrue(front.IsOpen); Assert.AreEqual(front.openAngle, front.CurrentAngle, 0.5f);
            yield return Push(cc, 1.0f);
            Assert.Greater(cc.transform.position.z, 0.6f, "open door must allow passage");
        }
    }
}
