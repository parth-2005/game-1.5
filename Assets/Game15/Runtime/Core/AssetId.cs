using UnityEngine;

namespace Game15.Core
{
    /// <summary>Stable asset ID (e.g. "A-0103") carried on every generated prefab; validated against file names and the manifest.</summary>
    public sealed class AssetId : MonoBehaviour
    {
        public string id;
        public string origin = "procedural"; // downloaded | procedural | manual | ai-generated
    }
}
