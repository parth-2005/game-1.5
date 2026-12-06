using UnityEngine;
using Unity.Profiling;
using UnityEngine.Profiling;

namespace Game15.Benchmark
{
    /// <summary>Minimal IMGUI developer panel (F1). Shows live measured values only.</summary>
    public sealed class DebugPanel : MonoBehaviour
    {
        public bool visible = true;
        float _smooth = 16.6f; int _fi; readonly float[] _ring = new float[120];

        void Update()
        {
            if (UnityEngine.InputSystem.Keyboard.current != null && UnityEngine.InputSystem.Keyboard.current.f1Key.wasPressedThisFrame) visible = !visible;
            _ring[_fi++ % _ring.Length] = Time.unscaledDeltaTime * 1000f;
            _smooth = Mathf.Lerp(_smooth, Time.unscaledDeltaTime * 1000f, 0.05f);
        }

        void OnGUI()
        {
            if (!visible) return;
            float max = 0; foreach (var v in _ring) if (v > max) max = v;
            var r = BenchmarkRunner.Instance;
            string txt =
                $"FPS {1000f / _smooth:F0}  frame {_smooth:F2} ms  (max/120f {max:F1} ms)\n" +
                $"GPU {SystemInfo.graphicsDeviceName} [{SystemInfo.graphicsDeviceType}]\n" +
                $"Mem: Unity {Profiler.GetTotalAllocatedMemoryLong() / 1048576} MB, mono {Profiler.GetMonoUsedSizeLong() / 1048576} MB\n" +
                $"Bench: {(r != null ? r.Status : "n/a")}   Quality {QualitySettings.names[QualitySettings.GetQualityLevel()]}   [F1] toggle";
            GUI.Box(new Rect(8, 8, 520, 78), txt);
        }
    }
}
