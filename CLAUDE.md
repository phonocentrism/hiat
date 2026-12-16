# HIAT

Art game in Unreal Engine 5.9: a huge Victorian bedroom, 12-hour loop (18:00 -> 06:00), slow melancholic gameplay, psychedelic narrative. Main reference: Deracine.

## Project
- This folder (D:\Projects\BED\FUCK\MyProject_59) is the working project. Sibling MyProject* and _RESCUE_BACKUP* folders are backups or older copies: never modify them.
- No git. .uasset/.umap are binary: never edit them as files; change them through the Unreal editor (Python or editor tooling). Before any bulk or destructive change, confirm a fresh backup exists and ask.
- Visual brain: Miro board "Hiat" https://miro.com/app/board/uXjVEN3BdzQ=/

## State as of 17 Nov 2026 (re-verify before relying on it)
- FirstPersonMap, 725 external actor files; 13 Nov rescue report listed 148 missing asset paths.
- Missing hero assets: washstand, cheval mirror, wardrobe, floor table + cushions, teak screen, cassone, door case + portiere, lace curtain set, gallery + lattice, custom material functions.

## Direction
- American Aesthetic luxury shell (Herter Brothers, Lockwood de Forest) + British Aesthetic / Arts and Crafts detail; displaced collector's objects read post-colonially.
- Hero bed: Victorian half-tester, Art Nouveau (Galle, Aube et Crepuscule), drapes + lace sheers + lace valance. Lace as alpha-masked cloth.
- Oriental oval floor table for 7 at room centre, 2.6 x 1.5 m, H 0.35 m.

## Room
- 10 x 9.8 m, ceiling 4.25 m (5.5 m proposed, undecided). Fireplace N, door E, bay + window seat SW, bed S, washstand + cheval SE, wardrobe/bookcase/piano N, teak screen W, cassone at bed foot, chess by the bay.
- Entry axis: door -> floor table -> teak screen; bed revealed on the left. Keep door -> bay godray diagonal clear.
- Wall: skirting 0.25, dado to 1.1, filling to 3.2, picture rail, frieze to 4.25, cornice.

## Rules
- One patterned plane per view. One warm light source leads per hour. Palette crossfades <= 0.5 Hz, flash test, reduce-flashing toggle.
- Hall state streams as a level instance; change walls or furniture scale, never both at once.
- V&A images are reference only. Nothing on the Miro board is cleared as an in-game texture.

## Phases
P0 recover level, fix refs, enable Substrate, backup -> P1 blockout with data layers -> P2 hero furniture -> P3 materials -> P4 12-hour loop + accessibility -> P5 dressing and narrative.
