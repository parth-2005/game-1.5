using System;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game15.Core
{
    /// <summary>Lets one build open any scene: "-g15-scene Name". Runs before the first scene loads.</summary>
    public static class SceneLauncher
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Launch()
        {
            var cl = new CommandLine(Environment.GetCommandLineArgs());
            string name = cl.Get("scene");
            if (!string.IsNullOrEmpty(name) && SceneManager.GetActiveScene().name != name) { G15Log.Info("scene", "launching " + name); SceneManager.LoadScene(name); }
        }
    }
}
