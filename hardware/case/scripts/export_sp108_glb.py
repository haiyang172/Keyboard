"""
Export SP108 Full Colored Multi-Part Assembly as Binary glTF 2.0 (.glb)
for live inspection in Antigravity's CAD Viewport Side Panel!
Includes:
  - Top_Case (off-white matte enclosure)
  - Bottom_Case (6-deg charcoal wedge with centered USB-C + mode switch + battery bay)
  - Plate_FR4 (gold/brass-tinted 1.5 mm Gasket plate)
  - PCB_Ref (matte dark green PCB)
  - Knob_Aluminum (Ø19.5 mm knurled cylinder knob at far top-left X=17.15 mm)
  - OLED_Screen (0.91" black glass + glowing cyan screen next to Esc at X=55.25 mm)
  - Keycaps_Main / Keycaps_Yellow_Mods / Keycaps_Cyan_JIS (all 108 tapered keycaps matching reference image!)
"""
import json
import math
import os
import struct

from generate_3d_models import (
    KNOB_CX, KNOB_CY, Mesh3D, OLED_CX, OLED_CY, U,
    build_bottom_case_mesh, build_pcb_mesh, build_plate_mesh, build_switch_slider_mesh, build_top_case_mesh,
    parse_switches, poly_circle, poly_rect, to_world,
)


def add_tapered_box(mesh, x0, y0, x1, y1, z0, z1, inset_top=1.6):
    """Add a sculpted/tapered keycap frustum in local (x, y, z') coordinates."""
    b0, b1, b2, b3 = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
    t0 = (x0 + inset_top, y0 + inset_top * 1.25, z1)
    t1 = (x1 - inset_top, y0 + inset_top * 1.25, z1)
    t2 = (x1 - inset_top, y1 - inset_top * 0.75, z1)
    t3 = (x0 + inset_top, y1 - inset_top * 0.75, z1)
    # Bottom (-Z) & Top (+Z)
    mesh.tris.extend([(b0, b2, b1), (b0, b3, b2), (t0, t1, t2), (t0, t2, t3)])
    # 4 sloped sides
    for p0, p1, q1, q0 in ((b0, b1, t1, t0), (b1, b2, t2, t1), (b2, b3, t3, t2), (b3, b0, t0, t3)):
        mesh.tris.append((p0, p1, q1))
        mesh.tris.append((p0, q1, q0))


def build_knob_and_oled_meshes():
    knob = Mesh3D()
    c_poly = poly_circle(KNOB_CX, KNOB_CY, 9.75, segs=40)
    zc = lambda v: (lambda x, y: v)
    knob.add_cap(c_poly, [], zc(1.50), facing_up=False)
    knob.add_cap(c_poly, [], zc(12.50), facing_up=True)
    knob.add_wall(c_poly, zc(1.50), zc(12.50), outward_ccw=True)

    oled_glass = Mesh3D()
    g_poly = poly_rect(OLED_CX - 15.8, OLED_CY - 6.3, OLED_CX + 15.8, OLED_CY + 6.3, r=1.4)
    oled_glass.add_cap(g_poly, [], zc(5.05), facing_up=False)
    oled_glass.add_cap(g_poly, [], zc(6.45), facing_up=True)
    oled_glass.add_wall(g_poly, zc(5.05), zc(6.45), outward_ccw=True)

    oled_active = Mesh3D()
    a_poly = poly_rect(OLED_CX - 11.2, OLED_CY - 2.8, OLED_CX + 11.2, OLED_CY + 2.8, r=0.4)
    oled_active.add_cap(a_poly, [], zc(6.46), facing_up=False)
    oled_active.add_cap(a_poly, [], zc(6.55), facing_up=True)
    oled_active.add_wall(a_poly, zc(6.46), zc(6.55), outward_ccw=True)
    return knob, oled_glass, oled_active


def build_keycap_meshes(switches):
    kc_white = Mesh3D()
    kc_yellow = Mesh3D()
    kc_cyan = Mesh3D()

    yellow_labels = {"5,4", "5,7", "11,2", "11,4"}   # LAlt, LCtrl, RCtrl, RAlt (yellow in reference image!)
    cyan_labels = {"5,6", "11,0", "11,1"}             # 無変換, 変換, かな (light blue in reference image!)

    for sw in switches:
        cx, cy = sw["cx"], sw["cy"]
        hw = (sw["w_u"] * U - 0.85) / 2.0
        hh = (sw["h_u"] * U - 0.85) / 2.0
        target = kc_cyan if sw["label"] in cyan_labels else (kc_yellow if sw["label"] in yellow_labels else kc_white)
        add_tapered_box(target, cx - hw, cy - hh, cx + hw, cy + hh, 4.20, 11.20, inset_top=1.7)
    return kc_white, kc_yellow, kc_cyan


def save_glb(path, part_specs):
    """Write standard glTF 2.0 Binary (.glb). glTF uses Y-up (+X right, +Y up, +Z front):
    map CAD world (xw, yw, zw) -> (xw - 214.31, zw, -yw - 58.0) in millimeters."""
    bin_chunks = []
    buffer_views = []
    accessors = []
    materials = []
    meshes = []
    nodes = []

    byte_offset = 0
    for idx, (name, rgba, metallic, roughness, mesh) in enumerate(part_specs):
        materials.append({
            "name": f"Mat_{name}",
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
            "doubleSided": True,
        })

        pos_floats = []
        norm_floats = []
        min_p = [float("inf")] * 3
        max_p = [float("-inf")] * 3

        for a, b, c in mesh.world_triangles():
            # Map CAD (x, y, z) -> glTF Y-up (x - 214.3125, z, -y - 58.0)
            ga = (a[0] - 214.3125, a[2], -a[1] - 58.0)
            gb = (b[0] - 214.3125, b[2], -b[1] - 58.0)
            gc = (c[0] - 214.3125, c[2], -c[1] - 58.0)
            ux, uy, uz = gb[0] - ga[0], gb[1] - ga[1], gb[2] - ga[2]
            vx, vy, vz = gc[0] - ga[0], gc[1] - ga[1], gc[2] - ga[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            n_unit = (nx / ln, ny / ln, nz / ln)
            for gv in (ga, gb, gc):
                pos_floats.extend(gv)
                norm_floats.extend(n_unit)
                for k in range(3):
                    if gv[k] < min_p[k]:
                        min_p[k] = gv[k]
                    if gv[k] > max_p[k]:
                        max_p[k] = gv[k]

        v_count = len(pos_floats) // 3
        pos_bytes = struct.pack(f"<{len(pos_floats)}f", *pos_floats)
        norm_bytes = struct.pack(f"<{len(norm_floats)}f", *norm_floats)

        bv_pos = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": byte_offset, "byteLength": len(pos_bytes), "target": 34962})
        bin_chunks.append(pos_bytes)
        byte_offset += len(pos_bytes)

        bv_norm = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": byte_offset, "byteLength": len(norm_bytes), "target": 34962})
        bin_chunks.append(norm_bytes)
        byte_offset += len(norm_bytes)

        acc_pos = len(accessors)
        accessors.append({
            "bufferView": bv_pos, "componentType": 5126, "count": v_count, "type": "VEC3",
            "min": [round(x, 4) for x in min_p], "max": [round(x, 4) for x in max_p],
        })
        acc_norm = len(accessors)
        accessors.append({
            "bufferView": bv_norm, "componentType": 5126, "count": v_count, "type": "VEC3",
        })

        meshes.append({
            "name": name,
            "primitives": [{"attributes": {"POSITION": acc_pos, "NORMAL": acc_norm}, "material": idx}],
        })
        nodes.append({"name": name, "mesh": idx})

    # Pad binary buffer to 4-byte boundary
    while byte_offset % 4 != 0:
        bin_chunks.append(b"\x00")
        byte_offset += 1
    bin_blob = b"".join(bin_chunks)

    gltf = {
        "asset": {"version": "2.0", "generator": "SP108 Parametric CAD Generator"},
        "scene": 0,
        "scenes": [{"name": "SP108_Keyboard_Assembly", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": byte_offset}],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_len))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_blob), 0x004E4942))
        f.write(bin_blob)


def main():
    switches = parse_switches()
    top_case = build_top_case_mesh()
    bot_case = build_bottom_case_mesh()
    plate = build_plate_mesh(switches)
    pcb = build_pcb_mesh()
    slider = build_switch_slider_mesh()
    knob, oled_glass, oled_active = build_knob_and_oled_meshes()
    kc_white, kc_yellow, kc_cyan = build_keycap_meshes(switches)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    preview_dir = os.path.join(os.path.dirname(script_dir), "preview")
    os.makedirs(preview_dir, exist_ok=True)
    out_path = os.path.join(preview_dir, "sp108_full_assembly.glb")
    save_glb(out_path, [
        ("Top_Case",          [0.88, 0.89, 0.90, 1.0], 0.05, 0.45, top_case),
        ("Bottom_Case",       [0.20, 0.22, 0.26, 1.0], 0.10, 0.50, bot_case),
        ("Switch_Slider_Cap", [0.90, 0.42, 0.18, 1.0], 0.10, 0.40, slider),
        ("Plate_FR4",         [0.82, 0.67, 0.26, 1.0], 0.40, 0.35, plate),
        ("PCB_Main",          [0.10, 0.38, 0.22, 1.0], 0.10, 0.60, pcb),
        ("Knob_Aluminum",     [0.72, 0.75, 0.80, 1.0], 0.85, 0.25, knob),
        ("OLED_Lens",         [0.06, 0.07, 0.09, 1.0], 0.10, 0.15, oled_glass),
        ("OLED_Display_Area", [0.18, 0.82, 0.95, 1.0], 0.00, 0.20, oled_active),
        ("Keycaps_Alphas",    [0.95, 0.95, 0.96, 1.0], 0.00, 0.40, kc_white),
        ("Keycaps_Mods",      [0.97, 0.88, 0.58, 1.0], 0.00, 0.40, kc_yellow),
        ("Keycaps_JIS_Thumb", [0.76, 0.93, 0.98, 1.0], 0.00, 0.40, kc_cyan),
    ])
    print("Exported full colored assembly GLB:", out_path, os.path.getsize(out_path), "bytes")


if __name__ == "__main__":
    main()
