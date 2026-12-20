# Furniture Choices Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Buyers tap a piece of furniture in the tour and pick one of 3 look-alike pieces; the pick travels in the share link with their colours.

**Architecture:** Blender builds every choice of every spot, tagged `opt_<spot>_<k>`; zones are baked with all choices hidden (empty spots), then each choice is lit per vertex on its own and exported as a small GLB plus a top-down shadow image (day and night). The viewer (`web/js/furniture.js`) shows choice 0 at load, swaps on pick, multiplies the choice's shadow onto the floor, and stores picks in the existing `#style=` link and relay picks.

**Tech Stack:** Blender 4.4 Python (Cycles OptiX), A-Frame / three r173, playwright-core tests (node), Python QA scripts.

**Spec:** `docs/superpowers/specs/2026-12-18-furniture-choices-design.md`

## Global Constraints

- Do not commit or push (project rule): no commit steps in this plan; the user decides when.
- Blender: GPU only (`lib.gpu()` before any Cycles render or bake), one heavy Blender job at a time (16 GB RAM), jobs over 10 min in the background.
- No full bake without the user's explicit go-ahead after preview photos (Task 2-4 previews, Task 8).
- Each alternative fits its spot: footprint (x, y) at most 0.05 m larger than choice 0 on any side; walkways stay about 0.8 m; nothing touching, floating, sinking, reversed or intersecting.
- Phone budget: about 550-650k faces with trees. An alternative may have at most 1.2x the faces of choice 0.
- Choice GLB (meshopt-compressed by `tools/post.py`) at most 400 KB; shadow PNGs at most 64 KB each; nothing of choices 1-2 in the first download.
- Matching pieces change together: all dining chairs with the table, both nightstands of a room, all six recliners, a room's lounge-chair pair.
- Keep every existing test passing: `tools/qa.py`, `tools/contact.py`, `tools/doortest.mjs`, `tools/styletest.mjs`, `tools/vrstyletest.mjs`.

## Spots (keys are fixed; used in files, link and tests)

| key | room | choice 0 = today's items |
|---|---|---|
| master_bed | Master bedroom | `master bed` (film.py:369) |
| guest_bed | Guest bedroom | `guest bed` (film.py:417) |
| bed2_bed | Bedroom 2 | `bed 1` (kit.bed via villa.py) |
| bed3_bed | Bedroom 3 | `oak bed` (film.py:480) |
| living_sofa | Living | `living corner sofa` + `living corner return` (rooms.py:152) |
| hall_sofa | Drawing hall | `hall sofa` + `hall window sofa` (rooms.py:432) |
| lounge_sofa | Family lounge | `sofa 1` + `sofa 2` |
| dining | Dining | `dining table` + 6 `dining chair` (film.py:290, 295) |
| living_chairs, hall_chairs, lounge_chairs | Living / hall / lounge | the room's `black frame lounge chair` pair (film.py:533) |
| master_ns, guest_ns, bed2_ns, bed3_ns | each bedroom | the room's two nightstands |
| theatre | Home theatre | 6 `theatre recliner` (film.py:549) |

## Review Focus

1. An old or edited link names a spot or choice that does not exist (`f_master_bed.9`, `f_sofa_x.1`): the tour loads with choice 0 there and keeps the other picks. Test in Task 6.
2. Buyer taps choices quickly while a GLB is still loading: only the last pick ends up shown, never two pieces in one spot. Test in Task 6.
3. A choice GLB fails to load (offline, 404): the current piece stays, the picker shows the choice as unavailable, no page error. Test in Task 6.
4. Buyer recolours the sofa, then swaps it: the new sofa takes the chosen colour. Test in Task 6.
5. Day/night switch after a swap: the piece uses its night light and the night shadow image. Test in Task 6.

---

### Task 1: Tag choices in Blender and check their fit

**Files:**
- Modify: `blender/lib.py` (next to `item()`/`piece()`, ~line 181)
- Modify: `tools/qa.py:59` (overlap allow rule)
- Create: `tools/furncheck.py`

**Interfaces:**
- Produces: `lib.choices(spot: str, room: str, builders: list[Callable[[], None]], labels: list[str])`. Runs builder k inside a choice context: every `piece()`/`item()` inside gets `rec['spot']=spot`, `rec['opt']=k`; its object is named `opt_<spot>_<k>_<n>` instead of `mdl_<name>`; choices k>0 get `hide_viewport=False, hide_render=True`. Records `lib.CHOICES[spot] = {'room', 'labels', 'objects': [[names] per k]}`, written by villa.py to `build/choices.json` next to `build/items.json`.
- items.json records gain `spot` and `opt` (absent for normal items).

- [ ] **Step 1: Write `tools/furncheck.py`** reading `build/items.json` and `build/choices.json`; exits 1 and prints `FIT <spot> <k> <side> <metres>` when a choice's x/y footprint exceeds choice 0's by more than 0.05 m on a side, `COUNT <spot> <n>` when a spot has other than 3 choices, `FACES <spot> <k> <ratio>` when faces exceed 1.2x choice 0 (faces come from choices.json). Prints `furncheck ok <n> spots` otherwise.
- [ ] **Step 2: Run it on the current build** - `python tools/furncheck.py`. Expected: fails (no choices.json yet).
- [ ] **Step 3: Implement `lib.choices`**, and in `qa.py` skip pairs with the same `spot` but different `opt` (they share the spot on purpose); every choice is still checked against everything else.
- [ ] **Step 4: Wrap the 16 spots** in villa.py/rooms.py/film.py with `choices(key, room, [current_builder, current_builder, current_builder], ['Current', 'Alt A', 'Alt B'])` as placeholders (alternatives come in Tasks 2-4).
- [ ] **Step 5: Build and check** - `blender -b -P blender/villa.py -- --notrees`, then `python tools/qa.py`, `python tools/contact.py`, `python tools/furncheck.py`. Expected: `0 issues`, contacts unchanged (12), `furncheck ok 16 spots`.

### Task 2: Bed alternatives (4 spots x 2)

**Files:**
- Create: `blender/alts.py` (all alternative builders; same local-frame convention as film.py: wall at y=0, room toward -y)
- Modify: the 4 bed `choices(...)` calls

**Interfaces:**
- Produces: `bed_platform_walnut(w, L, lv, name)`, `bed_wingback_boucle(w, L, lv, name)`; each takes choice 0's width/length so footprints match.

- [ ] **Step 1: Model both beds** with the kit's materials and the same bedding quality as film.py (sheet creases, throws, cushions not sinking: `tools/contact.py` SINK at most 0.03 m). Styles must read clearly different from choice 0 and each other: low walnut platform on a recessed plinth; tall channel-tufted wingback on slim legs.
- [ ] **Step 2: Add preview shots** `Choice <spot> <k>` (camera = the room's existing preview shot) and render all 12 bed shots: `blender -b -P blender/villa.py -- --notrees --choice-preview bed`. `--choice-preview <group>` shows choice k instead of 0 for that group's spots, one render per k.
- [ ] **Step 3: Check** - qa, contact, furncheck as Task 1 Step 5. Expected: all pass.
- [ ] **Step 4: Send the user the bed sheet** (`sheet.py`, 3 choices side by side per room) and wait for approval or changes.

### Task 3: Sofa and lounge-chair alternatives (6 spots x 2)

Same shape as Task 2. Builders in `blender/alts.py`: `sofa_lowline_linen(w, d, lv, name)`, `sofa_rolled_arm_velvet(w, d, lv, name)` (corner/return variants take the same module arguments as `sofa_module`), `chair_cane_lounge(lv, name)`, `chair_barrel_boucle(lv, name)`. Sofas keep `seat()` spots so sit-on still works (check: `tools/shoot_seats.mjs` finds the same seat count). Preview, check, send sheet, wait.

### Task 4: Dining, nightstand and recliner alternatives (6 spots x 2)

Same shape. Builders: `dining_round_travertine(lv)` + `chair_wishbone(lv)`, `dining_oval_walnut(lv)` + `chair_upholstered_slim(lv)` (dining chairs tuck under the table: kind `under`); `nightstand_drum_oak(lv, name)`, `nightstand_floating_lacquer(lv, name)`; `recliner_slim_leather(lv, name)`, `recliner_sofa_pair(lv, name)` (same six positions). Preview, check, send sheet, wait.

### Task 5: Bake empty spots, light and export each choice

**Files:**
- Modify: `blender/bake.py` (hide `opt_*` in zone bakes; new `bake_choices()` after `bake_doors()`, line ~216)
- Modify: `tools/post.py` (meshopt for `choices/*.glb`, same as doors.glb)

**Interfaces:**
- Produces `web/assets/choices/<spot>_<k>.glb` (geometry in world position, per-vertex `_LDAY`/`_LNIGHT` like doors), `web/assets/choices/<spot>_<k>_day.png` / `_night.png` (shadow ratio, 8-bit grey, 1 = no shadow), `web/assets/choices/<spot>_<k>.jpg` thumbnail (256 px), and `web/assets/furniture.json`:
  `{"spots": [{"key", "room", "labels": [..3], "box": [x0,y0,x1,y1], "z": floor_height, "shadow": [x0,y0,x1,y1], "choices": [{"glb", "day", "night", "thumb", "items": [names]}]}]}` (plan metres, same axes as layout.json).

- [ ] **Step 1: Zone bakes hide every `opt_*`** so floors are baked empty.
- [ ] **Step 2: `bake_choices()`**: for each spot and k, show only that choice, bake per-vertex light per mood (same loop as `bake_doors`, without the door's even-tone step); shadow image = top-down orthographic diffuse render of the spot's floor box + 0.4 m margin with the choice / without it, ratio clamped 0..1, 4 cm per pixel; thumbnail = render from the room's preview camera cropped to the box. Choice 0 also gets its GLB (it is no longer in the zone mesh).
- [ ] **Step 3: Flags** `--choices-only` (skip zones) and honour `--quick` and `--web DIR`.
- [ ] **Step 4: Quick run into the scratch web copy** - `blender -b build/villa.blend -P blender/bake.py -- --quick --zones none --choices-only --web <scratch>/web/assets`, then `python tools/post.py`. Expected: 48 GLBs, 96 PNGs, 48 JPGs; every GLB at most 400 KB, every PNG at most 64 KB (`tools/furncheck.py --assets <dir>` checks sizes and that furniture.json lists every file).

### Task 6: Viewer swap, shadows and link

**Files:**
- Create: `web/js/furniture.js` (script tag in `web/index.html` after `doors.js`)
- Modify: `web/js/style.js:135-141` (encode/decode/syncHash) and its relay picks POST (line ~131)
- Create: `tools/furntest.mjs` (same harness as `tools/doortest.mjs` / `styletest.mjs`)

**Interfaces:**
- Consumes: `furniture.json` (Task 5); `V.patchSurface(material)`; the per-vertex light material setup doors.js uses for `doors.glb`; `V.mood`.
- Produces: `V.furn = { spots, pick(spot: string, k: number): Promise<void>, current(spot): number }`. Link entries are `f_<spot>.<k>` inside the existing `#style=` list (k=0 omitted); relay picks get the same keys.

- [ ] **Step 1: Write `tools/furntest.mjs`** with these assertions:
  - load `#style=f_master_bed.2,walls.<any valid>` → master bed shows choice 2, walls colour applied, `V.furn.current('master_bed') === 2`.
  - `V.furn.pick('dining', 1)` → link contains `f_dining.1`; reload → still choice 1.
  - Review Focus 1: `#style=f_master_bed.9,f_sofa_x.1,f_dining.1` → master bed 0, dining 1, no page error.
  - Review Focus 2: `pick('living_sofa',1)` then `pick('living_sofa',2)` without awaiting → exactly one piece in the spot, choice 2.
  - Review Focus 3: abort requests to `choices/bed2_bed_1.glb` → after `pick('bed2_bed',1)` choice 0 still shown, `current` is 0, no page error.
  - Review Focus 4: set sofa colour, `pick('living_sofa',1)` → new sofa's material uses the chosen colour.
  - Review Focus 5: switch to night → the spot's shadow uses `_night.png` and the piece the `_LNIGHT` attribute.
- [ ] **Step 2: Run** `node tools/furntest.mjs` - Expected: FAIL (no furniture.js).
- [ ] **Step 3: Implement furniture.js**: load choice 0 of every spot at start (part of first load; choices 1-2 fetched on first pick, cached); shadow = one floor quad per spot, `MultiplyBlending`, texture swapped per mood; tapping a piece opens the style panel on a "Piece" row with 3 thumbnails; headset: look-and-press opens the same swatch ring style.js uses, with thumbnails; last pick wins (ignore a load that finishes after a newer pick).
- [ ] **Step 4: Run** `node tools/furntest.mjs`, then `node tools/doortest.mjs`, `node tools/styletest.mjs`, `node tools/vrstyletest.mjs`. Expected: all PASS.

### Task 7: Admin can hide a choice per client

**Files:** `relay/admin.js`, `web/admin.html`, `tools/admintest.mjs`

- [ ] **Step 1: Extend `tools/admintest.mjs`**: hide `master_bed` choice 2 for a set; `GET /api/sets/<code>` returns `"hide": ["master_bed.2"]`; the tour with that set shows 2 thumbnails for the master bed and ignores `f_master_bed.2` in a link.
- [ ] **Step 2: Run it** - Expected: FAIL.
- [ ] **Step 3: Implement**: a "Furniture" tab on the admin board listing spots from `furniture.json` with a show/hide toggle per choice (thumbnails), stored in the set as `hide`; furniture.js filters by it.
- [ ] **Step 4: Run** `node tools/admintest.mjs` and `node tools/furntest.mjs`. Expected: PASS.

### Task 8: Full check, then the bake (user go-ahead)

- [ ] **Step 1:** `blender -b -P blender/villa.py` (with trees), `python tools/qa.py`, `python tools/contact.py`, `python tools/furncheck.py`, `zfight.py -- --fix` x3, `navgrid.py`. Expected: 0 issues, 1 walk group with all 19 spots, `furncheck ok 16 spots`, phone budget printed within limits.
- [ ] **Step 2:** Send the user the exterior and room previews plus the three choice sheets; ask for the bake go-ahead. Stop until they say yes.
- [ ] **Step 3 (after yes):** `bake.py -- --spp 512` (background), `tools/post.py`, `tools/hq.py`, then `node tools/furntest.mjs`, `doortest`, `styletest`, `walktest`, `tourtest`, `voicetest` on the served tour (`python tools/serve.py`). Expected: all PASS; send the user a short screen capture of swapping a bed.

Skipped: voice phrases ("show me other beds"); add when buyers ask for it.
