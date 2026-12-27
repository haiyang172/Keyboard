r"""
Fusion 360 One-Click Auto-Modeling Script for SP108 Keyboard Enclosure.
How to run in Fusion 360 (no plugins required):
  1. Open Fusion 360 -> Create a fresh empty design.
  2. Press Shift + S (opens Scripts and Add-Ins).
  3. Click the '+' icon next to 'My Scripts', select folder:
     d:\keyboard\hardware\case\fusion_sp108_generator
  4. Select 'fusion_sp108_generator' and click 'Run'!
"""
import math
import traceback
import adsk.core
import adsk.fusion

U = 19.05
W_KEY = 22.5 * U       # 428.625 mm
D_KEY = 6.25 * U       # 119.0625 mm
X_MID = 11.25 * U      # 214.3125 mm

# Swapped Top-Left layout: Knob on far top-left corner, 0.91" OLED to its right!
KNOB_CX, KNOB_CY = 0.9 * U, -0.5 * U   # (17.145, -9.525)
OLED_CX, OLED_CY = 55.25, -9.525

TAB_XS = [38.10, 118.00, 178.00, 250.625, 310.625, 390.525]
TAB_W, TAB_EXT = 16.0, 4.5

SCREW_CENTERS = [
    (78.00, 9.35), (150.00, 9.35), (278.625, 9.35), (350.625, 9.35),
    (78.00, -D_KEY - 5.50), (150.00, -D_KEY - 5.50), (278.625, -D_KEY - 5.50), (350.625, -D_KEY - 5.50),
    (-4.50, -D_KEY / 2.0), (W_KEY + 4.50, -D_KEY / 2.0),
]

KLE_ROWS = [
    [{"x": 4.25}, "0,4", {"x": 1}, "0,5", "0,6", "0,7", "0,8", {"x": 0.5}, "0,9", "0,10", "6,0", "6,1", {"x": 0.5}, "6,2", "6,3", "6,4", "6,5", {"x": 0.25}, "6,7", "6,8", "6,9"],
    [{"y": 0.25}, "1,0", "1,1", "1,2", "1,3", {"x": 0.25}, "1,4", "1,5", "1,6", "1,7", "1,8", "1,9", "1,10", "7,0", "7,1", "7,2", "7,3", "7,4", "7,5", {"w": 2}, "7,6", {"x": 0.25}, "7,7", "7,8", "7,9"],
    ["2,0", "2,1", "2,2", "2,3", {"x": 0.25, "w": 1.5}, "2,4", "2,5", "2,6", "2,7", "2,8", "2,9", "2,10", "8,0", "8,1", "8,2", "8,3", "8,4", "8,5", {"w": 1.5}, "8,6", {"x": 0.25}, "8,7", "8,8", "8,9"],
    ["3,0", "3,1", "3,2", "3,3", {"x": 0.25, "w": 1.75}, "3,4", "3,5", "3,6", "3,7", "3,8", "3,9", "3,10", "9,0", "9,1", "9,2", "9,3", "9,4", {"w": 2.25}, "9,5"],
    [{"h": 2}, "4,0", "4,1", "4,2", "4,3", {"x": 0.25, "w": 2.25}, "4,4", "4,5", "4,6", "4,7", "4,8", "4,9", "4,10", "10,0", "10,1", "10,2", "10,3", {"w": 2.75}, "10,4", {"x": 1.25}, "10,8"],
    [{"x": 1, "w": 2}, "5,1", "5,3", {"x": 0.25, "w": 1.25}, "5,4", {"w": 1.25}, "5,5", {"w": 1.25}, "5,6", {"w": 1.25}, "5,7", {"w": 3}, "5,8", {"w": 1.25}, "11,0", "11,1", {"w": 1.25}, "11,2", "11,3", {"w": 1.25}, "11,4", {"w": 1.25}, "11,5", {"x": 0.25}, "11,7", "11,8", "11,9"],
]


def mm(v):
    """Fusion 360 API internal units are ALWAYS centimeters (1 mm = 0.1 cm)."""
    return v * 0.1


def val(v_mm):
    return adsk.core.ValueInput.createByReal(mm(v_mm))


def pt3(x_mm, y_mm, z_mm=0.0):
    return adsk.core.Point3D.create(mm(x_mm), mm(y_mm), mm(z_mm))


def draw_closed_pts(sk, pts_mm):
    """Draw an exact closed polygon sharing SketchPoint instances so Fusion forms a guaranteed Profile."""
    sk.isComputeDeferred = True
    spts = [sk.sketchPoints.add(pt3(x, y)) for x, y in pts_mm]
    lines = sk.sketchCurves.sketchLines
    n = len(spts)
    for i in range(n):
        lines.addByTwoPoints(spts[i], spts[(i + 1) % n])
    sk.isComputeDeferred = False


def draw_rounded_rect(sk, x0, y0, x1, y1, r=0.0):
    sk.isComputeDeferred = True
    lines = sk.sketchCurves.sketchLines
    if r <= 0.0:
        lines.addTwoPointRectangle(pt3(x0, y0), pt3(x1, y1))
    else:
        arcs = sk.sketchCurves.sketchArcs
        spts = [
            sk.sketchPoints.add(pt3(x0 + r, y0)),
            sk.sketchPoints.add(pt3(x1 - r, y0)),
            sk.sketchPoints.add(pt3(x1, y0 + r)),
            sk.sketchPoints.add(pt3(x1, y1 - r)),
            sk.sketchPoints.add(pt3(x1 - r, y1)),
            sk.sketchPoints.add(pt3(x0 + r, y1)),
            sk.sketchPoints.add(pt3(x0, y1 - r)),
            sk.sketchPoints.add(pt3(x0, y0 + r)),
        ]
        lines.addByTwoPoints(spts[0], spts[1])
        lines.addByTwoPoints(spts[2], spts[3])
        lines.addByTwoPoints(spts[4], spts[5])
        lines.addByTwoPoints(spts[6], spts[7])
        s45 = r * math.sqrt(0.5)
        arcs.addByThreePoints(spts[1], pt3(x1 - r + s45, y0 + r - s45), spts[2])
        arcs.addByThreePoints(spts[3], pt3(x1 - r + s45, y1 - r + s45), spts[4])
        arcs.addByThreePoints(spts[5], pt3(x0 + r - s45, y1 - r + s45), spts[6])
        arcs.addByThreePoints(spts[7], pt3(x0 + r - s45, y0 + r - s45), spts[0])
    sk.isComputeDeferred = False


def extrude_all_profiles(root, sk, z_start_mm, dist_mm, op, target_bodies=None):
    profs = adsk.core.ObjectCollection.create()
    for i in range(sk.profiles.count):
        profs.add(sk.profiles.item(i))
    extrudes = root.features.extrudeFeatures
    ext_in = extrudes.createInput(profs, op)
    if abs(z_start_mm) > 1e-6:
        ext_in.startExtent = adsk.fusion.OffsetStartDefinition.create(val(z_start_mm))
    direction = (
        adsk.fusion.ExtentDirections.PositiveExtentDirection
        if dist_mm >= 0
        else adsk.fusion.ExtentDirections.NegativeExtentDirection
    )
    ext_in.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(val(abs(dist_mm))), direction)
    if target_bodies:
        ext_in.participantBodies = target_bodies
    feat = extrudes.add(ext_in)
    sk.isVisible = False
    return feat


def parse_switches():
    switches = []
    y_u = 0.0
    for row in KLE_ROWS:
        x_u, w_u, h_u = 0.0, 1.0, 1.0
        for item in row:
            if isinstance(item, dict):
                y_u += item.get("y", 0.0)
                x_u += item.get("x", 0.0)
                w_u = item.get("w", 1.0)
                h_u = item.get("h", 1.0)
            else:
                switches.append(((x_u + w_u / 2.0) * U, -(y_u + h_u / 2.0) * U, w_u, h_u))
                x_u += w_u
                w_u, h_u = 1.0, 1.0
        y_u += 1.0
    return switches


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("请先在 Fusion 360 中打开一个空白设计文档！")
            return

        root = design.rootComponent
        xy = root.xYConstructionPlane
        sketches = root.sketches
        NEW_BODY = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        CUT = adsk.fusion.FeatureOperations.CutFeatureOperation

        # =====================================================================
        # 1. Build Top_Case
        # =====================================================================
        sk_outer = sketches.add(xy)
        draw_rounded_rect(sk_outer, -8.0, -D_KEY - 10.0, W_KEY + 8.0, 13.0, r=4.0)
        top_feat = extrude_all_profiles(root, sk_outer, -0.75, +7.25, NEW_BODY)
        top_body = top_feat.bodies.item(0)
        top_body.name = "Top_Case"

        # Inner float clearance (-0.75 -> +0.50)
        sk_cav = sketches.add(xy)
        draw_rounded_rect(sk_cav, -1.0, -D_KEY - 1.0, W_KEY + 1.0, 5.75, r=2.0)
        extrude_all_profiles(root, sk_cav, -0.75, +1.25, CUT, [top_body])

    # 12 Gasket upper pockets (-0.75 -> +1.40; rear starts at +1.05 so F-row windows stay razor-clean!)
        sk_gasket = sketches.add(xy)
        for tx in TAB_XS:
            draw_rounded_rect(sk_gasket, tx - 9.0, 1.05, tx + 9.0, 5.25, r=0.5)
            draw_rounded_rect(sk_gasket, tx - 9.0, -D_KEY - 5.25, tx + 9.0, -D_KEY - 1.05, r=0.5)
        extrude_all_profiles(root, sk_gasket, -0.75, +2.15, CUT, [top_body])

        # All keycap windows + far-left Knob circle + right OLED window
        sk_wins = sketches.add(xy)
        c = 0.75
        draw_rounded_rect(sk_wins, 0 - c, -6.25 * U - c, 4 * U + c, -1.25 * U + c, r=1.5)
        draw_rounded_rect(sk_wins, 4.25 * U - c, -6.25 * U - c, 19.25 * U + c, -1.25 * U + c, r=1.5)
        for x0_u, x1_u in [(4.25, 5.25), (6.25, 10.25), (10.75, 14.75), (15.25, 19.25)]:
            draw_rounded_rect(sk_wins, x0_u * U - c, -1.0 * U - c, x1_u * U + c, 0.0 + c, r=1.5)
        draw_rounded_rect(sk_wins, 19.5 * U - c, -1.0 * U - c, 22.5 * U + c, 0.0 + c, r=1.5)
        draw_rounded_rect(sk_wins, 19.5 * U - c, -3.25 * U - c, 22.5 * U + c, -1.25 * U + c, r=1.5)
        ax0, ax1 = 19.5 * U - c, 22.5 * U + c
        ux0, ux1 = 20.5 * U - c, 21.5 * U + c
        ay_top, ay_mid, ay_bot = -4.25 * U + c, -5.25 * U + c, -6.25 * U - c
        draw_closed_pts(sk_wins, [
            (ux0, ay_top), (ux1, ay_top), (ux1, ay_mid), (ax1, ay_mid),
            (ax1, ay_bot), (ax0, ay_bot), (ax0, ay_mid), (ux0, ay_mid),
        ])
        sk_wins.sketchCurves.sketchCircles.addByCenterRadius(pt3(KNOB_CX, KNOB_CY), mm(11.75))
        draw_rounded_rect(sk_wins, OLED_CX - 13.0, OLED_CY - 4.5, OLED_CX + 13.0, OLED_CY + 4.5, r=1.5)
        extrude_all_profiles(root, sk_wins, -0.75, +9.00, CUT, [top_body])

        # OLED acrylic lens top recess (+6.50 -> -1.50) & bottom PCB pocket (-0.75 -> +4.55)
        sk_oled_top = sketches.add(xy)
        draw_rounded_rect(sk_oled_top, OLED_CX - 16.0, OLED_CY - 6.5, OLED_CX + 16.0, OLED_CY + 6.5, r=1.5)
        extrude_all_profiles(root, sk_oled_top, +6.50, -1.50, CUT, [top_body])

        sk_oled_bot = sketches.add(xy)
        draw_rounded_rect(sk_oled_bot, OLED_CX - 19.5, OLED_CY - 7.0, OLED_CX + 19.5, OLED_CY + 7.0, r=1.0)
        extrude_all_profiles(root, sk_oled_bot, -0.75, +4.55, CUT, [top_body])

        # 10 M2.5 heat-set insert blind holes (-0.75 -> +5.00; front area above arrows stays clean!)
        sk_ins = sketches.add(xy)
        for sx, sy in SCREW_CENTERS:
            sk_ins.sketchCurves.sketchCircles.addByCenterRadius(pt3(sx, sy), mm(1.725))
        extrude_all_profiles(root, sk_ins, -0.75, +5.00, CUT, [top_body])

        # =====================================================================
        # 2. Build Bottom_Case
        # =====================================================================
        bot_feat = extrude_all_profiles(root, sk_outer, -0.75, -37.25, NEW_BODY)
        bot_body = bot_feat.bodies.item(0)
        bot_body.name = "Bottom_Case"

        # Main PCB cavity (-0.75 -> -9.60)
        extrude_all_profiles(root, sk_cav, -0.75, -8.85, CUT, [bot_body])
        # 12 Gasket lower pockets (-0.75 -> -2.90)
        extrude_all_profiles(root, sk_gasket, -0.75, -2.15, CUT, [bot_body])

        # Battery pocket (-9.60 -> -15.60) + rear 30 x 10 mm wire & JST-PH connector relief channel!
        sk_batt = sketches.add(xy)
        draw_closed_pts(sk_batt, [
            (140.0, -75.0), (290.0, -75.0), (290.0, -5.0),
            (265.0, -5.0), (265.0, 4.5), (235.0, 4.5), (235.0, -5.0),
            (140.0, -5.0),
        ])
        extrude_all_profiles(root, sk_batt, -9.60, -6.00, CUT, [bot_body])

        # Rear centered USB-C port ONLY + generous 16x8.4x5.5 mm outer plug shroud pocket (clean Gasket clearance!)
        sk_ports = sketches.add(xy)
        draw_rounded_rect(sk_ports, X_MID - 4.80, 5.0, X_MID + 4.80, 14.0)
        extrude_all_profiles(root, sk_ports, -10.00, +4.40, CUT, [bot_body])

        sk_shroud = sketches.add(xy)
        draw_rounded_rect(sk_shroud, X_MID - 8.00, 7.50, X_MID + 8.00, 14.0)
        extrude_all_profiles(root, sk_shroud, -12.00, +8.40, CUT, [bot_body])

        # Large power/mode switch moved to LEFT side wall (14x4.4 mm slot + 18x8.4x3.5 mm slider track)
        sk_lsw = sketches.add(xy)
        draw_rounded_rect(sk_lsw, -9.0, -29.0, 0.0, -15.0)
        extrude_all_profiles(root, sk_lsw, -10.00, +4.40, CUT, [bot_body])

        sk_lsw_rec = sketches.add(xy)
        draw_rounded_rect(sk_lsw_rec, -9.0, -31.0, -4.5, -13.0)
        extrude_all_profiles(root, sk_lsw_rec, -12.00, +8.40, CUT, [bot_body])

        # Hidden rear-right 2.4G USB Dongle magnetic slide-in garage (16 x 8 x 24 mm deep, below PCB cavity!)
        sk_rear_dongle = sketches.add(xy)
        draw_rounded_rect(sk_rear_dongle, 392.0, -11.0, 408.0, 14.0)
        extrude_all_profiles(root, sk_rear_dongle, -21.00, +8.00, CUT, [bot_body])

        # 10 M2.5 screw through-holes & uniform Z=-6.00 counterbores (all use M2.5x8mm screws!)
        sk_thru = sketches.add(xy)
        for sx, sy in SCREW_CENTERS:
            sk_thru.sketchCurves.sketchCircles.addByCenterRadius(pt3(sx, sy), mm(1.40))
        extrude_all_profiles(root, sk_thru, -0.75, -38.00, CUT, [bot_body])

        sk_cbore = sketches.add(xy)
        for sx, sy in SCREW_CENTERS:
            sk_cbore.sketchCurves.sketchCircles.addByCenterRadius(pt3(sx, sy), mm(2.75))
        extrude_all_profiles(root, sk_cbore, -6.00, -33.00, CUT, [bot_body])

        # =====================================================================
        # 3. Build Plate_FR4 (1.5 mm) & PCB_Ref (1.6 mm)
        # =====================================================================
        sk_plate_out = sketches.add(xy)
        p_pts = [(0.0, -D_KEY)]
        for tx in TAB_XS:
            p_pts.extend([(tx - TAB_W / 2, -D_KEY), (tx - TAB_W / 2, -D_KEY - TAB_EXT),
                          (tx + TAB_W / 2, -D_KEY - TAB_EXT), (tx + TAB_W / 2, -D_KEY)])
        p_pts.extend([(W_KEY, -D_KEY), (W_KEY, 0.0)])
        for tx in reversed(TAB_XS):
            p_pts.extend([(tx + TAB_W / 2, 0.0), (tx + TAB_W / 2, TAB_EXT),
                          (tx - TAB_W / 2, TAB_EXT), (tx - TAB_W / 2, 0.0)])
        p_pts.append((0.0, 0.0))
        draw_closed_pts(sk_plate_out, p_pts)
        plate_feat = extrude_all_profiles(root, sk_plate_out, 0.0, -1.50, NEW_BODY)
        plate_body = plate_feat.bodies.item(0)
        plate_body.name = "Plate_FR4"

        sk_sw = sketches.add(xy)
        sk_sw.isComputeDeferred = True
        lines = sk_sw.sketchCurves.sketchLines
        for cx, cy, wu, hu in parse_switches():
            lines.addTwoPointRectangle(pt3(cx - 7.0, cy - 7.0), pt3(cx + 7.0, cy + 7.0))
        sk_sw.sketchCurves.sketchCircles.addByCenterRadius(pt3(KNOB_CX, KNOB_CY), mm(7.50))
        lines.addTwoPointRectangle(pt3(OLED_CX - 19.5, OLED_CY - 7.0), pt3(OLED_CX + 19.5, OLED_CY + 7.0))
        sk_sw.isComputeDeferred = False
        extrude_all_profiles(root, sk_sw, 0.50, -3.00, CUT, [plate_body])

        sk_pcb = sketches.add(xy)
        draw_rounded_rect(sk_pcb, 0.0, -D_KEY, W_KEY, 5.0, r=2.0)
        pcb_feat = extrude_all_profiles(root, sk_pcb, -5.00, -1.60, NEW_BODY)
        pcb_body = pcb_feat.bodies.item(0)
        pcb_body.name = "PCB_Ref"

        # =====================================================================
        # 4. Rotate all 4 bodies +6.0 deg around X-axis & slice flat bottom at Z=-26.50 mm!
        # =====================================================================
        bodies_col = adsk.core.ObjectCollection.create()
        for b in (top_body, bot_body, plate_body, pcb_body):
            bodies_col.add(b)
        rot_mat = adsk.core.Matrix3D.create()
        rot_mat.setToRotation(
            math.radians(6.0),
            adsk.core.Vector3D.create(1.0, 0.0, 0.0),
            adsk.core.Point3D.create(0.0, 0.0, 0.0),
        )
        move_feats = root.features.moveFeatures
        move_feats.add(move_feats.createInput(bodies_col, rot_mat))

        planes = root.constructionPlanes
        p_in = planes.createInput()
        p_in.setByOffset(xy, val(-26.50))
        desk_plane = planes.add(p_in)
        desk_plane.isVisible = False

        splits = root.features.splitBodyFeatures
        split_feat = splits.add(splits.createInput(bot_body, desk_plane, True))
        # Remove the lower scrap wedge below Z = -26.50 mm
        for i in range(split_feat.bodies.count):
            b = split_feat.bodies.item(i)
            if b.boundingBox.minPoint.z < mm(-26.80):
                root.features.removeFeatures.add(b)
                break

        app.activeViewport.fit()
        ui.messageBox(
            "SP108 一体式键盘 3D 模型自动构建完成！\n\n"
            "已生成 4 个精确实体：\n"
            "• Top_Case（上壳：最左上旋钮 + 右侧 OLED，正面方向键上方整洁无开槽）\n"
            "• Bottom_Case（6° 倾角底壳：后壁纯正中 USB-C + 左侧大号三段开关 + 右后隐藏 2.4G 仓 + 带走线槽电池仓）\n"
            "• Plate_FR4（1.5mm Gasket 定位板）\n"
            "• PCB_Ref（1.6mm 参考电路板）"
        )
    except Exception:
        if ui:
            ui.messageBox("脚本运行出错:\n{}".format(traceback.format_exc()))
