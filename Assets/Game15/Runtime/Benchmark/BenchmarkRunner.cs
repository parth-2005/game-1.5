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
        /// <summary>Named routes (selected with -g15-route). Traversed at <see cref="namedSpeed"/> m/s so route length does not change camera speed; if a look-at point is registered the camera looks at it, otherwise ahead along the route.</summary>
        public System.Collections.Generic.Dictionary<string, Vector3[]> namedRoutes = new System.Collections.Generic.Dictionary<string, Vector3[]>();
        public System.Collections.Generic.Dictionary<string, float> namedSpeed = new System.Collections.Generic.Dictionary<string, float>();
        public System.Collections.Generic.Dictionary<string, Vector3> namedLookAt = new System.Collections.Generic.Dictionary<string, Vector3>();
        public Vector3 routeLookAt = new Vector3(0, 1.5f, 0);

        readonly List<float> _frameMs = new List<float>(1 << 16);
        readonly List<float> _cpuMs = new List<float>(1 << 16);
        readonly List<float> _gpuMs = new List<float>(1 << 16);
        readonly List<float> _mainMs = new List<float>(1 << 16), _renderMs = new List<float>(1 << 16);
        ProfilerRecorder _batches, _shadowCasters;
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

        string _toggles = "";
        /// <summary>A/B diagnostics for WS0 (applied once after scene setup): -g15-msaa N, -g15-cascades N, -g15-srpb 0|1, -g15-shadowdist M, -g15-mainshadow 0|1, -g15-shadowlights 0|1, -g15-lightsoff 1.</summary>
        void ApplyToggles()
        {
            var cl = new CommandLine(Environment.GetCommandLineArgs()); var urp = GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset; var sb = new StringBuilder();
            if (urp != null)
            {
                if (cl.Has("msaa")) { urp.msaaSampleCount = cl.GetInt("msaa", 4); sb.Append($"msaa={urp.msaaSampleCount} "); }
                if (cl.Has("cascades")) { urp.shadowCascadeCount = cl.GetInt("cascades", 4); sb.Append($"cascades={urp.shadowCascadeCount} "); }
                if (cl.Has("srpb")) { urp.useSRPBatcher = cl.GetInt("srpb", 1) == 1; sb.Append($"srpb={urp.useSRPBatcher} "); }
                if (cl.Has("shadowdist")) { urp.shadowDistance = cl.GetFloat("shadowdist", 60f); sb.Append($"shadowdist={urp.shadowDistance} "); }
                
            }
            if (cl.Has("mainshadow") && cl.GetInt("mainshadow", 1) == 0) { foreach (var dl in FindObjectsByType<Light>(FindObjectsSortMode.None)) if (dl.type == LightType.Directional) dl.shadows = LightShadows.None; sb.Append("mainshadow=0 "); }
            // WS5 lighting elements (60 FPS cost measurement): -g15-ssao 0|1, -g15-grade 0|1, -g15-trilight 0|1
            if (cl.Has("trilight") && cl.GetInt("trilight", 0) == 1) { RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(0.52f, 0.62f, 0.78f); RenderSettings.ambientEquatorColor = new Color(0.50f, 0.47f, 0.42f); RenderSettings.ambientGroundColor = new Color(0.22f, 0.19f, 0.16f); sb.Append("trilight=1 "); }
            if (cl.Has("grade") && cl.GetInt("grade", 0) == 1)
            {
                var vol = FindFirstObjectByType<UnityEngine.Rendering.Volume>(); if (vol != null && vol.profile != null)
                {
                    var wb = vol.profile.Add<UnityEngine.Rendering.Universal.WhiteBalance>(); wb.temperature.Override(12f); var ca = vol.profile.Add<UnityEngine.Rendering.Universal.ColorAdjustments>(); ca.contrast.Override(12f); ca.saturation.Override(8f); ca.postExposure.Override(0.1f);
                    var vg = vol.profile.Add<UnityEngine.Rendering.Universal.Vignette>(); vg.intensity.Override(0.22f); vg.smoothness.Override(0.5f); sb.Append("grade=1 ");
                }
            }
            if (cl.Has("ssao") && cl.GetInt("ssao", 0) == 1)
            {
                var asset = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline; var fld = asset.GetType().GetField("m_RendererDataList", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
                if (fld != null) foreach (var rd in (UnityEngine.Rendering.Universal.ScriptableRendererData[])fld.GetValue(asset)) foreach (var f in rd.rendererFeatures) if (f != null && f.GetType().Name.Contains("ScreenSpaceAmbientOcclusion")) { f.SetActive(true); sb.Append("ssao=1 "); }
            }
            if (cl.Has("shadowlights") || cl.Has("lightsoff"))
                foreach (var l in FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                {
                    if (l.type != LightType.Point) continue;
                    if (cl.GetInt("lightsoff", 0) == 1) l.enabled = false; else l.shadows = cl.GetInt("shadowlights", 1) == 1 ? LightShadows.Soft : LightShadows.None;
                }
            if (cl.Has("shadowlights")) sb.Append($"shadowlights={cl.Get("shadowlights")} "); if (cl.Has("lightsoff")) sb.Append("lightsoff ");
            _toggles = sb.ToString().Trim(); if (_toggles.Length > 0) G15Log.Info("bench", "toggles: " + _toggles);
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
            _batches = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count"); _shadowCasters = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Shadow Casters Count");

            yield return null;   // let scene spawners (Start) run before toggles are applied
            ApplyToggles();
            Status = "warmup";
            float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < c.warmupSec) { DriveRoute(Time.realtimeSinceStartup - t0); yield return null; }

            Status = "recording";
            _series.AppendLine("t_s,rss_mb,managed_mb,unity_alloc_mb,gc_collections");
            float start = Time.realtimeSinceStartup, nextSample = 0f;
            double drawSum = 0, setPassSum = 0, trisSum = 0, gcSum = 0, batchSum = 0, shadowSum = 0; long counterFrames = 0;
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
                    double cm = _ft[0].cpuMainThreadFrameTime, cr = _ft[0].cpuRenderThreadFrameTime;
                    _mainMs.Add(cm > 0 && cm < 1000 ? (float)cm : float.NaN); _renderMs.Add(cr > 0 && cr < 1000 ? (float)cr : float.NaN);
                    if (gpu > 0 && gpu < 1000) gpuSeen = true;
                }
                if (counterValid)
                {
                    drawSum += _draw.LastValue; setPassSum += _setPass.Valid ? _setPass.LastValue : 0; trisSum += _tris.LastValue;
                    gcSum += _gcFrame.Valid ? _gcFrame.LastValue : 0; counterFrames++;
                    batchSum += _batches.Valid ? _batches.LastValue : 0; shadowSum += _shadowCasters.Valid ? _shadowCasters.LastValue : 0;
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
            try { WriteResults(counterFrames, drawSum, setPassSum, trisSum, gcSum, gpuSeen, batchSum, shadowSum); }
            catch (Exception e) { G15Log.Error("bench", e.ToString()); code = 2; }
            _batches.Dispose(); _shadowCasters.Dispose(); _draw.Dispose(); _setPass.Dispose(); _tris.Dispose(); _gcFrame.Dispose();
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
            if (!string.IsNullOrEmpty(Config.route) && namedRoutes.TryGetValue(Config.route, out var np) && np.Length >= 2)
            {
                float speed = namedSpeed.TryGetValue(Config.route, out var sp) ? sp : 6f; float total = 0; for (int i = 0; i < np.Length; i++) total += Vector3.Distance(np[i], np[(i + 1) % np.Length]);
                Vector3 At(float dist) { dist = Mathf.Repeat(dist, total); for (int i = 0; i < np.Length; i++) { var a0 = np[i]; var b0 = np[(i + 1) % np.Length]; float l = Vector3.Distance(a0, b0); if (dist <= l) return Vector3.Lerp(a0, b0, l > 0 ? dist / l : 0); dist -= l; } return np[0]; }
                float d0 = t * speed; tr.position = At(d0);
                if (namedLookAt.TryGetValue(Config.route, out var la)) tr.LookAt(la); else tr.LookAt(At(d0 + speed) + new Vector3(0, -0.15f, 0));
                return;
            }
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
            public string cpuMainThreadMs, cpuRenderThreadMs, batches, shadowCasters, route, toggles; public string cpuTimeMs, gpuTimeMs, drawCalls, setPassCalls, triangles, gcAllocPerFrameBytes;
            public string notes;
        }

        void WriteResults(long counterFrames, double draw, double setPass, double tris, double gc, bool gpuSeen, double batches, double shadowCasters)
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
                cpuMainThreadMs = Avg(_mainMs, _mainMs.Count > 0), cpuRenderThreadMs = Avg(_renderMs, _renderMs.Count > 0), batches = CAvg(batches), shadowCasters = CAvg(shadowCasters), route = c.route, toggles = _toggles,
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
