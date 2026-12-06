using Game15.Benchmark;
using Game15.Core;
using NUnit.Framework;

namespace Game15.Tests
{
    public class FrameStatsTests
    {
        [Test] public void Percentile_NearestRank()
        {
            var s = new double[100]; for (int i = 0; i < 100; i++) s[i] = i + 1;
            Assert.AreEqual(99, FrameStats.Percentile(s, 99));
            Assert.AreEqual(95, FrameStats.Percentile(s, 95));
            Assert.AreEqual(100, FrameStats.Percentile(s, 100));
        }

        [Test] public void Compute_ConstantFrames()
        {
            var f = new double[600]; for (int i = 0; i < f.Length; i++) f[i] = 10.0;
            var r = FrameStats.Compute(f);
            Assert.AreEqual(100.0, r.avgFps, 1e-9);
            Assert.AreEqual(100.0, r.onePercentLowFps, 1e-9);
            Assert.AreEqual(100.0, r.worst1PctMeanFps, 1e-9);
            Assert.AreEqual(0, r.spikesOver50Ms);
        }

        [Test] public void Compute_OnePercentLowAndWorstMeanAreDistinct()
        {
            // 1000 frames: 990 at 10 ms, 10 at 100 ms. p99 (rank 990) = 10 ms, worst-1% mean = 100 ms.
            var f = new double[1000]; for (int i = 0; i < 990; i++) f[i] = 10; for (int i = 990; i < 1000; i++) f[i] = 100;
            var r = FrameStats.Compute(f);
            Assert.AreEqual(10.0, r.p99Ms, 1e-9);
            Assert.AreEqual(100.0, r.onePercentLowFps, 1e-9);
            Assert.AreEqual(10.0, r.worst1PctMeanFps, 1e-9);
            Assert.AreEqual(10, r.spikesOver50Ms);
        }

        [Test] public void Pcg32_IsDeterministicAndKeyed()
        {
            var a = new Pcg32(42); var b = new Pcg32(42);
            for (int i = 0; i < 100; i++) Assert.AreEqual(a.NextUInt(), b.NextUInt());
            Assert.AreNotEqual(Pcg32.ForKey(1, "A-0001").NextUInt(), Pcg32.ForKey(1, "A-0002").NextUInt());
            var r = new Pcg32(7); for (int i = 0; i < 1000; i++) { int v = r.Range(3, 9); Assert.That(v, Is.InRange(3, 8)); }
        }

        [Test] public void CommandLine_Parses()
        {
            var c = new CommandLine(new[] { "game", "-g15-bench", "-g15-seed", "7", "-g15-fps", "60" });
            Assert.IsTrue(c.Has("bench")); Assert.AreEqual(7, c.GetInt("seed", 0)); Assert.AreEqual(60, c.GetInt("fps", 0));
        }
    }
}
