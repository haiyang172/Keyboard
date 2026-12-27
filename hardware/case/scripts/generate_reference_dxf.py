"""
Generate 1:1 millimeter-accurate 2D reference DXF files for SP108 CAD modeling
(compatible with Fusion 360, SolidWorks, FreeCAD, AutoCAD, and KiCad):
  1. sp108_plate.dxf          - 1.5 mm FR4 switch plate (108 MX + 7 stabilizers + EC11 + OLED clearance + 12 Gasket tabs)
  2. sp108_pcb_outline.dxf    - PCB Edge.Cuts + switch centers + USB-C / Mode Switch / Antenna Keepout markers
  3. sp108_case_master.dxf    - Top case outer contour, 9 top openings, 12 Gasket pockets, 10 M2.5 screw centers

Coordinate convention (DXF XY plane, unit = mm):
  Origin (0, 0) = Top-Left corner of the 22.5u x 6.25u key area.
  +X = Right (0 -> +428.625 mm)
  -Y = Front / toward user (0 -> -119.0625 mm), so Top View looks right-side-up in every CAD tool!
"""
import json
import math
import os

U = 19.05

KLE_ROWS = [
    [{"x": 4.25}, "0,4", {"x": 1}, "0,5", "0,6", "0,7", "0,8", {"x": 0.5}, "0,9", "0,10", "6,0", "6,1", {"x": 0.5}, "6,2", "6,3", "6,4", "6,5", {"x": 0.25}, "6,7", "6,8", "6,9"],
    [{"y": 0.25}, "1,0", "1,1", "1,2", "1,3", {"x": 0.25}, "1,4", "1,5", "1,6", "1,7", "1,8", "1,9", "1,10", "7,0", "7,1", "7,2", "7,3", "7,4", "7,5", {"w": 2}, "7,6", {"x": 0.25}, "7,7", "7,8", "7,9"],
    ["2,0", "2,1", "2,2", "2,3", {"x": 0.25, "w": 1.5}, "2,4", "2,5", "2,6", "2,7", "2,8", "2,9", "2,10", "8,0", "8,1", "8,2", "8,3", "8,4", "8,5", {"w": 1.5}, "8,6", {"x": 0.25}, "8,7", "8,8", "8,9"],
    ["3,0", "3,1", "3,2", "3,3", {"x": 0.25, "w": 1.75}, "3,4", "3,5", "3,6", "3,7", "3,8", "3,9", "3,10", "9,0", "9,1", "9,2", "9,3", "9,4", {"w": 2.25}, "9,5"],
    [{"h": 2}, "4,0", "4,1", "4,2", "4,3", {"x": 0.25, "w": 2.25}, "4,4", "4,5", "4,6", "4,7", "4,8", "4,9", "4,10", "10,0", "10,1", "10,2", "10,3", {"w": 2.75}, "10,4", {"x": 1.25}, "10,8"],
    [{"x": 1, "w": 2}, "5,1", "5,3", {"x": 0.25, "w": 1.25}, "5,4", {"w": 1.25}, "5,5", {"w": 1.25}, "5,6", {"w": 1.25}, "5,7", {"w": 3}, "5,8", {"w": 1.25}, "11,0", "11,1", {"w": 1.25}, "11,2", "11,3", {"w": 1.25}, "11,4", {"w": 1.25}, "11,5", {"x": 0.25}, "11,7", "11,8", "11,9"],
]


def parse_switches():
    switches = []
    y_u = 0.0
    for row in KLE_ROWS:
        x_u = 0.0
        w_u = 1.0
        h_u = 1.0
        for item in row:
            if isinstance(item, dict):
                y_u += item.get("y", 0.0)
                x_u += item.get("x", 0.0)
                w_u = item.get("w", 1.0)
                h_u = item.get("h", 1.0)
            else:
                cx = (x_u + w_u / 2.0) * U
                cy = -(y_u + h_u / 2.0) * U
                switches.append({
                    "label": item,
                    "x_u": x_u, "y_u": y_u, "w_u": w_u, "h_u": h_u,
                    "cx": cx, "cy": cy,
                })
                x_u += w_u
                w_u = 1.0
                h_u = 1.0
        y_u += 1.0
    return switches


class DxfWriter:
    """Minimal, universally compatible AutoCAD R12 (AC1009) ASCII DXF writer (LINE, ARC, CIRCLE)."""
    def __init__(self):
        self.entities = []

    def line(self, x1, y1, x2, y2, layer="0"):
        self.entities.append(
            f"0\nLINE\n8\n{layer}\n10\n{x1:.4f}\n20\n{y1:.4f}\n30\n0.0\n"
            f"11\n{x2:.4f}\n21\n{y2:.4f}\n31\n0.0\n"
        )

    def circle(self, cx, cy, r, layer="0"):
        self.entities.append(
            f"0\nCIRCLE\n8\n{layer}\n10\n{cx:.4f}\n20\n{cy:.4f}\n30\n0.0\n40\n{r:.4f}\n"
        )

    def arc(self, cx, cy, r, start_deg, end_deg, layer="0"):
        self.entities.append(
            f"0\nARC\n8\n{layer}\n10\n{cx:.4f}\n20\n{cy:.4f}\n30\n0.0\n"
            f"40\n{r:.4f}\n50\n{start_deg:.4f}\n51\n{end_deg:.4f}\n"
        )

    def polyline_closed(self, pts, layer="0"):
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            self.line(x1, y1, x2, y2, layer)

    def rect(self, x_min, y_min, x_max, y_max, r=0.0, layer="0"):
        if r <= 0.0:
            self.polyline_closed([
                (x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)
            ], layer)
        else:
            self.line(x_min + r, y_min, x_max - r, y_min, layer)
            self.line(x_max, y_min + r, x_max, y_max - r, layer)
            self.line(x_max - r, y_max, x_min + r, y_max, layer)
            self.line(x_min, y_max - r, x_min, y_min + r, layer)
            self.arc(x_min + r, y_min + r, r, 180, 270, layer)
            self.arc(x_max - r, y_min + r, r, 270, 360, layer)
            self.arc(x_max - r, y_max - r, r, 0, 90, layer)
            self.arc(x_min + r, y_max - r, r, 90, 180, layer)

    def cross(self, cx, cy, size=2.0, layer="MARKERS"):
        self.line(cx - size, cy, cx + size, cy, layer)
        self.line(cx, cy - size, cx, cy + size, layer)

    def switch_and_stab(self, cx, cy, w_u, h_u, layer="CUTOUTS"):
        """Draw 14x14 MX switch cutout, or merged Cherry PCB-mount stabilizer + MX cutout."""
        if w_u < 2.0 and h_u < 2.0:
            self.rect(cx - 7.0, cy - 7.0, cx + 7.0, cy + 7.0, 0.0, layer)
            return

        # Stabilizer wire half-spacing: 2u/2.25u/2.75u -> 11.938 mm; 3u -> 19.05 mm
        vertical = h_u >= 2.0
        span_u = h_u if vertical else w_u
        s = 19.05 if span_u >= 3.0 else 11.938

        # Single merged closed polygon around center 14x14 + two 6.65x13.5 stab housings + 4.6mm wire bridge
        # Local coordinates (u_axis along stab wire, v_axis perpendicular; wire on -v side = south)
        hw = 7.0       # switch half width
        bw = 2.3       # wire bridge half height
        pad_in = s - 3.325
        pad_out = s + 3.325
        pad_top = 6.25
        pad_bot = -7.25

        local_pts = [
            (-hw, hw),
            (hw, hw),
            (hw, bw),
            (pad_in, bw),
            (pad_in, pad_top),
            (pad_out, pad_top),
            (pad_out, pad_bot),
            (pad_in, pad_bot),
            (pad_in, -bw),
            (hw, -bw),
            (hw, -hw),
            (-hw, -hw),
            (-hw, -bw),
            (-pad_in, -bw),
            (-pad_in, pad_bot),
            (-pad_out, pad_bot),
            (-pad_out, pad_top),
            (-pad_in, pad_top),
            (-pad_in, bw),
            (-hw, bw),
        ]
        pts = []
        for lu, lv in local_pts:
            if not vertical:
                pts.append((cx + lu, cy + lv))
            else:
                # Rotate +90 deg so stabilizer stands vertically
                pts.append((cx - lv, cy + lu))
        self.polyline_closed(pts, layer)

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="ascii") as f:
            f.write("0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n")
            f.write("0\nSECTION\n2\nENTITIES\n")
            for e in self.entities:
                f.write(e)
            f.write("0\nENDSEC\n0\nEOF\n")


# Key constants (mm)
W_KEY = 22.5 * U           # 428.625
D_KEY = 6.25 * U           # 119.0625
X_MID = 11.25 * U          # 214.3125

TAB_XS = [38.10, 118.00, 178.00, 250.625, 310.625, 390.525]  # 6 symmetric tab centers
TAB_W = 16.0
TAB_EXT = 4.5

KNOB_CX, KNOB_CY = 0.9 * U, -0.5 * U  # (17.145, -9.525) — far top-left corner for easy left-hand pinch!
OLED_CX, OLED_CY = 55.25, -9.525      # right of knob, next to Esc


def build_plate_outline_pts():
    """Closed polygon of 428.625 x 119.0625 plate with 6 top tabs (y>0) and 6 bottom tabs (y<-D_KEY)."""
    pts = [(0.0, 0.0)]
    for tx in TAB_XS:
        pts.extend([
            (tx - TAB_W / 2, 0.0),
            (tx - TAB_W / 2, TAB_EXT),
            (tx + TAB_W / 2, TAB_EXT),
            (tx + TAB_W / 2, 0.0),
        ])
    pts.extend([(W_KEY, 0.0), (W_KEY, -D_KEY)])
    for tx in reversed(TAB_XS):
        pts.extend([
            (tx + TAB_W / 2, -D_KEY),
            (tx + TAB_W / 2, -D_KEY - TAB_EXT),
            (tx - TAB_W / 2, -D_KEY - TAB_EXT),
            (tx - TAB_W / 2, -D_KEY),
        ])
    pts.append((0.0, -D_KEY))
    return pts


def main():
    switches = parse_switches()
    assert len(switches) == 108, f"Expected 108 switches, got {len(switches)}"

    script_dir = os.path.dirname(os.path.abspath(__file__))
    case_dir = os.path.dirname(script_dir)
    base_dir = os.path.dirname(os.path.dirname(case_dir))
    dxf_dir = os.path.join(case_dir, "dxf")
    os.makedirs(os.path.join(base_dir, "layout"), exist_ok=True)
    os.makedirs(dxf_dir, exist_ok=True)
    with open(os.path.join(base_dir, "layout", "sp108-kle.json"), "w", encoding="utf-8") as f:
        json.dump(KLE_ROWS, f, indent=2)

    # 1. Plate DXF
    plate = DxfWriter()
    plate.polyline_closed(build_plate_outline_pts(), layer="OUTLINE")
    for sw in switches:
        plate.switch_and_stab(sw["cx"], sw["cy"], sw["w_u"], sw["h_u"], layer="CUTOUTS")
    # OLED clearance cutout on plate (39 x 14 mm) & EC11 clearance hole (dia 15 mm)
    plate.rect(OLED_CX - 19.5, OLED_CY - 7.0, OLED_CX + 19.5, OLED_CY + 7.0, r=1.0, layer="CUTOUTS")
    plate.circle(KNOB_CX, KNOB_CY, 7.5, layer="CUTOUTS")
    plate.save(os.path.join(dxf_dir, "sp108_plate.dxf"))

    # 2. PCB Outline & Reference DXF (for KiCad Edge.Cuts + placement reference)
    pcb = DxfWriter()
    # PCB spans X: 0 -> 428.625, Y: +5.0 -> -119.0625 (124.0625 mm tall)
    pcb.rect(0.0, -D_KEY, W_KEY, 5.0, r=2.0, layer="EDGE_CUTS")
    for sw in switches:
        pcb.cross(sw["cx"], sw["cy"], size=1.5, layer="SWITCH_CENTERS")
    pcb.cross(OLED_CX, OLED_CY, size=3.0, layer="COMPONENT_REFS")
    pcb.circle(KNOB_CX, KNOB_CY, 7.0, layer="COMPONENT_REFS")
    pcb.cross(KNOB_CX, KNOB_CY, size=3.0, layer="COMPONENT_REFS")
    # USB-C at exact center X=214.3125, rear edge Y=+5.0
    pcb.rect(X_MID - 4.5, -2.5, X_MID + 4.5, 5.0, r=0.0, layer="COMPONENT_REFS")
    # Large 3-pos slide switch moved to LEFT edge (X=0.0, Y=-29.0..-15.0)
    pcb.rect(0.0, -29.0, 7.0, -15.0, r=0.0, layer="COMPONENT_REFS")
    # Battery JST-PH 2P connector reference at rear of battery bay (X=235..265, Y=-5..+4)
    pcb.rect(244.0, -3.5, 256.0, 3.5, r=0.0, layer="COMPONENT_REFS")
    # MDBT50Q-1MV2 (nRF52840) ceramic antenna keepout at unobstructed right edge above arrows (all 4 layers!)
    pcb.rect(W_KEY - 14.0, -78.0, W_KEY, -60.0, r=0.0, layer="ANTENNA_KEEPOUT")
    pcb.save(os.path.join(dxf_dir, "sp108_pcb_outline.dxf"))

    # 3. Case Master Sketch DXF (Outer boundary, inner cavity, Gasket pockets, 9 top windows, 10 M2.5 screws)
    case = DxfWriter()
    # Outer wall: X: -8.0 -> 436.625 (444.625 mm), Y: -129.0625 -> +13.0 (142.0625 mm)
    case.rect(-8.0, -D_KEY - 10.0, W_KEY + 8.0, 13.0, r=4.0, layer="CASE_OUTER")
    # Main inner PCB cavity: X: -1.0 -> 429.625, Y: -120.0625 -> +5.75
    case.rect(-1.0, -D_KEY - 1.0, W_KEY + 1.0, 5.75, r=2.0, layer="INNER_CAVITY")
    # 12 Gasket pockets (18.0 mm wide x 5.25 mm deep from Y=0 / Y=-D_KEY)
    for tx in TAB_XS:
        case.rect(tx - 9.0, 0.0, tx + 9.0, 5.25, r=0.5, layer="GASKET_POCKETS")
        case.rect(tx - 9.0, -D_KEY - 5.25, tx + 9.0, -D_KEY, r=0.5, layer="GASKET_POCKETS")
    # Battery pocket (150 x 70 mm) + 30 x 10 mm rear wire & JST-PH connector relief channel!
    case.polyline_closed([
        (140.0, -75.0), (290.0, -75.0), (290.0, -5.0),
        (265.0, -5.0), (265.0, 4.5), (235.0, 4.5), (235.0, -5.0),
        (140.0, -5.0),
    ], layer="BATTERY_POCKET")
    # Large 3-pos mode switch slot on LEFT side wall (X=-8..-1, Y=-29..-15)
    case.rect(-8.0, -29.0, -1.0, -15.0, r=0.0, layer="LEFT_MODE_SWITCH")

    # Top bezel openings (0.75 mm outward clearance around each key group)
    c = 0.75
    # Left Numpad (0..4u, 1.25..6.25u)
    case.rect(0 - c, -6.25 * U - c, 4 * U + c, -1.25 * U + c, r=1.5, layer="TOP_WINDOWS")
    # Top-left OLED window (26 x 9 mm) & Knob circular hole (dia 23.5 mm)
    case.rect(OLED_CX - 13.0, OLED_CY - 4.5, OLED_CX + 13.0, OLED_CY + 4.5, r=1.5, layer="TOP_WINDOWS")
    case.circle(KNOB_CX, KNOB_CY, 11.75, layer="TOP_WINDOWS")
    # Esc, F1-F4, F5-F8, F9-F12
    for x0_u, x1_u in [(4.25, 5.25), (6.25, 10.25), (10.75, 14.75), (15.25, 19.25)]:
        case.rect(x0_u * U - c, -1.0 * U - c, x1_u * U + c, 0.0 + c, r=1.5, layer="TOP_WINDOWS")
    # Main 5x15 block (4.25..19.25u, 1.25..6.25u)
    case.rect(4.25 * U - c, -6.25 * U - c, 19.25 * U + c, -1.25 * U + c, r=1.5, layer="TOP_WINDOWS")
    # Right Nav: PrtSc..Pause, Ins..PgDn, Arrow T-cluster (front bezel above arrows is now clean!)
    case.rect(19.5 * U - c, -1.0 * U - c, 22.5 * U + c, 0.0 + c, r=1.5, layer="TOP_WINDOWS")
    case.rect(19.5 * U - c, -3.25 * U - c, 22.5 * U + c, -1.25 * U + c, r=1.5, layer="TOP_WINDOWS")
    # Hidden rear-right 2.4G dongle slide-in pocket (on Bottom Case rear wall, below PCB cavity!)
    case.rect(392.0, -11.0, 408.0, 13.0, r=0.0, layer="REAR_DONGLE_SLOT")
    # Arrow cluster merged T polygon
    ax0, ax1 = 19.5 * U - c, 22.5 * U + c
    ux0, ux1 = 20.5 * U - c, 21.5 * U + c
    ay_top = -4.25 * U + c
    ay_mid = -5.25 * U + c
    ay_bot = -6.25 * U - c
    case.polyline_closed([
        (ux0, ay_top), (ux1, ay_top), (ux1, ay_mid),
        (ax1, ay_mid), (ax1, ay_bot), (ax0, ay_bot),
        (ax0, ay_mid), (ux0, ay_mid),
    ], layer="TOP_WINDOWS")

    # 10 x M2.5 screw holes — clean uncut circles on separate layers so Fusion 360 selects 1 profile per hole!
    screws = [
        (78.00, 9.35), (150.00, 9.35), (278.625, 9.35), (350.625, 9.35),
        (78.00, -D_KEY - 5.50), (150.00, -D_KEY - 5.50), (278.625, -D_KEY - 5.50), (350.625, -D_KEY - 5.50),
        (-4.50, -D_KEY / 2.0), (W_KEY + 4.50, -D_KEY / 2.0),
    ]
    for sx, sy in screws:
        case.circle(sx, sy, 1.40, layer="SCREW_M25_THROUGH")     # dia 2.80 mm bolt clearance
        case.circle(sx, sy, 2.75, layer="SCREW_M25_CBORE")       # dia 5.50 mm head counterbore
        case.circle(sx, sy, 1.725, layer="SCREW_M25_INSERT")     # dia 3.45 mm Top Case heat-set insert

    case.save(os.path.join(dxf_dir, "sp108_case_master.dxf"))
    print("Generated 3 DXFs + sp108-kle.json successfully.")


if __name__ == "__main__":
    main()
