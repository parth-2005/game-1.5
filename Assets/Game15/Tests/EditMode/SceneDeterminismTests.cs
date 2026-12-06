using Game15.Editor;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;

namespace Game15.Tests
{
    public class SceneDeterminismTests
    {
        const string A = "Assets/Game15/Scenes/_tmp_detA.unity", B = "Assets/Game15/Scenes/_tmp_detB.unity";

        [Test] public void BaselineScene_RegenerationIsSemanticallyIdentical()
        {
            var original = EditorBuildSettings.scenes;
            try
            {
                SceneGenerator.GenerateBaseline(A, false);
                string sa = SceneGenerator.Signature(EditorSceneManager.GetActiveScene());
                SceneGenerator.GenerateBaseline(B, false);
                string sb = SceneGenerator.Signature(EditorSceneManager.GetActiveScene());
                Assert.IsNotEmpty(sa); Assert.AreEqual(sa, sb);
            }
            finally
            {
                AssetDatabase.DeleteAsset(A); AssetDatabase.DeleteAsset(B);
                EditorBuildSettings.scenes = original;
            }
        }
    }
}
