# G1 review — E1 asset pipeline & furnished house (5–10 min)
**Build:** `Builds/Linux/Game15.x86_64` (release, Mono, Vulkan). Starts in `E1_House` (Unity modular route). Compare route B with `Builds/Linux/Game15.x86_64 -g15-scene E1_House_Blender`.
**Controls:** WASD move, mouse look, Shift run, **E** open/close doors, Esc releases the cursor, F1 toggles the stats panel (hidden by default in builds started without `-g15-panel`; add `-g15-panel` to show it).
**Look at pictures first (local files):** `Captures/house_sheet.png` (15 views), `Captures/turntable_sheet.png` (furniture/props), `Captures/variants_sheet.png` (12 generated houses).

## Checklist
1. Walk in through the front door. Does scale feel right (door height, ceilings, stairs, furniture)?
2. Open/close 3 doors (front, interior, upstairs). Feel and visual correctness?
3. Climb the stairs and walk every room upstairs. Any snagging, clipping, odd gaps or floating objects?
4. Visual quality vs the target ("semi-realistic game-ready", see `docs/STYLE_GUIDE.md`): materials, lighting, shadows, furniture shapes. Rate **L1 / L1.5 / L2 / L3** and say what holds it back.
5. Compare route A and route B: any visible difference?
6. Variants sheet: do the 12 houses look like a believable street, or all the same house?
7. Anything that feels like "obviously generated" rather than designed?

## Decision (record in `docs/EXPERIMENT_LOG.md`)
ACCEPT / REVISE / DEFER, with notes. Also: approve or change the style direction, and say whether generative-AI assets (deferred until after G1) should be explored next.
