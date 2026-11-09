# Formula Uma intro | Diagonal logo dive

This is the opening element of the planned intro. The shot starts on the FU emblem against black. The outgoing assembly opens to reveal whatever shot is placed under the transparent render.

## V12 downloads

- [Preview MP4](formula_uma_logo_dive_v12_preview.mp4) with a placeholder Starting Grid shot.
- [Blender scene](formula_uma_logo_dive.blend) and [complete source ZIP](formula_uma_logo_dive_v12_source.zip).
- [Transparent ProRes 4444 master](../../releases/tag/v12) on the V12 release.
- [Render verification](verification.json) and [frame sequence](final_phases.png).

Related production archives include the [broadcast stinger](https://github.com/UfMiguel/formula-uma-stinger) and [branding and pre-stream loops](https://github.com/UfMiguel/formula-uma-branding-prestream).

## Reference timing

A closer sample of the first three seconds of the China Starting Grid reference shows the enlarged emblem and horizontal opening overlapping around 2.3 seconds. The opening is narrow at first, with the remaining red surfaces receding toward the top and bottom of frame.

## Blender scene

The approved FU vectors are extruded and beveled. The separation plane follows the slanted gap between the letters, rising 65 units for every 35 across. The two assemblies move away from that plane during the reveal. Shared texture coordinates keep the backlight continuous while the halves are closed. The material on the exposed backing edge darkens away from the seam.

Depth of field follows the camera toward the logo. During the push, directional zoom blur samples smaller projections toward the lens center. Its reach follows the camera's change in perspective over the preceding 135 milliseconds. At full speed, the trail dominates the leading image and stretches the FU silhouette. It fades before the diagonal opening. A light Gaussian pass begins during the close-up at approximately 1.70 s. The reveal blur uses three times the V11 radius. The last part of the split accelerates so the incoming shot clears sooner, while the shot remains 2.5 seconds.

The moving backlight has a broader red falloff around the emblem. Its strength rises during the dive and hands off to the burgundy lacquer at the color cue.

The FU lacquer uses the supplied deep red swatch as its color target. A warm light travels across the outline during the hold. During the dive, a translucent copy of the actual F/U meshes moves forward, with brighter horizontal slices that soften as it approaches the camera. The backing begins changing from the light field to the burgundy lacquer at frame 110 (1.817 s) and reaches it at frame 115 (1.900 s). The U-side assembly starts opening at that cue. The F side follows four frames later. A narrow highlight develops along the exposed bevel as the two sides move.

The 42 mm camera translates on one axis. Its X and Y positions and orientation are constant. Its centerline passes through the gap between the F and U. The red spill is derived from the distance to the actual logo outlines. The faces use a broad soft key, a restrained fill, and separate red bevel material.

- 0.00–1.04 s — Emblem hold with a small forward drift.
- 1.04–1.90 s — Forward dive along the same axis.
- About 1.92–2.17 s — The diagonal seam opens.
- The remainder is transparent for the next intro shot.

## Deliverables and rebuilding

The MOV is ProRes 4444 with alpha, 1920×1080, 60 FPS, 2.5 seconds, silent. Place it over the next intro shot in an editor that supports ProRes alpha. The MP4 preview uses an illustrative Starting Grid card underneath.

The Blend file packs the two lighting textures. For a rebuild in Blender 4.5 LTS with Eevee, render the 150 RGBA PNG frames, then run the exporter with Python, Pillow and FFmpeg.

    blender -b --factory-startup --python build_scene.py
    blender -b --factory-startup formula_uma_logo_dive.blend -a
    python export.py --ffmpeg path/to/ffmpeg.exe






