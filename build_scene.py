"""Build the Formula Uma logo dive and reveal. Run with Blender's Python."""
import json
import bmesh
import re
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Formula Uma | Logo Dive"
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 24
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = 60
scene.frame_start, scene.frame_end = 1, 150
scene.render.film_transparent = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = .48
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = "//frames/"
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Black studio")
scene.world.use_nodes = True
background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
background.inputs["Color"].default_value = (.20, .16, .16, 1)
background.inputs["Strength"].default_value = .07

def principled(name, color, metallic, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat

def emission(name, color, strength=1):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.new("ShaderNodeEmission")
    shader.inputs[0].default_value = (*color, 1)
    shader.inputs[1].default_value = strength
    output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    mat.node_tree.links.new(shader.outputs[0], output.inputs["Surface"])
    return mat

def polygon(name, coords, material, parent=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(coords, [], [tuple(range(len(coords)))])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(material)
    return obj

def empty(name):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    return obj

def retime(frame):
    return 1 + (frame - 1) * (5 / 6)


def loc_keys(obj, keys):
    for frame, xyz in keys:
        obj.location = xyz
        obj.keyframe_insert("location", frame=retime(frame))

def sample_path(path):
    """Sample the absolute SVG commands used by the approved emblem."""
    tokens = iter(re.findall(r"[MHLCZ]|-?\d+(?:\.\d+)?", path))
    points = []
    for command in tokens:
        if command in ("M", "L"):
            points.append(Vector((float(next(tokens)), float(next(tokens)))))
        elif command == "H":
            points.append(Vector((float(next(tokens)), points[-1].y)))
        elif command == "C":
            a = points[-1]
            b, c, d = [Vector((float(next(tokens)), float(next(tokens)))) for _ in range(3)]
            for step in range(1, 25):
                t = step / 24
                u = 1 - t
                points.append(u**3 * a + 3*u*u*t*b + 3*u*t*t*c + t**3*d)
        elif command == "Z":
            break
        else:
            raise ValueError(f"Unsupported path token {command}")
    if (points[0] - points[-1]).length < .0001:
        points.pop()
    return points


# Center of the open corridor at SVG y=451, between the facing F/U edges.
SEAM = (482.5 - 451) * .01
AXIS_X = .079
# The F's inner edge rises 65 SVG units for every 35 across.
SEAM_SLOPE = 35 / 65
SEAM_POINT = Vector((AXIS_X, SEAM, 0))
SEAM_NORMAL = Vector((1, -SEAM_SLOPE, 0)).normalized()
SEAM_TANGENT = Vector((SEAM_SLOPE, 1, 0)).normalized()
STAGE_Z = -.74
bounds = (11, 6.8)
halves = {sign: empty(f"Logo assembly | {name}") for sign, name in ((1,"U side"),(-1,"F side"))}

# Scene-linear lacquer calibrated against the supplied sRGB swatch (#510506).
lacquer_emission = (.0085, .0011, .0024)
ruby = principled("FU | swatch red lacquer", (.073, .0043, .010), .50, .36)
ruby_shader = next(n for n in ruby.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
ruby_shader.inputs["Emission Color"].default_value = (*lacquer_emission, 1)
ruby_shader.inputs["Emission Strength"].default_value = 1
rim = principled("FU | red polished bevel", (.28, .009, .013), .62, .25)
rim_shader = next(n for n in rim.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
rim_shader.inputs["Emission Color"].default_value = (.075, .001, .003, 1)
rim_shader.inputs["Emission Strength"].default_value = 1

vectors = json.loads((ROOT / "vector_paths.json").read_text(encoding="utf-8"))
u = vectors["U"]
u_body = u[:u.index("H1262")] + "H1262 L1249.35 437 H1279.35 L1292 414 " + u[u.index("H1320"):u.index(" Z M1262")+2]
paths = {
    "F": vectors["F"],
    "U": u_body,
    "Checker left": "M1246 389 L1258.65 366 H1288.65 L1276 389 Z",
    "Checker center": "M1262 414 L1275.75 389 H1305.75 L1292 414 Z",
    "Checker right": "M1305.75 389 L1318.4 366 H1348.4 L1335.75 389 Z",
}

def split_solid(mesh, label):
    """Bisect the same extruded mesh into two matched pieces and cap the cut."""
    for sign in halves:
        part = bmesh.new()
        part.from_mesh(mesh)
        bmesh.ops.remove_doubles(part, verts=list(part.verts), dist=1e-5)
        bmesh.ops.bisect_plane(
            part,
            geom=list(part.verts) + list(part.edges) + list(part.faces),
            dist=1e-6, plane_co=SEAM_POINT, plane_no=SEAM_NORMAL,
            clear_inner=sign == 1, clear_outer=sign == -1,
        )
        if part.faces:
            cut_edges = [edge for edge in part.edges if edge.is_boundary and
                         all(abs((v.co - SEAM_POINT).dot(SEAM_NORMAL)) < 1e-5 for v in edge.verts)]
            if cut_edges:
                caps = bmesh.ops.holes_fill(part, edges=cut_edges, sides=0)["faces"]
                for face in caps:
                    face.material_index = 1
                    face.smooth = False
            bmesh.ops.recalc_face_normals(part, faces=list(part.faces))
            suffix = "U side" if sign == 1 else "F side"
            result = bpy.data.meshes.new(f"{label} | {suffix}")
            for material in (ruby, rim):
                result.materials.append(material)
            part.to_mesh(result)
            result.update()
            obj = bpy.data.objects.new(f"FU {label} | {suffix}", result)
            scene.collection.objects.link(obj)
            obj.parent = halves[sign]
        part.free()

outlines = []
for label, path in paths.items():
    points = sample_path(path)
    if label.startswith("Checker"):
        center = sum(points, Vector((0, 0))) / len(points)
        points = [center + (p - center) * .95 for p in points]
    xy = [((p.x - 974.7) * .01, (482.5 - p.y) * .01) for p in points]
    outlines.append(xy)
    curve = bpy.data.curves.new("Outline | " + label, "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = .165
    curve.bevel_depth = .021 if label in ("F", "U") else .009
    curve.bevel_resolution = 4
    spline = curve.splines.new("POLY")
    spline.points.add(len(xy)-1)
    for point, (x, y) in zip(spline.points, reversed(xy)):
        point.co = (x, y, 0, 1)
    spline.use_cyclic_u = True
    obj = bpy.data.objects.new("Construction outline | " + label, curve)
    scene.collection.objects.link(obj)
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for face in mesh.polygons:
        face.material_index = int(abs(face.normal.z) < .996)
        face.use_smooth = abs(face.normal.z) < .996
    split_solid(mesh, label)
    bpy.data.meshes.remove(mesh)
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(curve)

# Distance to the actual outlines keeps the halo close to the edges. The
# image is mapped across the two halves in shared, pre-split coordinates.
width, height = 1280, 792
x, y = np.meshgrid(
    np.linspace(-bounds[0], bounds[0], width, dtype=np.float32),
    np.linspace(-bounds[1], bounds[1], height, dtype=np.float32),
)
distance2 = np.full(x.shape, 1e4, dtype=np.float32)
for contour in outlines:
    for a, b in zip(contour, contour[1:] + contour[:1]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        length2 = dx*dx + dy*dy
        if length2 < 1e-10:
            continue
        rx, ry = x-a[0], y-a[1]
        t = np.clip((rx*dx + ry*dy)/length2, 0, 1)
        np.minimum(distance2, (rx-t*dx)**2 + (ry-t*dy)**2, out=distance2)
spill = .50*np.exp(-distance2/(2*.27**2)) + .15*np.exp(-distance2/(2*.72**2))
hotspot = np.exp(-.5*(((x-2.48)/.55)**2+((y-.44)/.31)**2))
# The corridor is continuously backlit as it enlarges during the dive.
corridor = np.exp(-.5*(((x-AXIS_X)/.43)**2+((y-SEAM)/.34)**2))
pixels = np.empty((height, width, 4), dtype=np.float32)
pixels[:, :, 0] = .003 + .90*spill + .07*hotspot + .20*corridor
pixels[:, :, 1] = .0014 + .010*spill + .015*hotspot + .003*corridor
pixels[:, :, 2] = .0020 + .017*spill + .003*hotspot + .006*corridor
pixels[:, :, 3] = 1
image = bpy.data.images.new("Packed | red halo from FU outlines", width=width, height=height, float_buffer=True)
image.colorspace_settings.name = "Non-Color"
image.pixels.foreach_set(pixels.ravel())
image.pack()
stage = emission("Assembly | continuous red backing", (0,0,0))
stage_nodes = stage.node_tree.nodes
stage_links = stage.node_tree.links
tex = stage_nodes.new("ShaderNodeTexImage")
tex.image = image
tex.extension = "EXTEND"
uv = stage_nodes.new("ShaderNodeTexCoord")
stage_links.new(uv.outputs["UV"], tex.inputs["Vector"])

# Light the exposed seam on the same plate surface. The hot edge falls off
# into the dark lacquer as each half clears the view.
along_seam = (x-AXIS_X)*SEAM_TANGENT.x + (y-SEAM)*SEAM_TANGENT.y
from_seam = (x-AXIS_X)*SEAM_NORMAL.x + (y-SEAM)*SEAM_NORMAL.y
seam_falloff = .037 + .018 * np.sin(5.8*along_seam + .85)**2
seam_light = np.exp(-(from_seam/seam_falloff)**2)
seam_base = (1.10*lacquer_emission[0], *lacquer_emission[1:])
pixels[:, :, 0] = seam_base[0] + .15*seam_light + .0015*corridor
pixels[:, :, 1] = lacquer_emission[1] + .005*seam_light
pixels[:, :, 2] = lacquer_emission[2] + .008*seam_light
edge_image = bpy.data.images.new("Packed | exposed seam light", width=width, height=height, float_buffer=True)
edge_image.colorspace_settings.name = "Non-Color"
edge_image.pixels.foreach_set(pixels.ravel())
edge_image.pack()
edge_tex = stage_nodes.new("ShaderNodeTexImage")
edge_tex.image = edge_image
edge_tex.extension = "EXTEND"
stage_links.new(uv.outputs["UV"], edge_tex.inputs["Vector"])
halo_shader = next(n for n in stage_nodes if n.type == "EMISSION")
# A moving pool rides on the existing outline light. Multiplying by the
# original light field prevents the warm hotspot spilling into black.
light_coords = stage_nodes.new("ShaderNodeVectorMath")
light_coords.operation = "MULTIPLY"
light_coords.inputs[1].default_value = (22/1.03, 13.6/.66, 0)
stage_links.new(uv.outputs["UV"], light_coords.inputs[0])
light_distance = stage_nodes.new("ShaderNodeVectorMath")
light_distance.label = "Moving warm backlight"
light_distance.operation = "DISTANCE"
stage_links.new(light_coords.outputs["Vector"], light_distance.inputs[0])
for frame, px, py in [(1,2.65,.48),(20,1.68,.04),(40,-.35,-.37),
                      (61,-2.10,-.63),(82,-.95,-.38),(107,1.62,.14)]:
    light_distance.inputs[1].default_value = ((px+11)/1.03,(py+6.8)/.66,0)
    light_distance.inputs[1].keyframe_insert("default_value", frame=frame)
falloff = stage_nodes.new("ShaderNodeMapRange")
falloff.interpolation_type = "SMOOTHERSTEP"
falloff.inputs["From Max"].default_value = 2.35
falloff.inputs["To Min"].default_value = 1
falloff.inputs["To Max"].default_value = 0
stage_links.new(light_distance.outputs["Value"], falloff.inputs["Value"])
warm_spill = stage_nodes.new("ShaderNodeMixRGB")
warm_spill.blend_type = "MULTIPLY"
warm_spill.inputs[0].default_value = 1
warm_spill.inputs[2].default_value = (1.18, .155, .026, 1)
light_mask = stage_nodes.new("ShaderNodeSeparateXYZ")
stage_links.new(tex.outputs["Color"], light_mask.inputs[0])
stage_links.new(light_mask.outputs["X"], warm_spill.inputs[1])
moving_halo = stage_nodes.new("ShaderNodeMixRGB")
moving_halo.blend_type = "ADD"
stage_links.new(falloff.outputs[0], moving_halo.inputs[0])
stage_links.new(tex.outputs["Color"], moving_halo.inputs[1])
stage_links.new(warm_spill.outputs[0], moving_halo.inputs[2])
stage_links.new(moving_halo.outputs[0], halo_shader.inputs[0])
for frame, strength in [(1,1),(64,1),(87,1.09),(106,1.27),(115,1.22)]:
    halo_shader.inputs["Strength"].default_value = strength
    halo_shader.inputs["Strength"].keyframe_insert("default_value", frame=frame)
lacquer = next(n for n in stage_nodes if n.type == "BSDF_PRINCIPLED")
lacquer.label = "FU lacquer | backing exposure compensation"
for name in ("Metallic", "Roughness", "Emission Strength"):
    lacquer.inputs[name].default_value = ruby_shader.inputs[name].default_value
# The backing catches more of the strip lights in the close-up.
base_color = ruby_shader.inputs["Base Color"].default_value
lacquer.inputs["Base Color"].default_value = (*(channel*.72 for channel in base_color[:3]), 1)
edge_glow = stage_nodes.new("ShaderNodeMixRGB")
edge_glow.label = "Edge catches red light as it opens"
edge_glow.inputs[1].default_value = (*seam_base, 1)
stage_links.new(edge_tex.outputs["Color"], edge_glow.inputs[2])
stage_links.new(edge_glow.outputs[0], lacquer.inputs["Emission Color"])
for frame, weight in [(1,0),(115,0),(122,.72)]:
    edge_glow.inputs[0].default_value = weight
    edge_glow.inputs[0].keyframe_insert("default_value", frame=frame)
mix = stage_nodes.new("ShaderNodeMixShader")
stage_links.new(halo_shader.outputs[0], mix.inputs[1])
stage_links.new(lacquer.outputs[0], mix.inputs[2])
stage_output = next(n for n in stage_nodes if n.type == "OUTPUT_MATERIAL")
stage_links.new(mix.outputs[0], stage_output.inputs["Surface"])
for frame, weight in [(1,0),(110,0),(115,1)]:
    mix.inputs[0].default_value = weight
    mix.inputs[0].keyframe_insert("default_value", frame=frame)

for sign, group in halves.items():
    bx, by = bounds
    cut_bottom = (AXIS_X + SEAM_SLOPE*(-by-SEAM), -by, STAGE_Z)
    cut_top = (AXIS_X + SEAM_SLOPE*(by-SEAM), by, STAGE_Z)
    if sign == 1:
        corners = [cut_bottom, (bx,-by,STAGE_Z), (bx,by,STAGE_Z), cut_top]
    else:
        corners = [(-bx,-by,STAGE_Z), cut_bottom, cut_top, (-bx,by,STAGE_Z)]
    plate = polygon(
        "Backing | matched diagonal half", corners, stage, group,
    )
    layer = plate.data.uv_layers.new()
    for loop in plate.data.loops:
        px, py, _ = plate.data.vertices[loop.vertex_index].co
        layer.data[loop.index].uv = ((px+bx)/(2*bx),(py+by)/(2*by))
    # The exposed rim is the edge of the same backing plate.
    polygon(
        "Backing | exposed inner edge",
        [cut_bottom, cut_top, (*cut_top[:2],STAGE_Z-.065), (*cut_bottom[:2],STAGE_Z-.065)],
        rim, group,
    )
    # The U side leads. The F side opens four frames later and catches up.
    opening = ([(115,0),(121,.057),(126,.145),(131,.33)]
               if sign == 1 else [(119,0),(123,.040),(128,.155),(132,.34)])
    for frame, distance in [(1,0), *opening, (150,1.2)]:
        group.location = SEAM_NORMAL * (sign * distance)
        group.keyframe_insert("location", frame=frame)

def strip(name, xyz, color, power, size):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "RECTANGLE"
    light.size, light.size_y = size
    light.energy = power
    light.color = color
    light.use_shadow = False
    obj = bpy.data.objects.new(name, light)
    scene.collection.objects.link(obj)
    obj.location = xyz
    obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()

strip("Key | broad red strip", (0,3.3,4.8), (1,.12,.13), 475, (8,1.8))
strip("Fill | broad lower strip", (0,-3.6,3.3), (1,.33,.31), 135, (8,1.3))
strip("Edge | red top", (.0,1.75,.28), (1,.024,.02), 53, (7.2,.18))

camera_data = bpy.data.cameras.new("42 mm | fixed heading")
camera_data.lens = 42
camera_data.clip_start = .008
camera_data.dof.use_dof = True
camera_data.dof.aperture_fstop = 14
camera = bpy.data.objects.new("Camera | straight through FU gap", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
# A default camera looks down -Z with +Y up. Both transverse axes remain fixed.
camera_keys = [
    (1,19.8),(62,19.4),(76,18.9),(104,13.1),(122,5.9),(133,1.12),
    (140,.30),(147,-.26),(160,-.53),(180,-.57),
]
loc_keys(camera, [(frame,(AXIS_X,SEAM,z)) for frame,z in camera_keys])
for frame, z in camera_keys:
    # Track the front face until the camera reaches the gap, then let the
    # moving surfaces drift gently out of focus through the opening.
    camera_data.dof.focus_distance = max(.48, z-.18)
    camera_data.dof.keyframe_insert("focus_distance", frame=retime(frame))
echo = empty("FU | advancing optical echo")
echo_material = principled("FU | translucent echo", (.075,.003,.005), .1, .47)
echo_nodes = echo_material.node_tree.nodes
echo_links = echo_material.node_tree.links
echo_shader = next(n for n in echo_nodes if n.type == "BSDF_PRINCIPLED")
echo_shader.inputs["Emission Color"].default_value = (.22,.009,.014,1)
echo_shader.inputs["Emission Strength"].default_value = .85
echo_coords = echo_nodes.new("ShaderNodeTexCoord")
echo_coords.object = echo
echo_axis = echo_nodes.new("ShaderNodeSeparateXYZ")
echo_links.new(echo_coords.outputs["Object"], echo_axis.inputs[0])
normalize_y = echo_nodes.new("ShaderNodeMapRange")
normalize_y.inputs["From Min"].default_value = -1.2
normalize_y.inputs["From Max"].default_value = 1.2
echo_links.new(echo_axis.outputs["Y"], normalize_y.inputs["Value"])
slice_mask = echo_nodes.new("ShaderNodeValToRGB")
slice_mask.color_ramp.interpolation = "EASE"
slice_mask.color_ramp.elements[0].color = (.17,.17,.17,1)
slice_mask.color_ramp.elements[1].color = (.17,.17,.17,1)
for at, level in [(.28,.17),(.34,.80),(.38,.80),(.45,.17),(.58,.17),(.64,1),(.67,1),(.75,.17)]:
    slice_mask.color_ramp.elements.new(at).color = (level,level,level,1)
echo_links.new(normalize_y.outputs[0], slice_mask.inputs[0])
echo_amount = echo_nodes.new("ShaderNodeMath")
echo_amount.operation = "MULTIPLY"
echo_links.new(slice_mask.outputs[0], echo_amount.inputs[0])
echo_links.new(echo_amount.outputs[0], echo_shader.inputs["Alpha"])
for frame, depth, scale, opacity in [
    (93,.02,1,0),(98,.18,1.018,.18),(104,.42,1.045,.47),
    (110,.74,1.075,.27),(115,1.04,1.105,0),
]:
    echo.location = (-.020*(scale-1)*10, .008, depth)
    echo.scale = (scale*1.018,scale,1)
    echo.keyframe_insert("location", frame=frame)
    echo.keyframe_insert("scale", frame=frame)
    echo_amount.inputs[1].default_value = opacity
    echo_amount.inputs[1].keyframe_insert("default_value", frame=frame)
for group in halves.values():
    for source in group.children:
        if not source.name.startswith("FU "):
            continue
        ghost = bpy.data.objects.new("Echo | " + source.name, source.data)
        scene.collection.objects.link(ghost)
        ghost.parent = echo
        for slot in ghost.material_slots:
            slot.link = "OBJECT"
            slot.material = echo_material
        for frame, hidden in [(1,True),(93,False),(116,True)]:
            ghost.hide_render = hidden
            ghost.keyframe_insert("hide_render", frame=frame)

for frame, name in [(1,"Emblem"),(64,"Straight push"),(98,"Echo"),(110,"Color changes"),
                    (115,"Burgundy | U leads"),(119,"F follows"),(135,"Next shot clear")]:
    scene.timeline_markers.new(name, frame=frame)

# Soften the moving RGB and alpha together in the premultiplied render.
scene.use_nodes = True
compositor = scene.node_tree
layers = next(n for n in compositor.nodes if n.type == "R_LAYERS")
output = next(n for n in compositor.nodes if n.type == "COMPOSITE")
blur = compositor.nodes.new("CompositorNodeBlur")
blur.name = "Reveal | feathered diagonal"
blur.filter_type = "GAUSS"
trail = compositor.nodes.new("CompositorNodeDBlur")
trail.name = "Camera push | rearward zoom trail"
trail.inputs["Samples"].default_value = 7
trail.inputs["Center"].default_value = (.5, .5)
compositor.links.new(layers.outputs["Image"], trail.inputs["Image"])
trail_mix = compositor.nodes.new("CompositorNodeMixRGB")
trail_mix.label = "Retain the leading FU edges"
compositor.links.new(layers.outputs["Image"], trail_mix.inputs[1])
compositor.links.new(trail.outputs["Image"], trail_mix.inputs[2])
compositor.links.new(trail_mix.outputs[0], blur.inputs["Image"])
compositor.links.new(blur.outputs["Image"], output.inputs["Image"])
for frame, radius in [(1,0),(95,0),(103,12),(109,14),(113,16),(117,156),(125,204),(133,168),(141,0)]:
    blur.inputs["Size"].default_value = (radius, radius)
    blur.inputs["Size"].keyframe_insert("default_value", frame=frame)

# Earlier poses project a smaller mark around the camera's vanishing point.
# Use the distance traveled in the last 135 ms to drive the stretched trail.
for frame in range(63,116):
    earlier = frame - 8.1
    whole = int(earlier)
    scene.frame_set(whole, subframe=earlier-whole)
    previous_depth = camera.location.z - .18
    scene.frame_set(frame)
    current_depth = camera.location.z - .18
    ramp = min(1, (frame-63)/12, (115-frame)/6)
    shrink = min(.40, max(0, 1-current_depth/previous_depth)) * ramp
    trail.inputs["Scale"].default_value = 1 - shrink
    trail.inputs["Scale"].keyframe_insert("default_value", frame=frame)
    trail_mix.inputs[0].default_value = .86 * ramp
    trail_mix.inputs[0].keyframe_insert("default_value", frame=frame)

scene.frame_set(38)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "formula_uma_logo_dive.blend"))





