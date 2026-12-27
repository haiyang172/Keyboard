"""
Generate a complete 12-layer 3D Exploded View of the SP108 Keyboard:
  1. sp108_exploded_assembly.glb  - Multi-part PBR glTF 2.0 binary (live in CAD Viewport Side Panel!)
  2. sp108_exploded_diagram.png   - High-resolution 1400x1050 isometric exploded-view PNG with layer callouts
"""
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_3d_models import (
    D_KEY, KNOB_CX, KNOB_CY, Mesh3D, OLED_CX, OLED_CY, SCREW_CENTERS, TAB_EXT, TAB_W, TAB_XS, U, W_KEY, X_MID,
    build_bottom_case_mesh, build_pcb_mesh, build_plate_mesh, build_top_case_mesh,
    ensure_ccw, parse_switches, poly_circle, poly_rect, to_world,
)
from export_sp108_glb import build_keycap_meshes, build_knob_and_oled_meshes, save_glb


def make_box(x0, y0, x1, y1, z0, z1, r=0.0):
    m = Mesh3D()
    p = poly_rect(x0, y0, x1, y1, r=r, arc_segs=4 if r > 0 else 1)
    zc = lambda v: (lambda x, y: v)
    m.add_cap(p, [], zc(z0), facing_up=False)
    m.add_cap(p, [], zc(z1), facing_up=True)
    m.add_wall(p, zc(z0), zc(z1), outward_ccw=True)
    return m


def make_cyl(cx, cy, radius, z0, z1, segs=18):
    m = Mesh3D()
    p = poly_circle(cx, cy, radius, segs=segs)
    zc = lambda v: (lambda x, y: v)
    m.add_cap(p, [], zc(z0), facing_up=False)
    m.add_cap(p, [], zc(z1), facing_up=True)
    m.add_wall(p, zc(z0), zc(z1), outward_ccw=True)
    return m


def shift_mesh_z(mesh, dz_local):
    """Return a copy of Mesh3D shifted along local Z' (perpendicular to the 6-deg keyboard plane!)."""
    out = Mesh3D()
    out.tris = [
        ((a[0], a[1], a[2] + dz_local), (b[0], b[1], b[2] + dz_local), (c[0], c[1], c[2] + dz_local))
        for a, b, c in mesh.tris
    ]
    return out


def merge_meshes(meshes):
    out = Mesh3D()
    for m in meshes:
        out.tris.extend(m.tris)
    return out


def build_exploded_parts():
    switches = parse_switches()

    # Core structural solids
    top_case = build_top_case_mesh()
    bot_case = build_bottom_case_mesh()
    plate = build_plate_mesh(switches)
    pcb = build_pcb_mesh()
    knob, oled_glass, oled_active = build_knob_and_oled_meshes()
    kc_white, kc_yellow, kc_cyan = build_keycap_meshes(switches)

    # Extra assembly components!
    # 1. Brass Heat-Set Inserts (10x M2.5, sitting just under Top Case split line)
    inserts = merge_meshes([make_cyl(sx, sy, 1.75, -0.75, 3.25, segs=14) for sx, sy in SCREW_CENTERS])

    # 2. Top & Bottom PORON Gasket Strips (12 top + 12 bottom on the 12 plate tabs)
    gasket_top_list = []
    gasket_bot_list = []
    for tx in TAB_XS:
        for y0, y1 in ((0.2, 4.4), (-D_KEY - 4.4, -D_KEY - 0.2)):
            gasket_top_list.append(make_box(tx - 7.8, y0, tx + 7.8, y1, 0.0, 2.0))
            gasket_bot_list.append(make_box(tx - 7.8, y0, tx + 7.8, y1, -3.5, -1.5))
    gasket_top = merge_meshes(gasket_top_list)
    gasket_bot = merge_meshes(gasket_bot_list)

    # 3. 108 Switches (translucent light-diffuser housing + stem)
    sw_list = []
    for sw in switches:
        cx, cy = sw["cx"], sw["cy"]
        sw_list.append(make_box(cx - 6.8, cy - 6.8, cx + 6.8, cy + 6.8, -5.0, 2.2))
        sw_list.append(make_box(cx - 2.2, cy - 2.2, cx + 2.2, cy + 2.2, 2.2, 5.2))
    switches_mesh = merge_meshes(sw_list)

    # 4. 3.5 mm PORON Plate Foam (between Plate and PCB)
    plate_foam = make_box(4.0, -D_KEY + 4.0, W_KEY - 4.0, -4.0, -4.9, -1.6, r=2.0)

    # 5. PCB onboard components (EC11 body, 0.91" OLED module, USB-C receptacle, Mode Switch, nRF52840 module)
    pcb_parts = merge_meshes([
        make_box(KNOB_CX - 6.0, KNOB_CY - 6.2, KNOB_CX + 6.0, KNOB_CY + 6.2, -5.0, 1.5),       # EC11 base
        make_cyl(KNOB_CX, KNOB_CY, 3.0, 1.5, 11.5, segs=16),                                    # EC11 shaft
        make_box(OLED_CX - 18.5, OLED_CY - 6.0, OLED_CX + 18.5, OLED_CY + 6.0, -5.0, 2.5),      # 0.91" OLED module
        make_box(X_MID - 4.5, -2.5, X_MID + 4.5, 5.5, -9.8, -6.6),                              # USB-C port (center rear)
        make_box(-6.0, -27.5, 4.0, -16.5, -9.6, -6.2),                                          # Large 3-pos switch (left side!)
        make_box(244.0, -3.5, 256.0, 3.5, -11.0, -6.6),                                         # Battery JST-PH 2P socket
        make_box(101.0, -7.0, 118.0, 5.0, -8.8, -6.6),                                          # nRF52840 stamp module
    ])

    # 6. Battery insulation film (Mylar sheet) + 4000 mAh LiPo Battery
    mylar_film = make_box(136.0, -78.0, 294.0, -2.0, -10.0, -9.5, r=2.0)
    lipo_batt = make_box(144.0, -72.0, 286.0, -8.0, -15.4, -10.3, r=2.5)

    # 7. Hidden 2.4G USB Nano Dongle (shown sliding out of the rear-right magnetic garage!)
    dongle_usb = merge_meshes([
        make_box(393.5, 0.0, 406.5, 19.0, -19.5, -14.5, r=0.8),     # Dongle body
        make_box(394.0, -10.0, 406.0, 0.0, -19.2, -14.8, r=0.3),    # USB-A metal plug
    ])

    # 8. 10x M2.5x8mm Screws (below Bottom Case) + 6x Ø12mm Rubber Feet
    screws_mesh = merge_meshes([
        merge_meshes([
            make_cyl(sx, sy, 2.3, -29.0, -26.5, segs=14),  # Cap head
            make_cyl(sx, sy, 1.25, -26.5, -18.5, segs=12), # M2.5 shaft
        ])
        for sx, sy in SCREW_CENTERS
    ])
    feet_pts = [(14, -10), (214.3, -10), (414, -10), (14, -110), (214.3, -110), (414, -110)]
    feet_mesh = merge_meshes([make_cyl(fx, fy, 6.0, -31.0, -29.0, segs=20) for fx, fy in feet_pts])

    # Generous vertical Z' explosion offsets so every single layer has crisp daylight separation!
    return [
        # (Name, RGBA, metallic, roughness, Mesh3D)
        ("01_Keycaps_Alphas",   [0.95, 0.95, 0.96, 1.0], 0.00, 0.40, shift_mesh_z(kc_white,    +142.0)),
        ("01_Keycaps_Mods",     [0.97, 0.88, 0.58, 1.0], 0.00, 0.40, shift_mesh_z(kc_yellow,   +142.0)),
        ("01_Keycaps_JIS",      [0.76, 0.93, 0.98, 1.0], 0.00, 0.40, shift_mesh_z(kc_cyan,     +142.0)),
        ("01_Knob_Aluminum",    [0.74, 0.78, 0.84, 1.0], 0.85, 0.22, shift_mesh_z(knob,        +142.0)),
        ("02_OLED_Lens",        [0.08, 0.10, 0.14, 1.0], 0.10, 0.15, shift_mesh_z(oled_glass,  +116.0)),
        ("02_OLED_Glow",        [0.18, 0.85, 0.98, 1.0], 0.00, 0.20, shift_mesh_z(oled_active, +116.0)),
        ("03_Top_Case",         [0.88, 0.89, 0.91, 1.0], 0.05, 0.45, shift_mesh_z(top_case,    +94.0)),
        ("03_Brass_Inserts_10x",[0.85, 0.68, 0.22, 1.0], 0.85, 0.28, shift_mesh_z(inserts,     +74.0)),
        ("04_Switches_108x",    [0.65, 0.82, 0.96, 1.0], 0.05, 0.30, shift_mesh_z(switches_mesh, +52.0)),
        ("05_Gasket_PORON_Top", [0.15, 0.16, 0.19, 1.0], 0.00, 0.90, shift_mesh_z(gasket_top,  +32.0)),
        ("06_Plate_FR4_1.5mm",  [0.82, 0.67, 0.26, 1.0], 0.40, 0.35, shift_mesh_z(plate,       +18.0)),
        ("07_PORON_Plate_Foam", [0.22, 0.24, 0.28, 1.0], 0.00, 0.92, shift_mesh_z(plate_foam,  -4.0)),
        ("07_Gasket_PORON_Bot", [0.15, 0.16, 0.19, 1.0], 0.00, 0.90, shift_mesh_z(gasket_bot,  -2.0)),
        ("08_PCB_Main_1.6mm",   [0.10, 0.40, 0.23, 1.0], 0.12, 0.55, shift_mesh_z(pcb,         -24.0)),
        ("08_PCB_Components",   [0.20, 0.22, 0.25, 1.0], 0.50, 0.35, shift_mesh_z(pcb_parts,   -24.0)),
        ("09_Mylar_Insulation", [0.92, 0.78, 0.22, 1.0], 0.10, 0.35, shift_mesh_z(mylar_film,  -48.0)),
        ("10_LiPo_Battery_4Ah", [0.76, 0.78, 0.82, 1.0], 0.65, 0.35, shift_mesh_z(lipo_batt,   -66.0)),
        ("11_Bottom_Case_6deg", [0.22, 0.25, 0.31, 1.0], 0.10, 0.50, shift_mesh_z(bot_case,    -92.0)),
        ("11_Dongle_24G_Rear",  [0.95, 0.45, 0.18, 1.0], 0.25, 0.35, shift_mesh_z(dongle_usb,  -92.0)),
        ("12_Screws_M25_10x",   [0.72, 0.75, 0.80, 1.0], 0.90, 0.25, shift_mesh_z(screws_mesh, -118.0)),
        ("12_Rubber_Feet_6x",   [0.12, 0.13, 0.15, 1.0], 0.00, 0.85, shift_mesh_z(feet_mesh,   -128.0)),
    ]


# ---------------------------------------------------------------------------
# Fast Pure-Python Shaded Z-Buffer PNG Renderer (with crisp 5x7 bitmap labels)
# ---------------------------------------------------------------------------

FONT5X7 = {
    '0': ["01110","10001","10011","10101","11001","10001","01110"],
    '1': ["00100","01100","00100","00100","00100","00100","01110"],
    '2': ["01110","10001","00001","00110","01000","10000","11111"],
    '3': ["11110","00001","00001","01110","00001","00001","11110"],
    '4': ["00010","00110","01010","10010","11111","00010","00010"],
    '5': ["11111","10000","11110","00001","00001","10001","01110"],
    '6': ["00110","01000","10000","11110","10001","10001","01110"],
    '7': ["11111","00001","00010","00100","01000","01000","01000"],
    '8': ["01110","10001","10001","01110","10001","10001","01110"],
    '9': ["01110","10001","10001","01111","00001","00010","01100"],
    'A': ["01110","10001","10001","11111","10001","10001","10001"],
    'B': ["11110","10001","10001","11110","10001","10001","11110"],
    'C': ["01110","10001","10000","10000","10000","10001","01110"],
    'D': ["11100","10010","10001","10001","10001","10010","11100"],
    'E': ["11111","10000","10000","11110","10000","10000","11111"],
    'F': ["11111","10000","10000","11110","10000","10000","10000"],
    'G': ["01110","10001","10000","10111","10001","10001","01110"],
    'H': ["10001","10001","10001","11111","10001","10001","10001"],
    'I': ["01110","00100","00100","00100","00100","00100","01110"],
    'J': ["00111","00010","00010","00010","10010","10010","01100"],
    'K': ["10001","10010","10100","11000","10100","10010","10001"],
    'L': ["10000","10000","10000","10000","10000","10000","11111"],
    'M': ["10001","11011","10101","10001","10001","10001","10001"],
    'N': ["10001","11001","10101","10011","10001","10001","10001"],
    'O': ["01110","10001","10001","10001","10001","10001","01110"],
    'P': ["11110","10001","10001","11110","10000","10000","10000"],
    'R': ["11110","10001","10001","11110","10100","10010","10001"],
    'S': ["01111","10000","10000","01110","00001","00001","11110"],
    'T': ["11111","00100","00100","00100","00100","00100","00100"],
    'U': ["10001","10001","10001","10001","10001","10001","01110"],
    'V': ["10001","10001","10001","10001","10001","01010","00100"],
    'W': ["10001","10001","10001","10001","10101","11011","10001"],
    'X': ["10001","10001","01010","00100","01010","10001","10001"],
    'Y': ["10001","10001","01010","00100","00100","00100","00100"],
    '+': ["00000","00100","00100","11111","00100","00100","00000"],
    '-': ["00000","00000","00000","11111","00000","00000","00000"],
    '.': ["00000","00000","00000","00000","00000","01100","01100"],
    '(': ["00010","00100","01000","01000","01000","00100","00010"],
    ')': ["01000","00100","00010","00010","00010","00100","01000"],
    '/': ["00001","00010","00010","00100","01000","01000","10000"],
    ' ': ["00000","00000","00000","00000","00000","00000","00000"],
}


def draw_text(rgb, W, H, x0, y0, text, color=(235, 240, 248), scale=2):
    cx = x0
    for ch in text.upper():
        glyph = FONT5X7.get(ch, FONT5X7[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    for sy in range(scale):
                        for sx in range(scale):
                            px, py = cx + gx * scale + sx, y0 + gy * scale + sy
                            if 0 <= px < W and 0 <= py < H:
                                i3 = (py * W + px) * 3
                                rgb[i3], rgb[i3 + 1], rgb[i3 + 2] = color
        cx += 6 * scale


def draw_line_2d(rgb, W, H, x0, y0, x1, y1, color=(120, 165, 220)):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for k in range(steps + 1):
        px = int(round(x0 + (x1 - x0) * k / steps))
        py = int(round(y0 + (y1 - y0) * k / steps))
        if 0 <= px < W and 0 <= py < H:
            i3 = (py * W + px) * 3
            rgb[i3], rgb[i3 + 1], rgb[i3 + 2] = color


def write_png(path, w, h, rgb_buf):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw.extend(rgb_buf[y * stride:(y + 1) * stride])
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 6)))
        f.write(chunk(b"IEND", b""))


def render_exploded_png(path, parts):
    W, H = 1360, 1020
    rgb = bytearray([18, 21, 28] * (W * H))
    zbuf = [-1e9] * (W * H)

    # Front-Left elevated isometric camera with wide vertical framing for all 13 layers
    ca, sa = math.cos(-0.46), math.sin(-0.46)
    cb, sb = math.cos(0.32), math.sin(0.32)
    scale = 1.85

    def proj(v):
        x, y, z = v[0] - 214.31, v[1] + 58.0, v[2] - 8.0
        xr = x * ca - y * sa
        yr = x * sa + y * ca
        yp = yr * cb - z * sb
        zp = yr * sb + z * cb
        return (455 + xr * scale, 510 - zp * scale, -yp)

    lx, ly, lz = -0.38, -0.55, 0.74
    ll = math.sqrt(lx*lx + ly*ly + lz*lz)
    lx, ly, lz = lx/ll, ly/ll, lz/ll

    for name, rgba, met, rough, mesh in parts:
        col = (rgba[0] * 255, rgba[1] * 255, rgba[2] * 255)
        for a, b, c in mesh.world_triangles():
            ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
            vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
            nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
            nl = math.sqrt(nx*nx + ny*ny + nz*nz)
            if nl < 1e-8:
                continue
            nx, ny, nz = nx/nl, ny/nl, nz/nl
            shade = min(1.0, 0.28 + 0.72 * abs(nx*lx + ny*ly + nz*lz))
            rc, gc, bc = int(col[0]*shade), int(col[1]*shade), int(col[2]*shade)

            pa, pb, pc = proj(a), proj(b), proj(c)
            min_x = max(0, int(min(pa[0], pb[0], pc[0])))
            max_x = min(W - 1, int(max(pa[0], pb[0], pc[0])) + 1)
            min_y = max(0, int(min(pa[1], pb[1], pc[1])))
            max_y = min(H - 1, int(max(pa[1], pb[1], pc[1])) + 1)
            den = (pb[1]-pc[1])*(pa[0]-pc[0]) + (pc[0]-pb[0])*(pa[1]-pc[1])
            if abs(den) < 1e-5:
                continue
            inv_d = 1.0 / den
            for py in range(min_y, max_y + 1):
                for px in range(min_x, max_x + 1):
                    w0 = ((pb[1]-pc[1])*(px-pc[0]) + (pc[0]-pb[0])*(py-pc[1])) * inv_d
                    w1 = ((pc[1]-pa[1])*(px-pc[0]) + (pa[0]-pc[0])*(py-pc[1])) * inv_d
                    w2 = 1.0 - w0 - w1
                    if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                        z = w0*pa[2] + w1*pb[2] + w2*pc[2]
                        idx = py * W + px
                        if z > zbuf[idx]:
                            zbuf[idx] = z
                            p3 = idx * 3
                            rgb[p3], rgb[p3+1], rgb[p3+2] = rc, gc, bc

    # Header & crisp right-side leader callouts for all 13 assembly layers!
    draw_text(rgb, W, H, 28, 20, "SP108 EXPLODED ASSEMBLY VIEW (13 LAYERS)", (255, 255, 255), scale=3)
    callouts = [
        (142, "01 KEYCAPS (108X) + ALUM KNOB",     (248, 222, 140)),
        (116, "02 OLED ACRYLIC LENS (0.91 IN)",    (56, 210, 248)),
        (94,  "03 TOP CASE (SLA / MJF 3D PRINT)",  (228, 232, 240)),
        (74,  "04 10X M2.5 BRASS INSERTS",         (235, 190, 75)),
        (52,  "05 108X LIGHT-DIFFUSER SWITCHES",   (160, 210, 250)),
        (32,  "06 TOP PORON GASKETS (12X 2MM)",    (175, 185, 200)),
        (18,  "07 FR4 SWITCH PLATE (1.5MM)",       (228, 190, 80)),
        (-4,  "08 PLATE FOAM + BOT GASKETS",       (165, 175, 190)),
        (-24, "09 PCB (NORTH-FACING SK6812)",      (75, 215, 130)),
        (-48, "10 MYLAR INSULATION SHEET",         (245, 210, 80)),
        (-66, "11 4000MAH LIPO BATTERY",           (210, 215, 225)),
        (-92, "12 BOTTOM CASE + REAR 2.4G DONGLE", (250, 140, 70)),
        (-122,"13 10X M2.5X8 SCREWS + 6X FEET",    (195, 205, 220)),
    ]
    label_x = 935
    for idx, (dz, txt, col) in enumerate(callouts):
        anchor_w = to_world(428.0, -60.0, dz)
        ax, ay, _ = proj(anchor_w)
        ly = 88 + idx * 69
        draw_line_2d(rgb, W, H, int(ax) + 8, int(ay), label_x - 14, ly + 7, (90, 125, 175))
        draw_text(rgb, W, H, label_x, ly, txt, col, scale=2)

    write_png(path, W, H, rgb)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    preview_dir = os.path.join(os.path.dirname(script_dir), "preview")
    os.makedirs(preview_dir, exist_ok=True)
    parts = build_exploded_parts()
    glb_path = os.path.join(preview_dir, "sp108_exploded_assembly.glb")
    png_path = os.path.join(preview_dir, "sp108_exploded_diagram.png")
    save_glb(glb_path, parts)
    print("Exported exploded GLB:", glb_path, os.path.getsize(glb_path), "bytes")
    render_exploded_png(png_path, parts)
    print("Rendered exploded diagram PNG:", png_path, os.path.getsize(png_path), "bytes")


if __name__ == "__main__":
    main()
