using UnityEngine;

namespace Game15.Interaction
{
    public interface IInteractable { string Prompt { get; } void Interact(Transform actor); }

    /// <summary>Hinged door. <see cref="leaf"/> pivot must be at the hinge edge; rotates about local Y.</summary>
    public sealed class Door : MonoBehaviour, IInteractable
    {
        public Transform leaf;
        /// <summary>Blocks while closed or swinging; disabled once fully open so agents/players never snag on the leaf resting at the jamb.</summary>
        public Collider leafCollider;
        public float openAngle = 100f, degreesPerSecond = 200f;
        public bool startOpen;
        public bool IsOpen { get; private set; }
        public float CurrentAngle { get; private set; }

        void Awake() { IsOpen = startOpen; CurrentAngle = startOpen ? openAngle : 0f; Apply(); }
        public string Prompt => IsOpen ? "Close door" : "Open door";
        public void Interact(Transform actor) { IsOpen = !IsOpen; }
        public void SetOpen(bool open, bool instant = false) { IsOpen = open; if (instant) { CurrentAngle = open ? openAngle : 0f; Apply(); } }

        void Update()
        {
            float target = IsOpen ? openAngle : 0f;
            if (Mathf.Approximately(CurrentAngle, target)) return;
            CurrentAngle = Mathf.MoveTowards(CurrentAngle, target, degreesPerSecond * Time.deltaTime);
            Apply();
        }
        void Apply()
        {
            if (leaf != null) leaf.localRotation = Quaternion.Euler(0, CurrentAngle, 0);
            if (leafCollider != null) leafCollider.enabled = !(IsOpen && Mathf.Approximately(CurrentAngle, openAngle));
        }
    }
}
