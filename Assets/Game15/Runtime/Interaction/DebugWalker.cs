using UnityEngine;
using UnityEngine.InputSystem;

namespace Game15.Interaction
{
    /// <summary>TEMPORARY first-person tester for E1 review (WASD, mouse, Shift run, E interact). Replaced by the E3 controller.</summary>
    [RequireComponent(typeof(CharacterController))]
    public sealed class DebugWalker : MonoBehaviour
    {
        public Transform cameraPivot;
        public float walk = 2.2f, run = 4.5f, mouseSens = 0.1f, interactRange = 2.2f;
        /// <summary>Scripted input for automated walk tests (overrides keyboard when set).</summary>
        public Vector2? scriptedMove;
        float _pitch, _vy; CharacterController _cc; string _prompt = "";

        void Awake() { _cc = GetComponent<CharacterController>(); if (!Application.isBatchMode) { Cursor.lockState = CursorLockMode.Locked; } }

        void Update()
        {
            var kb = Keyboard.current; var mouse = Mouse.current;
            if (kb != null && kb.escapeKey.wasPressedThisFrame) Cursor.lockState = CursorLockMode.None;
            if (mouse != null && cameraPivot != null && Cursor.lockState == CursorLockMode.Locked)
            {
                var d = mouse.delta.ReadValue() * mouseSens;
                transform.Rotate(0, d.x, 0); _pitch = Mathf.Clamp(_pitch - d.y, -80f, 80f); cameraPivot.localEulerAngles = new Vector3(_pitch, 0, 0);
            }
            Vector2 m = scriptedMove ?? (kb == null ? Vector2.zero : new Vector2((kb.dKey.isPressed ? 1 : 0) - (kb.aKey.isPressed ? 1 : 0), (kb.wKey.isPressed ? 1 : 0) - (kb.sKey.isPressed ? 1 : 0)));
            float speed = (kb != null && kb.leftShiftKey.isPressed) ? run : walk;
            _vy = _cc.isGrounded ? -1f : _vy - 9.81f * Time.deltaTime;
            var v = (transform.right * m.x + transform.forward * m.y).normalized * speed; v.y = _vy;
            _cc.Move(v * Time.deltaTime);

            _prompt = "";
            if (cameraPivot != null && Physics.Raycast(cameraPivot.position, cameraPivot.forward, out var hit, interactRange, ~0, QueryTriggerInteraction.Ignore))
            {
                var it = hit.collider.GetComponentInParent<IInteractable>();
                if (it != null) { _prompt = "[E] " + it.Prompt; if (kb != null && kb.eKey.wasPressedThisFrame) it.Interact(transform); }
            }
        }

        void OnGUI()
        {
            GUI.Label(new Rect(Screen.width / 2f - 80, Screen.height / 2f + 20, 220, 24), _prompt);
            GUI.Label(new Rect(Screen.width / 2f - 2, Screen.height / 2f - 8, 10, 16), "+");
        }
    }
}
