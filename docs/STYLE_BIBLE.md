# Style bible (draft for Gate A) — fictional contemporary western-Indian coastal town
Game: third-person open-world, story-driven, ~8–10 main missions. Setting, institutions, businesses and characters are **fictional**; no religious, communal or regional stereotypes (no real signage, brands, places or identifiable institutions; invented script-neutral shop names, mixed languages only as texture noise). Era not fixed → **era-agnostic geometry with swappable "era layer"** (signage, vehicles, AC/satellite/solar clutter, paint palette, props).
Visual ambition: **GTA IV environmental fidelity** (primary), Sleeping Dogs (urban density), Mafia II (coherence). Not modern AAA photorealism.

## 1. What the references say (analysis, not copying)
| Reference | Takeaways for our pipeline |
|---|---|
| R01 GTA IV tenement | Façade = ≥ 5 depth layers: brick courses (visible, irregular), recessed windows (≥ 10 cm reveal), lintel/sill bands, corbelled parapet frieze, shopfront + awning + sign + roll door at street level. Strong baked-feeling shadow, grime gradients near the ground, small clutter (dumpster, signage, fixtures). |
| R02 GTA IV warehouse | Big, simple volumes made convincing by: two-tone walls, large gridded windows, canopy, external stair, rust streaks, painted-sign decals, roof vents. Detail density concentrates at openings and edges. |
| R03 Sleeping Dogs | Density comes from layered signage/awnings/AC units/shutters repeated with variation; wet, dirty ground; deep atmospheric perspective. |
| R04 Mafia II | Coherence = one typology varied by colour, porch/dormer/chimney options; surrounded by poles, wires, fences, hedges, cars. |
| R05 Indian coastal house | Massing carries it: cantilevered/curved balconies, round columns, parapets with railings, rooftop terrace, louvered timber, cream/grey plaster with drainpipes and staining, lush planting. |
| R10 Indian interior | Teak door + architrave, glossy tile floor with reflections, false ceiling + cove light, curtains, grilled windows, ceiling fan, switchboards, wooden furniture with quilted cushions, wall-panel feature, skirting. |

## 2. Architectural identity (typologies, all parametric)
Flat **RCC roofs with parapets**, roof terraces, **water tanks**, stair headrooms, solar water heaters/dishes (era layer); **chajjas** (sunshades) over openings; **balconies** (RCC slab + MS/glass/timber railing), projecting bays; **louvered timber/aluminium windows with grilles**, teak/flush doors; compound walls + gates; ground-floor **shopfronts with roll shutters** under residential floors; older coastal **bungalows with sloped clay-tile roofs and verandas**; low-rise **apartment blocks** (3–5 storeys, balcony grid); workshops/warehouses with sheet roofs. Colour washes (white, ochre, pastel, terracotta, teal), monsoon moisture/algae streaks, rust, peeling paint, wiring and meter boxes. Interiors: vitrified/Kota/mosaic floors, false ceilings, fans, switchboards.
**Superseded from E1.1:** brick façade + red gable roof (Western placeholder) is retained only as the comparison baseline.

## 3. Rubric (agreed definitions)
1 primitive/greybox · 2 textured prototype · 3 believable, detailed game-ready asset · **4 GTA IV-adjacent** · 5 exceeds the ambition.
Categories (each scored by agent self-inspection and owner): (a) silhouette/massing, (b) façade depth & architectural detail, (c) material richness, (d) weathering/age, (e) interior dressing, (f) coherence/identity, (g) variety across a lineup. **Pass: mean ≥ 3.5, no category < 3.**
Evaluation views (fixed, all reported, none cherry-picked): exterior at 2–5 m and 15–30 m; ≥ 4 representative interior rooms; architectural close-ups (door, window, balcony, parapet); a ≥ 12-building seeded lineup; identical lighting/cameras to E1.1 for the before/after.
Final acceptance is the owner's.

## 4. Measurable proxies (necessary, not sufficient)
≥ 3 distinct volumes/roof planes per building; ≥ 5 façade depth layers (reveal ≥ 0.1 m, sill, lintel/chajja, parapet/cornice, plus balcony/awning/shopfront); ≥ 3 material families per façade; per-instance tint + dirt/edge masks; texel density ≥ 512 px/m (1024 on hero faces); building LOD0 15–40 k tris with 3 LODs; ≥ 5 footprint/roof types in a 12-building lineup; furniture solver degradation < 20 % on original 4×4 m **and** revised rooms.
