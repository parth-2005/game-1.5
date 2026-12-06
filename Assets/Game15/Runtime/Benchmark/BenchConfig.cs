using System;
using Game15.Core;

namespace Game15.Benchmark
{
    [Serializable]
    public sealed class BenchConfig
    {
        public string scenario = "baseline_empty";
        public int seed = 1;
        public float warmupSec = 10f;
        public float durationSec = 120f;
        public int trial = 0;
        /// <summary>0 = uncapped.</summary>
        public int targetFps = 0;
        public int vSyncCount = 0;
        /// <summary>Frame-rate the run is judged against (cap value, or display rate / vsync divider). 0 = none.</summary>
        public int budgetFps = 0;
        public int width = 1920, height = 1080;
        public float renderScale = 1f;
        public int qualityLevel = -1; // -1 = leave as is
        public string outDir = "benchmarks/raw/adhoc";
        public string screenshot = "";
        public string route = "";

        public static BenchConfig FromCommandLine(CommandLine c)
        {
            var d = new BenchConfig();
            d.scenario = c.Get("scenario", d.scenario);
            d.seed = c.GetInt("seed", d.seed);
            d.warmupSec = c.GetFloat("warmup", d.warmupSec);
            d.durationSec = c.GetFloat("duration", d.durationSec);
            d.trial = c.GetInt("trial", d.trial);
            d.targetFps = c.GetInt("fps", d.targetFps);
            d.vSyncCount = c.GetInt("vsync", d.vSyncCount); d.budgetFps = c.GetInt("budget", d.targetFps);
            d.width = c.GetInt("width", d.width);
            d.height = c.GetInt("height", d.height);
            d.renderScale = c.GetFloat("renderscale", d.renderScale);
            d.qualityLevel = c.GetInt("quality", d.qualityLevel);
            d.outDir = c.Get("out", d.outDir);
            d.screenshot = c.Get("screenshot", d.screenshot); d.route = c.Get("route", d.route);
            return d;
        }
    }
}
