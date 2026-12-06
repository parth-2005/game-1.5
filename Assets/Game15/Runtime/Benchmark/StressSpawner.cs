using System;
using System.Collections.Generic;
using Game15.Core;
using UnityEngine;

namespace Game15.Benchmark
{
    /// <summary>
    /// E1.2 WS1: spawns N buildings in a seeded grid for the asset-pipeline scalability test. CLI: -g15-rep F|M|I|E  -g15-n N  -g15-route vis|street|enter.
    /// F = fully furnished + active interiors (modular instancing), M = fully furnished (Blender merged shell), I = modular with INACTIVE interiors (only the nearest building's interior activates), J = merged shell + inactive interiors (proximity activation),
    /// E = exterior-only merged shell (no interior). N=0 spawns nothing (empty-scene baseline with identical lighting/post).
    /// </summary>
    public sealed class StressSpawner : MonoBehaviour
    {
        public GameObject[] modular, merged, exteriorOnly;
        public const float PitchX = 14f, PitchZ = 18f;
        string _rep; readonly List<Transform> _interiors = new List<Transform>(); readonly List<Vector3> _centers = new List<Vector3>(); int _active = -1; float _next;

        void Start()
        {
            var cl = new CommandLine(Environment.GetCommandLineArgs()); if (!cl.Has("rep")) return;
            _rep = cl.Get("rep", "F"); int n = cl.GetInt("n", 1);
            var set = (_rep == "M" || _rep == "J") ? merged : _rep == "E" ? exteriorOnly : modular; int cols = Mathf.Max(1, Mathf.CeilToInt(Mathf.Sqrt(n))), rows = Mathf.Max(1, Mathf.CeilToInt(n / (float)cols));
            Transform firstDoor = null;
            for (int i = 0; i < n; i++)
            {
                var go = Instantiate(set[i % set.Length], new Vector3((i % cols) * PitchX, 0, (i / cols) * PitchZ), Quaternion.identity, transform); go.name = $"B{i}";
                var interior = go.transform.Find("Interior"); _interiors.Add(interior); _centers.Add(go.transform.position + new Vector3(4, 1.5f, 5));
                if ((_rep == "I" || _rep == "J") && interior != null) interior.gameObject.SetActive(false);
                if (i == 0) firstDoor = go.transform.Find("FrontDoor");
            }
            float W = (cols - 1) * PitchX + 8, D = (rows - 1) * PitchZ + 10; var center = new Vector3(W / 2, 3, D / 2);
            var runner = GetComponent<BenchmarkRunner>() ?? FindFirstObjectByType<BenchmarkRunner>();
            // vis: orbit well outside the grid looking at its centre (whole grid in view where the frustum allows)
            float R = Mathf.Max(W, D) * 0.75f + 30f; var orbit = new Vector3[16];
            for (int k = 0; k < orbit.Length; k++) { float a = k / 16f * Mathf.PI * 2; orbit[k] = new Vector3(center.x + Mathf.Cos(a) * R, 26f, center.z + Mathf.Sin(a) * R); }
            runner.namedRoutes["vis"] = orbit; runner.namedLookAt["vis"] = center; runner.namedSpeed["vis"] = 14f;
            // street: eye-height zig-zag through the street corridors between building columns (buildings occlude each other; frustum culling only, no baked occlusion)
            var street = new List<Vector3>(); int streets = Mathf.Clamp(cols, 1, 3);
            for (int c = 0; c < streets; c++) { float x = c * PitchX + 11f; bool up = c % 2 == 0; street.Add(new Vector3(x, 1.7f, up ? -12 : D + 8)); street.Add(new Vector3(x, 1.7f, up ? D + 8 : -12)); }
            runner.namedRoutes["street"] = street.ToArray(); runner.namedSpeed["street"] = 5f;
            // enter: in through building 0's front door, living room, hall, and back out (interior/exterior traversal + activation)
            float fx = firstDoor != null ? firstDoor.position.x : 3f; var fwd = new[] { new Vector3(fx, 1.6f, -8f), new Vector3(fx, 1.6f, 1.2f), new Vector3(3f, 1.6f, 2.4f), new Vector3(3f, 1.6f, 5.5f), new Vector3(3f, 1.6f, 9f) };
            var loop = new List<Vector3>(fwd); for (int i = fwd.Length - 2; i >= 1; i--) loop.Add(fwd[i]);
            runner.namedRoutes["enter"] = loop.ToArray(); runner.namedSpeed["enter"] = 3f;
            G15Log.Info("stress", $"spawned rep={_rep} n={n} grid={cols}x{rows}");
        }

        void Update()
        {
            if ((_rep != "I" && _rep != "J") || Camera.main == null || Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 0.25f; var p = Camera.main.transform.position; int best = -1; float bd = 14f * 14f;   // activation radius 14 m
            for (int i = 0; i < _centers.Count; i++) { float d = (new Vector3(_centers[i].x, p.y, _centers[i].z) - p).sqrMagnitude; if (d < bd) { bd = d; best = i; } }
            if (best == _active) return;
            if (_active >= 0 && _interiors[_active] != null) _interiors[_active].gameObject.SetActive(false);
            if (best >= 0 && _interiors[best] != null) _interiors[best].gameObject.SetActive(true);
            _active = best;
        }
    }
}
