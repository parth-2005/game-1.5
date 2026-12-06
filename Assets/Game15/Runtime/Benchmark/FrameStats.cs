using System;

namespace Game15.Benchmark
{
    /// <summary>Frame statistics. Definitions are normative; see docs/BENCHMARK_PROTOCOL.md.</summary>
    [Serializable]
    public struct FrameStatsResult
    {
        public int frames;
        public double totalSeconds;
        public double avgFps;
        public double avgFrameMs, p50Ms, p95Ms, p99Ms, maxMs;
        /// <summary>1000 / p99 frame time.</summary>
        public double onePercentLowFps;
        /// <summary>1000 / mean frame time of the slowest 1% of frames (min 1 frame).</summary>
        public double worst1PctMeanFps;
        public int spikesOver50Ms;
        public int framesOver33Ms;
    }

    public static class FrameStats
    {
        /// <summary>Nearest-rank percentile (p in (0,100]) on an ascending-sorted array.</summary>
        public static double Percentile(double[] sortedAsc, double p)
        {
            if (sortedAsc.Length == 0) return 0;
            int rank = (int)Math.Ceiling(p / 100.0 * sortedAsc.Length);
            rank = Math.Max(1, Math.Min(sortedAsc.Length, rank));
            return sortedAsc[rank - 1];
        }

        public static FrameStatsResult Compute(double[] frameMs)
        {
            var r = new FrameStatsResult { frames = frameMs.Length };
            if (frameMs.Length == 0) return r;
            var s = (double[])frameMs.Clone();
            Array.Sort(s);
            double sum = 0; foreach (var v in frameMs) sum += v;
            r.totalSeconds = sum / 1000.0;
            r.avgFrameMs = sum / frameMs.Length;
            r.avgFps = 1000.0 / r.avgFrameMs;
            r.p50Ms = Percentile(s, 50); r.p95Ms = Percentile(s, 95); r.p99Ms = Percentile(s, 99);
            r.maxMs = s[s.Length - 1];
            r.onePercentLowFps = r.p99Ms > 0 ? 1000.0 / r.p99Ms : 0;
            int n = Math.Max(1, (int)Math.Ceiling(s.Length * 0.01));
            double worstSum = 0;
            for (int i = s.Length - n; i < s.Length; i++) worstSum += s[i];
            double worstMean = worstSum / n;
            r.worst1PctMeanFps = worstMean > 0 ? 1000.0 / worstMean : 0;
            foreach (var v in frameMs) { if (v > 50.0) r.spikesOver50Ms++; if (v > 33.3) r.framesOver33Ms++; }
            return r;
        }
    }
}
