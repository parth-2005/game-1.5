using System.Collections;
using Game15.Benchmark;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Game15.Tests
{
    public class BaselineSceneTests
    {
        [UnityTest] public IEnumerator BaselineScene_Loads_WithHarness()
        {
            yield return SceneManager.LoadSceneAsync("Assets/Game15/Scenes/Baseline_Empty.unity", LoadSceneMode.Single);
            yield return null;
            Assert.IsNotNull(Object.FindFirstObjectByType<BenchmarkRunner>());
            Assert.IsNotNull(Camera.main);
        }
    }
}
