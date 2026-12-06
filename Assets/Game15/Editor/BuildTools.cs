using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Game15.Editor
{
    /// <summary>Headless build entry points. Exit code 0 on success, 1 on failure.</summary>
    public static class BuildTools
    {
        const string Out = "Builds/Linux/Game15.x86_64";

        [MenuItem("Game15/Build Linux (release)")]
        public static void BuildLinuxRelease() => Build(false);
        public static void BuildLinuxDevelopment() => Build(true);

        static void Build(bool dev)
        {
            try
            {
                ProjectConfigurator.Apply();
                // Never regenerate tracked scenes as a side effect of a build; just make sure the build list is right.
                if (!File.Exists(SceneGenerator.BaselinePath)) SceneGenerator.GenerateBaseline();
                else EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(SceneGenerator.BaselinePath, true) };
                Directory.CreateDirectory("Assets/Resources");
                File.WriteAllText("Assets/Resources/buildinfo.txt", GitCommit() + (dev ? "-dev" : ""));
                AssetDatabase.Refresh();
                string path = dev ? "Builds/LinuxDev/Game15.x86_64" : Out;
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                var opts = new BuildPlayerOptions
                {
                    scenes = new[] { SceneGenerator.BaselinePath },
                    locationPathName = path,
                    target = BuildTarget.StandaloneLinux64,
                    options = dev ? BuildOptions.Development | BuildOptions.AllowDebugging : BuildOptions.None
                };
                var rep = BuildPipeline.BuildPlayer(opts);
                Debug.Log($"[G15:build] result={rep.summary.result} size={rep.summary.totalSize / 1048576}MB time={rep.summary.totalTime} errors={rep.summary.totalErrors}");
                if (Application.isBatchMode) EditorApplication.Exit(rep.summary.result == BuildResult.Succeeded ? 0 : 1);
            }
            catch (Exception e)
            {
                Debug.LogError("[G15:build] " + e);
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }

        static string GitCommit()
        {
            try
            {
                var p = System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo("git", "rev-parse --short HEAD")
                { RedirectStandardOutput = true, UseShellExecute = false });
                string s = p.StandardOutput.ReadToEnd().Trim(); p.WaitForExit(); return s;
            }
            catch { return "unknown"; }
        }
    }
}
