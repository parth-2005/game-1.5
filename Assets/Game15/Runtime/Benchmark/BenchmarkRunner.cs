using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Game15.Core;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.Rendering;

namespace Game15.Benchmark
{
    /// <summary>
    /// In-player benchmark: applies config, warms up, samples per-frame data, writes CSV + JSON, exits.
    /// Serves R6 (combined validation) and every milestone's perf acceptance. Counters that the player build
    /// cannot supply are written as "unavailable" (never estimated).
    /// </summary>
    public sealed class BenchmarkRunner : MonoBehaviour
    {
        public static BenchmarkRunner Instance { get; private set; }
        public BenchConfig Config { get; private set; } = new BenchConfig();
        public bool Running { get; private set; }
        public string Status { get; private set; } = "idle";

        /// <summary>Optional camera to drive along a route. If null, uses Camera.main.</summary>
        public Transform cameraRig;
        /// <summary>Route waypoints (closed loop). If empty, a default circular orbit is used.</summary>
        public Vector3[] route = Array.Empty<Vector3>();
        /// <summary>Used instead of <see cref="route"/> when the scenario name contains "interior"; the camera looks ahead along the route.</summary>
        public Vector3[] routeInterior = Array.Empty<Vector3>();
        public Vector3 routeLookAt = new Vector3(0, 1.5f, 0);

        readonly List<float> _frameMs = new List<float>(1 << 16);
        readonly List<float> _cpuMs = new List<float>(1 << 16);
        readonly List<float> _gpuMs = new List<float>(1 << 16);
        readonly StringBuilder _series = new StringBuilder();
        ProfilerRecorder _draw, _setPass, _tris, _gcFrame;
        readonly FrameTiming[] _ft = new FrameTiming[1];

        void Awake()
        {
            Instance = this;
            var cl = new CommandLine(Environment.GetCommandLineArgs());
            if (cl.Has("bench"))
            {
                Config = BenchConfig.FromCommandLine(cl);
                // The IMGUI panel allocates every frame; keep it out of measurements unless explicitly requested.
                var panel = GetComponent<DebugPanel>(); if (panel != null) panel.visible = cl.Has("panel");
                foreach (var w in FindObjectsByType<Game15.Interaction.DebugWalker>(FindObjectsSortMode.None)) w.enabled = false;   // the benchmark drives the camera
                DontDestroyOnLoad(gameObject);
                StartCoroutine(Run());
            }
        }

        public void StartBenchmark(BenchConfig cfg) { if (Running) return; Config = cfg; StartCoroutine(Run()); }

        void Apply(BenchConfig c)
        {
            Screen.SetResolution(c.width, c.height, FullScreenMode.Windowed);
            QualitySettings.vSyncCount = c.vSyncCount;
            Application.targetFrameRate = c.targetFps > 0 ? c.targetFps : -1;
            if (c.qualityLevel >= 0) QualitySettings.SetQualityLevel(c.qualityLevel, true);
            var urp = GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset;
            if (urp != null) urp.renderScale = c.renderScale;
        }

        IEnumerator Run()
        {
            Running = true;
            var c = Config;
            Apply(c);
            G15Log.Info("bench", $"start scenario={c.scenario} seed={c.seed} trial={c.trial} warmup={c.warmupSec}s duration={c.durationSec}s fps={c.targetFps} vsync={c.vSyncCount}");
            _draw = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            _setPass = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            _tris = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            _gcFrame = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Allocated In Frame");

            Status = "warmup";
            float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < c.warmupSec) { DriveRoute(Time.realtimeSinceStartup - t0); yield return null; }

            Status = "recording";
            _series.AppendLine("t_s,rss_mb,managed_mb,unity_alloc_mb,gc_collections");
            float start = Time.realtimeSinceStartup, nextSample = 0f;
            double drawSum = 0, setPassSum = 0, trisSum = 0, gcSum = 0; long counterFrames = 0;
            bool counterValid = _draw.Valid && _tris.Valid;
            bool gpuSeen = false;
            while (true)
            {
                float t = Time.realtimeSinceStartup - start;
                if (t >= c.durationSec) break;
                DriveRoute(t);
                _frameMs.Add(Time.unscaledDeltaTime * 1000f);
                FrameTimingManager.CaptureFrameTimings();
                if (FrameTimingManager.GetLatestTimings(1, _ft) > 0)
                {
                    // FrameTimingManager can return stale/garbage values (seen: 2e9 ms); accept only plausible samples.
                    double cpu = _ft[0].cpuFrameTime, gpu = _ft[0].gpuFrameTime;
                    _cpuMs.Add(cpu > 0 && cpu < 1000 ? (float)cpu : float.NaN);
                    _gpuMs.Add(gpu > 0 && gpu < 1000 ? (float)gpu : float.NaN);
                    if (gpu > 0 && gpu < 1000) gpuSeen = true;
                }
                if (counterValid)
                {
                    drawSum += _draw.LastValue; setPassSum += _setPass.Valid ? _setPass.LastValue : 0; trisSum += _tris.LastValue;
                    gcSum += _gcFrame.Valid ? _gcFrame.LastValue : 0; counterFrames++;
                }
                if (t >= nextSample)
                {
                    nextSample += 1f;
                    _series.Append(t.ToString("F1", CultureInfo.InvariantCulture)).Append(',')
                        .Append(ReadRssMb().ToString("F1", CultureInfo.InvariantCulture)).Append(',')
                        .Append((GC.GetTotalMemory(false) / 1048576.0).ToString("F1", CultureInfo.InvariantCulture)).Append(',')
                        .Append((Profiler.GetTotalAllocatedMemoryLong() / 1048576.0).ToString("F1", CultureInfo.InvariantCulture)).Append(',')
                        .Append(GC.CollectionCount(0)).AppendLine();
                }
                yield return null;
            }

            Status = "writing";
            if (!string.IsNullOrEmpty(c.screenshot))
            {
                string shot = Path.GetFullPath(c.screenshot);
                Directory.CreateDirectory(Path.GetDirectoryName(shot));
                ScreenCapture.CaptureScreenshot(shot);
                yield return null; yield return null;
            }
            int code = 0;
            try { WriteResults(counterFrames, drawSum, setPassSum, trisSum, gcSum, gpuSeen); }
            catch (Exception e) { G15Log.Error("bench", e.ToString()); code = 2; }
            _draw.Dispose(); _setPass.Dispose(); _tris.Dispose(); _gcFrame.Dispose();
            Running = false; Status = "done";
            G15Log.Info("bench", $"done exit={code}");
            if (new CommandLine(Environment.GetCommandLineArgs()).Has("bench")) Application.Quit(code);
        }

        static Vector3 Eval(Vector3[] pts, float u)
        {
            u = Mathf.Repeat(u, 1f) * pts.Length; int i = Mathf.FloorToInt(u) % pts.Length;
            return Vector3.Lerp(pts[i], pts[(i + 1) % pts.Length], u - Mathf.Floor(u));
        }

        void DriveRoute(float t)
        {
            var tr = cameraRig != null ? cameraRig : (Camera.main != null ? Camera.main.transform : null);
            if (tr == null) return;
            var pts = (Config.scenario != null && Config.scenario.Contains("interior") && routeInterior.Length >= 2) ? routeInterior : route;
            float loop = Mathf.Max(1f, Config.durationSec);
            if (pts != null && pts.Length >= 2)
            {
                tr.position = Eval(pts, t / loop);
                tr.LookAt(Eval(pts, (t + 1.0f) / loop) + new Vector3(0, -0.15f, 0));   // look ~1 s ahead along the route
                return;
            }
            float a = t / 30f * Mathf.PI * 2f;
            tr.position = new Vector3(routeLookAt.x + Mathf.Cos(a) * 25f, 6f, routeLookAt.z + Mathf.Sin(a) * 25f);
            tr.LookAt(routeLookAt);
        }

        static double ReadRssMb()
        {
            try
            {
                foreach (var line in File.ReadLines("/proc/self/status"))
                    if (line.StartsWith("VmRSS:", StringComparison.Ordinal))
                    {
                        var parts = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
                        return double.Parse(parts[1], CultureInfo.InvariantCulture) / 1024.0;
                    }
            }
            catch { }
            return -1;
        }

        [Serializable] class Summary
        {
            public string scenario; public int seed, trial; public string unityVersion, platform, graphicsApi, gpu, gpuVendor, cpu;
            public int gpuVramMbReported, systemRamMb, targetFps, vSyncCount, budgetFps, width, height; public double budgetMs, pctFramesWithinBudget; public string qualityName; public float renderScale;
            public string buildCommit; public bool developmentBuild;
            public FrameStatsResult frame;
            public string cpuTimeMs, gpuTimeMs, drawCalls, setPassCalls, triangles, gcAllocPerFrameBytes;
            public string notes;
        }

        void WriteResults(long counterFrames, double draw, double setPass, double tris, double gc, bool gpuSeen)
        {
            var c = Config;
            string dir = Path.GetFullPath(Path.Combine(c.outDir, "trial" + c.trial));
            Directory.CreateDirectory(dir);
            var sb = new StringBuilder("frame,frame_ms,cpu_ms,gpu_ms\n");
            for (int i = 0; i < _frameMs.Count; i++)
                sb.Append(i).Append(',').Append(_frameMs[i].ToString("F3", CultureInfo.InvariantCulture)).Append(',')
                  .Append(i < _cpuMs.Count && !float.IsNaN(_cpuMs[i]) ? _cpuMs[i].ToString("F3", CultureInfo.InvariantCulture) : "unavailable").Append(',')
                  .Append(gpuSeen && i < _gpuMs.Count && !float.IsNaN(_gpuMs[i]) ? _gpuMs[i].ToString("F3", CultureInfo.InvariantCulture) : "unavailable").Append('\n');
            File.WriteAllText(Path.Combine(dir, "frames.csv"), sb.ToString());
            File.WriteAllText(Path.Combine(dir, "series.csv"), _series.ToString());

            var fm = new double[_frameMs.Count];
            for (int i = 0; i < fm.Length; i++) fm[i] = _frameMs[i];
            string Avg(List<float> l, bool ok) { if (!ok) return "unavailable"; double s = 0; int n = 0; foreach (var v in l) if (!float.IsNaN(v)) { s += v; n++; } return n == 0 ? "unavailable" : (s / n).ToString("F3", CultureInfo.InvariantCulture) + $" (n={n}/{l.Count})"; }
            string CAvg(double s) => counterFrames > 0 ? (s / counterFrames).ToString("F1", CultureInfo.InvariantCulture) : "unavailable";
            var sum = new Summary
            {
                scenario = c.scenario, seed = c.seed, trial = c.trial,
                unityVersion = Application.unityVersion, platform = Application.platform.ToString(),
                graphicsApi = SystemInfo.graphicsDeviceType.ToString(), gpu = SystemInfo.graphicsDeviceName, gpuVendor = SystemInfo.graphicsDeviceVendor,
                cpu = SystemInfo.processorType, gpuVramMbReported = SystemInfo.graphicsMemorySize, systemRamMb = SystemInfo.systemMemorySize,
                targetFps = c.targetFps, vSyncCount = c.vSyncCount, width = Screen.width, height = Screen.height,
                qualityName = QualitySettings.names[QualitySettings.GetQualityLevel()], renderScale = c.renderScale,
                developmentBuild = Debug.isDebugBuild, buildCommit = Resources.Load<TextAsset>("buildinfo")?.text.Trim() ?? "unknown",
                frame = FrameStats.Compute(fm), budgetFps = c.budgetFps,
                cpuTimeMs = Avg(_cpuMs, _cpuMs.Count > 0), gpuTimeMs = Avg(_gpuMs, gpuSeen),
                drawCalls = CAvg(draw), setPassCalls = CAvg(setPass), triangles = CAvg(tris), gcAllocPerFrameBytes = CAvg(gc),
                notes = "Counters marked 'unavailable' are not supplied by this build/platform and are not estimated."
            };
            if (c.budgetFps > 0)
            {   // headroom metric: share of frames that finished within the target frame time (+10% tolerance for pacing jitter)
                sum.budgetMs = 1000.0 / c.budgetFps; int ok = 0; foreach (var v in fm) if (v <= sum.budgetMs * 1.10) ok++;
                sum.pctFramesWithinBudget = fm.Length > 0 ? 100.0 * ok / fm.Length : 0;
            }
            File.WriteAllText(Path.Combine(dir, "summary.json"), JsonUtility.ToJson(sum, true));
            File.WriteAllText(Path.Combine(dir, "config.json"), JsonUtility.ToJson(c, true));
            G15Log.Info("bench", $"wrote {dir} avgFps={sum.frame.avgFps:F1} p99={sum.frame.p99Ms:F2}ms gpu={sum.gpu} api={sum.graphicsApi}");
        }
    }
}
