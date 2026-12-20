# Furniture choices: design

## Why
Buyers walking the tour pick the furniture they would get, piece by piece, the same way they already pick colours.
They share the link with the builder; the link is the order.

## Goals
- About 15 spots, 3 choices each (today's piece + 2 look-alike alternatives in clearly different styles).
- Spots: the beds in all 4 bedrooms; the sofas in the living room, drawing hall and family lounge; the dining table and chairs;
  the lounge chairs; the nightstands; the theatre recliners. Final list = the `furn` items in `build/items.json` under those names.
- Works on laptop, phone and headset, like the colour picker. Choices are kept in the link and, for a presentation set,
  posted to the relay exactly as colour picks are.
- Shadows stay correct whatever is picked.

## Non-goals
- Built-in wardrobes, kitchen, bathrooms, small decor: not swappable.
- Prices, product names from suppliers, checkout: none (look-alikes, no supplier).
- Whole-room themes.

## Anti-goals (a failure even if it works)
- A piece that blocks a walkway or door, floats, sinks or intersects (same rules as all furniture: about 0.8 m walkways).
- A ghost shadow of a piece that is no longer there.
- A slower first load: alternatives must not be in the first download.
- Clutter: no new pieces where there are none today.

## Constraints
- Lighting is baked per zone; `mdl_*` objects carry per-vertex light (`_LDAY`/`_LNIGHT`), which a swapped piece must also carry.
- Phone budget about 550-650k faces with trees; only one choice per spot is ever shown, so it does not grow.
- Colour picks (`web/js/style.js`, `#style=` link, relay `/api/sets/<code>/picks`, admin catalogue) must keep working,
  including recolouring the sofa a buyer picked.
- GPU-only Blender, one heavy job at a time; previews to the user before any bake.

## Approaches considered
- A. Swap the piece, keep today's baked shadow. Cheapest, but every alternative must have the same bulk, which defeats real choice.
- **B. Each piece brings its own shadow (picked).** Bake the floors with the swappable pieces removed; every choice, today's
  included, gets its own soft shadow image from the same lighting, moved with the piece.
- C. Bake every combination. Perfect light, but the downloads explode; breaks the fast-load rule.

The user handed the how to me; B is my call, because only B lets alternatives look really different.

## Decided
- Look-alikes modelled by me in Blender (the existing kit, same quality bar and material set).
- Each alternative fits its spot's footprint (same or smaller, walkways checked by `tools/qa.py`).
- Choices travel in the link alongside colours (one link holds both); presentation sets on the relay get them too.
- Done before the next full bake, so the new house is baked once with the spots empty.

## My calls (correct me)
- Link format: extend the existing `#style=` payload with a furniture section rather than a second hash key.
- Each choice ships as its own small GLB (mesh + per-vertex day/night light) plus a shadow PNG, loaded on first pick, cached after.
- Shadow images: rendered in Blender as shadow-only catchers over the empty floor, day and night, multiplied over the floor in the viewer.
- Picker: the colour panel gets a "Piece" row for the tapped item; in a headset the same look-and-press swatch ring shows 3 thumbnails.
- Choices are fixed per spot in a file I generate (`web/assets/furniture.json`); the admin board can hide a choice per client
  but not add new 3D pieces.
- Matching pieces change together: all dining chairs, both nightstands in a room, all six recliners, a lounge chair pair.
- Voice guide learns "show me other beds" style phrases only if cheap; otherwise skipped.

## Left to the builder
- Exact alternative designs per spot (previews go to the user for approval before the bake).
- How the shadow image is blended at the floor-wall join.
- Thumbnails for the picker (rendered from Blender).
