using System.Collections;
using System.Collections.Generic;
using Game15.Interaction;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Game15.Tests
{
    /// <summary>E1.2 kit v2 regression: same bar as E1.1 (doorways passable, every room reachable by navmesh AND physical walk, closed door blocks / open passes) on representative generated buildings.</summary>
    public abstract class BuildingTraversalBase
    {
        protected abstract int Seed { get; }
        static readonly NavMeshQueryFilter F = new NavMeshQueryFilter { agentTypeID = 0, areaMask = NavMesh.AllAreas };
        [System.Serializable] class Rm { public string name; public float x0, z0, x1, z1; public int st; }
        [System.Serializable] class Lay { public Rm[] rooms; }

        IEnumerator Load()
        {
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode($"Assets/Game15/Scenes/V2/Bld_s{Seed}.unity", new LoadSceneParameters(LoadSceneMode.Single));
#else
            yield return null;
#endif
            yield return null;
        }
        static CharacterController Walker(Vector3 p)
        {
            var g = new GameObject("W"); var cc = g.AddComponent<CharacterController>(); cc.height = 1.8f; cc.radius = 0.27f; cc.center = new Vector3(0, 0.9f, 0); cc.stepOffset = 0.3f; cc.skinWidth = 0.02f; cc.minMoveDistance = 0f;
            g.transform.position = p; Physics.SyncTransforms(); return cc;
        }
        static IEnumerator Follow(CharacterController cc, Vector3[] c, float timeout, System.Action<bool> done)
        {
            float t = 0; int i = 1; while (i < c.Length && t < timeout) { var d = c[i] - cc.transform.position; d.y = 0; if (d.magnitude < 0.25f) { i++; continue; } cc.Move((d.normalized * 2.5f + Vector3.down * 2f) * Time.deltaTime); t += Time.deltaTime; yield return null; }
            done(i >= c.Length);
        }

        [UnityTest] public IEnumerator EveryDoorway_Passable()
        {
            yield return Load(); foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) d.SetOpen(true, true); Physics.SyncTransforms(); for (int i = 0; i < 10; i++) yield return null;
            var bad = new List<string>(); int n = 0;
            foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None))
            {
                n++; var t = d.transform; var a = t.TransformPoint(new Vector3(0.5f, 0.05f, -0.5f)); var b = t.TransformPoint(new Vector3(0.5f, 0.05f, 0.5f)); var p = new NavMeshPath();
                if (!NavMesh.SamplePosition(a, out var ha, 0.4f, F) || !NavMesh.SamplePosition(b, out var hb, 0.4f, F) || !NavMesh.CalculatePath(ha.position, hb.position, F, p) || p.status != NavMeshPathStatus.PathComplete) bad.Add($"{t.position:F1}");
            }
            Assert.Greater(n, 5); Assert.IsEmpty(bad, string.Join(" ", bad));
        }

        [UnityTest] public IEnumerator EveryRoom_WalkedFromOutside()
        {
            yield return Load(); foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) d.SetOpen(true, true); Physics.SyncTransforms(); for (int i = 0; i < 10; i++) yield return null;
            var lay = JsonUtility.FromJson<Lay>(System.IO.File.ReadAllText($"ArtSource/layouts/v2/building_s{Seed}.json")); var fd = GameObject.Find("FrontDoor"); Assert.IsNotNull(fd);
            Assert.IsTrue(NavMesh.SamplePosition(new Vector3(fd.transform.position.x, 0, -3), out var start, 3f, F)); var fails = new List<string>();
            foreach (var rm in lay.rooms)
            {
                // pick the navmesh point nearest the room centre
                var c = new Vector3((rm.x0 + rm.x1) / 2, rm.st * 3f + 0.05f, (rm.z0 + rm.z1) / 2); if (!NavMesh.SamplePosition(c, out var dest, 1.8f, F)) { fails.Add(rm.name + ": off navmesh"); continue; }
                var path = new NavMeshPath(); if (!NavMesh.CalculatePath(start.position, dest.position, F, path) || path.status != NavMeshPathStatus.PathComplete) { fails.Add(rm.name + ": no path"); continue; }
                var cc = Walker(start.position + Vector3.up * 0.05f); bool ok = false; yield return Follow(cc, path.corners, 45f, r => ok = r);
                if (!ok || Vector3.Distance(cc.transform.position, dest.position) > 0.6f) fails.Add($"{rm.name}: stopped {Vector3.Distance(cc.transform.position, dest.position):F2} m short at {cc.transform.position:F2}");
                Object.Destroy(cc.gameObject); yield return null;
            }
            Assert.IsEmpty(fails, string.Join("\n", fails));
        }

        [UnityTest] public IEnumerator FrontDoor_ClosedBlocks_OpenPasses()
        {
            yield return Load(); Door front = null; foreach (var d in Object.FindObjectsByType<Door>(FindObjectsSortMode.None)) if (d.transform.position.y < 0.1f && Mathf.Abs(d.transform.position.z) < 0.01f) front = d; Assert.IsNotNull(front);
            front.SetOpen(false, true); Physics.SyncTransforms(); var cc = Walker(new Vector3(front.transform.position.x + 0.5f, 0.05f, -1.5f));
            float t = 0; while (t < 2f) { cc.Move(new Vector3(0, -1f, 2.5f) * Time.deltaTime); t += Time.deltaTime; yield return null; }
            Assert.Less(cc.transform.position.z, 0f, "closed door must block"); front.Interact(cc.transform); yield return new WaitForSeconds(1.0f);
            t = 0; while (t < 1f) { cc.Move(new Vector3(0, -1f, 2.5f) * Time.deltaTime); t += Time.deltaTime; yield return null; }
            Assert.Greater(cc.transform.position.z, 0.6f, "open door must pass");
        }
    }
    public sealed class Building_Bungalow_S1 : BuildingTraversalBase { protected override int Seed => 1; }
    public sealed class Building_House_S4 : BuildingTraversalBase { protected override int Seed => 4; }
    public sealed class Building_Shop3St_S5 : BuildingTraversalBase { protected override int Seed => 5; }
    public sealed class Building_Apartment4St_S9 : BuildingTraversalBase { protected override int Seed => 9; }
}
