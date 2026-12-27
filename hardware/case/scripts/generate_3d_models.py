"""
Pure-Python 3D Solid Mesh Generator for SP108 Keyboard Enclosure & Plate.
Outputs:
  1. sp108_top_case.stl       - Binary STL (watertight 2-manifold, ready for 3D printing)
  2. sp108_bottom_case.stl    - Binary STL (6-deg wedge with flat bottom on Z=0, USB-C & switch ports, battery bay)
  3. sp108_plate.stl          - Binary STL (1.5 mm FR4 plate with 108 switch/stab cutouts + 12 Gasket tabs)
  4. sp108_3d_preview.html    - Zero-dependency offline interactive 3D WebGL viewer (rotate/zoom/explode/hide parts)
"""
import json
import math
import os
import struct

from generate_reference_dxf import (
    D_KEY, KNOB_CX, KNOB_CY, OLED_CX, OLED_CY, TAB_EXT, TAB_W, TAB_XS, U, W_KEY, X_MID, parse_switches
)

# ---------------------------------------------------------------------------
# 2D Polygon Builders (CCW = outer boundary, CW = hole)
# ---------------------------------------------------------------------------

def signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def ensure_ccw(pts):
    return list(pts) if signed_area(pts) > 0 else list(reversed(pts))


def ensure_cw(pts):
    return list(pts) if signed_area(pts) < 0 else list(reversed(pts))


def poly_circle(cx, cy, r, segs=36):
    return [(cx + r * math.cos(2 * math.pi * i / segs),
             cy + r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]


def poly_rect(x0, y0, x1, y1, r=0.0, arc_segs=6):
    if r <= 0.0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    corners = [
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
        (x1 - r, y0 + r, 1.5 * math.pi, 2.0 * math.pi),
        (x1 - r, y1 - r, 0.0, 0.5 * math.pi),
        (x0 + r, y1 - r, 0.5 * math.pi, math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(arc_segs + 1):
            a = a0 + (a1 - a0) * i / arc_segs
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def poly_switch_or_stab(cx, cy, w_u, h_u):
    if w_u < 2.0 and h_u < 2.0:
        return poly_rect(cx - 7.0, cy - 7.0, cx + 7.0, cy + 7.0)
    vertical = h_u >= 2.0
    span_u = h_u if vertical else w_u
    s = 19.05 if span_u >= 3.0 else 11.938
    hw, bw = 7.0, 2.3
    pad_in, pad_out = s - 3.325, s + 3.325
    pad_top, pad_bot = 6.25, -7.25
    local_pts = [
        (-hw, hw), (hw, hw), (hw, bw), (pad_in, bw),
        (pad_in, pad_top), (pad_out, pad_top), (pad_out, pad_bot), (pad_in, pad_bot),
        (pad_in, -bw), (hw, -bw), (hw, -hw), (-hw, -hw),
        (-hw, -bw), (-pad_in, -bw), (-pad_in, pad_bot), (-pad_out, pad_bot),
        (-pad_out, pad_top), (-pad_in, pad_top), (-pad_in, bw), (-hw, bw),
    ]
    pts = []
    for lu, lv in local_pts:
        pts.append((cx - lv, cy + lu) if vertical else (cx + lu, cy + lv))
    return ensure_ccw(pts)


# ---------------------------------------------------------------------------
# Polygon-with-Holes Ear-Clipping Triangulator (David Eberly Hole-Bridging)
# ---------------------------------------------------------------------------

def pt_in_tri_strict(p, a, b, c):
    px, py = p
    ax, ay = a
    bx, by = b
    cx, cy = c
    c1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    c2 = (cx - bx) * (py - by) - (cy - by) * (px - bx)
    c3 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx)
    # Points strictly inside or on boundary (excluding vertices equal to a,b,c checked by caller)
    return c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9


def cross2(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


# Irrational rotation angle so +X' ray never hits any polygon vertex or collinear horizontal/vertical edge!
_ANG = 0.1372948173
_CA, _SA = math.cos(_ANG), math.sin(_ANG)


def _rot(pt):
    return (pt[0] * _CA - pt[1] * _SA, pt[0] * _SA + pt[1] * _CA)


def _clean_loop(pts):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-8:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= 1e-8:
        out.pop()
    return out


def _seg_intersect_open(a, b, c, d):
    """Return True if segment a-b intersects segment c-d anywhere except shared endpoints."""
    if (abs(a[0]-c[0])<1e-8 and abs(a[1]-c[1])<1e-8) or (abs(a[0]-d[0])<1e-8 and abs(a[1]-d[1])<1e-8) or \
       (abs(b[0]-c[0])<1e-8 and abs(b[1]-c[1])<1e-8) or (abs(b[0]-d[0])<1e-8 and abs(b[1]-d[1])<1e-8):
        return False
    c1 = cross2(a, b, c)
    c2 = cross2(a, b, d)
    c3 = cross2(c, d, a)
    c4 = cross2(c, d, b)
    if (c1 > 1e-9 and c2 < -1e-9 or c1 < -1e-9 and c2 > 1e-9) and \
       (c3 > 1e-9 and c4 < -1e-9 or c3 < -1e-9 and c4 > 1e-9):
        return True
    # Collinear overlap check
    for p, q, r in ((a, b, c), (a, b, d), (c, d, a), (c, d, b)):
        if abs(cross2(p, q, r)) <= 1e-9:
            if min(p[0], q[0]) - 1e-8 <= r[0] <= max(p[0], q[0]) + 1e-8 and \
               min(p[1], q[1]) - 1e-8 <= r[1] <= max(p[1], q[1]) + 1e-8:
                return True
    return False


def _in_interior_cone(p_prev, p_cur, p_next, target):
    if cross2(p_prev, p_cur, p_next) >= 0:
        return cross2(p_prev, p_cur, target) > 1e-9 and cross2(p_cur, p_next, target) > 1e-9
    return not (cross2(p_cur, p_prev, target) >= -1e-9 and cross2(p_next, p_cur, target) >= -1e-9)


def bridge_hole_into_outer(outer_orig, hole_orig, other_holes=()):
    """Splice CW hole_orig into CCW outer_orig via guaranteed non-crossing direct visibility."""
    outer_r = [_rot(p) for p in outer_orig]
    hole_r = [_rot(p) for p in hole_orig]
    m_idx = max(range(len(hole_r)), key=lambda i: (hole_r[i][0], hole_r[i][1]))
    mx = hole_r[m_idx][0]
    m_pt = hole_orig[m_idx]
    hm = len(hole_orig)
    m_prev, m_next = hole_orig[(m_idx - 1) % hm], hole_orig[(m_idx + 1) % hm]

    n = len(outer_orig)
    # Candidate vertices to the right of M (plus fallback to all vertices sorted by distance)
    cands = sorted(range(n), key=lambda i: (0 if outer_r[i][0] >= mx - 1e-6 else 1,
                                            (outer_orig[i][0] - m_pt[0])**2 + (outer_orig[i][1] - m_pt[1])**2))
    bridge_idx = -1
    for i in cands:
        cand_pt = outer_orig[i]
        if math.hypot(cand_pt[0] - m_pt[0], cand_pt[1] - m_pt[1]) < 1e-8:
            continue
        # Never stack multiple bridges on the same vertex so every bridge sector stays simple!
        if sum(1 for p in outer_orig if abs(p[0] - cand_pt[0]) < 1e-8 and abs(p[1] - cand_pt[1]) < 1e-8) > 1:
            continue
        if not _in_interior_cone(outer_orig[(i - 1) % n], cand_pt, outer_orig[(i + 1) % n], m_pt):
            continue
        if not _in_interior_cone(m_prev, m_pt, m_next, cand_pt):
            continue
        # Verify segment m_pt -> cand_pt crosses NO edge of outer, hole, or other_holes
        blocked = False
        for k in range(n):
            if _seg_intersect_open(m_pt, cand_pt, outer_orig[k], outer_orig[(k + 1) % n]):
                blocked = True
                break
        if blocked:
            continue
        for k in range(hm):
            if _seg_intersect_open(m_pt, cand_pt, hole_orig[k], hole_orig[(k + 1) % hm]):
                blocked = True
                break
        if blocked:
            continue
        for oh in other_holes:
            om = len(oh)
            for k in range(om):
                if _seg_intersect_open(m_pt, cand_pt, oh[k], oh[(k + 1) % om]):
                    blocked = True
                    break
            if blocked:
                break
        if not blocked:
            bridge_idx = i
            break

    assert bridge_idx != -1, "No visible bridge vertex found for hole!"
    reordered_hole = hole_orig[m_idx:] + hole_orig[:m_idx] + [hole_orig[m_idx]]
    return outer_orig[:bridge_idx + 1] + reordered_hole + outer_orig[bridge_idx:]


def triangulate_region(outer, holes=()):
    """Return exact N-2 triangles [(p0, p1, p2), ...] preserving EVERY input boundary edge."""
    poly = ensure_ccw(_clean_loop(outer))
    if holes:
        cleaned_holes = [ensure_cw(_clean_loop(h)) for h in holes]
        sorted_holes = sorted(cleaned_holes, key=lambda h: max(_rot(p)[0] for p in h), reverse=True)
        for idx_h, h in enumerate(sorted_holes):
            poly = bridge_hole_into_outer(poly, h, sorted_holes[idx_h + 1:])

    pts = poly
    idxs = list(range(len(pts)))
    tris = []

    # Pass 1: conservative boundary-inclusive pt_in_tri; Pass 2: strict-interior pt_in_tri so shared bridge vertices don't block ears
    for strict_eps in (-1e-9, 1e-7):
        i = 0
        steps_since_clip = 0
        while len(idxs) > 3 and steps_since_clip < len(idxs):
            m = len(idxs)
            i0, i1, i2 = idxs[(i - 1) % m], idxs[i % m], idxs[(i + 1) % m]
            a, b, c = pts[i0], pts[i1], pts[i2]
            cr = cross2(a, b, c)
            if cr > 1e-10:
                is_ear = True
                for j in idxs:
                    if j in (i0, i1, i2):
                        continue
                    pj = pts[j]
                    if (abs(pj[0] - a[0]) < 1e-8 and abs(pj[1] - a[1]) < 1e-8) or \
                       (abs(pj[0] - b[0]) < 1e-8 and abs(pj[1] - b[1]) < 1e-8) or \
                       (abs(pj[0] - c[0]) < 1e-8 and abs(pj[1] - c[1]) < 1e-8):
                        continue
                    c1 = (b[0] - a[0]) * (pj[1] - a[1]) - (b[1] - a[1]) * (pj[0] - a[0])
                    c2 = (c[0] - b[0]) * (pj[1] - b[1]) - (c[1] - b[1]) * (pj[0] - b[0])
                    c3 = (a[0] - c[0]) * (pj[1] - c[1]) - (a[1] - c[1]) * (pj[0] - c[0])
                    if c1 >= strict_eps and c2 >= strict_eps and c3 >= strict_eps:
                        is_ear = False
                        break
                if is_ear:
                    tris.append((a, b, c))
                    idxs.pop(i % m)
                    steps_since_clip = 0
                    i = i % len(idxs)
                    continue
            i = (i + 1) % m
            steps_since_clip += 1

    if len(idxs) == 3:
        a, b, c = pts[idxs[0]], pts[idxs[1]], pts[idxs[2]]
        if not ((abs(a[0]-b[0])<1e-8 and abs(a[1]-b[1])<1e-8) or
                (abs(b[0]-c[0])<1e-8 and abs(b[1]-c[1])<1e-8) or
                (abs(c[0]-a[0])<1e-8 and abs(c[1]-a[1])<1e-8)):
            tris.append((a, b, c))
    return tris


# ---------------------------------------------------------------------------
# 3D Mesh Builder + Coordinate Transform (+6 deg tilt, flat desk at Z = 0)
# ---------------------------------------------------------------------------

THETA = math.radians(6.0)
COS_T = math.cos(THETA)
SIN_T = math.sin(THETA)
H_DESK = 26.50  # Lift so flat bottom sits cleanly at world Z = 0.000 mm!


def z_prime_desk(y):
    """Exact Z' coordinate that lands at Z_world = 0.000 mm after +6 deg tilt & +26.50 lift."""
    return (-H_DESK - y * SIN_T) / COS_T


def to_world(x, y, zp):
    yw = y * COS_T - zp * SIN_T
    zw = y * SIN_T + zp * COS_T + H_DESK
    return (x, yw, zw)


class Mesh3D:
    def __init__(self):
        self.tris = []  # list of (v0, v1, v2) in (x, y, z') local frame

    def add_cap(self, outer, holes, z_fn, facing_up=True):
        tris2d = triangulate_region(outer, holes)
        for a, b, c in tris2d:
            va = (a[0], a[1], z_fn(a[0], a[1]))
            vb = (b[0], b[1], z_fn(b[0], b[1]))
            vc = (c[0], c[1], z_fn(c[0], c[1]))
            if facing_up:
                self.tris.append((va, vb, vc))
            else:
                self.tris.append((va, vc, vb))

    def add_wall(self, loop_pts, z_lo_fn, z_hi_fn, outward_ccw=True):
        """Extrude vertical wall along loop_pts from z_lo to z_hi.
        If loop_pts is CCW and outward_ccw=True, normals point outward.
        If loop_pts is CCW and it's an inner hole, pass outward_ccw=False so normals point inward into hole."""
        pts = ensure_ccw(loop_pts)
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            b1 = (x1, y1, z_lo_fn(x1, y1))
            b2 = (x2, y2, z_lo_fn(x2, y2))
            t2 = (x2, y2, z_hi_fn(x2, y2))
            t1 = (x1, y1, z_hi_fn(x1, y1))
            if outward_ccw:
                self.tris.append((b1, b2, t2))
                self.tris.append((b1, t2, t1))
            else:
                self.tris.append((b1, t2, b2))
                self.tris.append((b1, t1, t2))

    def world_triangles(self):
        return [(to_world(*v0), to_world(*v1), to_world(*v2)) for v0, v1, v2 in self.tris]

    def verify_manifold(self, name):
        edge_counts = {}
        def quant(v):
            return (round(v[0], 4), round(v[1], 4), round(v[2], 4))
        for v0, v1, v2 in self.tris:
            q0, q1, q2 = quant(v0), quant(v1), quant(v2)
            if q0 == q1 or q1 == q2 or q2 == q0:
                continue
            for u_v, w_v in ((q0, q1), (q1, q2), (q2, q0)):
                edge_counts[(u_v, w_v)] = edge_counts.get((u_v, w_v), 0) + 1
        unmatched = 0
        over = 0
        for (u_v, w_v), cnt in edge_counts.items():
            if cnt != 1:
                over += 1
            if edge_counts.get((w_v, u_v), 0) != cnt:
                unmatched += 1
        print(f"[{name}] triangles={len(self.tris)}, unmatched_directed_edges={unmatched}, duplicate_directed={over}")
        return unmatched == 0

    def save_binary_stl(self, path):
        wtris = self.world_triangles()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            header = b"SP108 Parametric CAD Solid (mm)" + b"\0" * (80 - 31)
            f.write(header)
            f.write(struct.pack("<I", len(wtris)))
            for a, b, c in wtris:
                ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                f.write(struct.pack("<12fH",
                                    nx / ln, ny / ln, nz / ln,
                                    a[0], a[1], a[2],
                                    b[0], b[1], b[2],
                                    c[0], c[1], c[2], 0))


# ---------------------------------------------------------------------------
# Build the 3 Solids: Plate_FR4, Top_Case, Bottom_Case
# ---------------------------------------------------------------------------

SCREW_CENTERS = [
    (78.00, 9.35), (150.00, 9.35), (278.625, 9.35), (350.625, 9.35),
    (78.00, -D_KEY - 5.50), (150.00, -D_KEY - 5.50), (278.625, -D_KEY - 5.50), (350.625, -D_KEY - 5.50),
    (-4.50, -D_KEY / 2.0), (W_KEY + 4.50, -D_KEY / 2.0),
]


def build_plate_mesh(switches):
    m = Mesh3D()
    # CCW outline of plate with 12 tabs: start bottom-left (0, -D_KEY) -> bottom tabs (+X) -> right -> top tabs (-X)
    outer = [(0.0, -D_KEY)]
    for tx in TAB_XS:
        outer.extend([
            (tx - TAB_W / 2, -D_KEY),
            (tx - TAB_W / 2, -D_KEY - TAB_EXT),
            (tx + TAB_W / 2, -D_KEY - TAB_EXT),
            (tx + TAB_W / 2, -D_KEY),
        ])
    outer.extend([(W_KEY, -D_KEY), (W_KEY, 0.0)])
    for tx in reversed(TAB_XS):
        outer.extend([
            (tx + TAB_W / 2, 0.0),
            (tx + TAB_W / 2, TAB_EXT),
            (tx - TAB_W / 2, TAB_EXT),
            (tx - TAB_W / 2, 0.0),
        ])
    outer.append((0.0, 0.0))
    outer = ensure_ccw(outer)

    holes = [poly_switch_or_stab(s["cx"], s["cy"], s["w_u"], s["h_u"]) for s in switches]
    holes.append(poly_rect(OLED_CX - 19.5, OLED_CY - 7.0, OLED_CX + 19.5, OLED_CY + 7.0, r=1.0))
    holes.append(poly_circle(KNOB_CX, KNOB_CY, 7.5, segs=32))

    zlo = lambda x, y: -1.50
    zhi = lambda x, y: 0.00
    m.add_cap(outer, holes, zlo, facing_up=False)
    m.add_cap(outer, holes, zhi, facing_up=True)
    m.add_wall(outer, zlo, zhi, outward_ccw=True)
    for h in holes:
        m.add_wall(h, zlo, zhi, outward_ccw=False)
    return m


def cavity_with_gasket_notches():
    """CCW inner cavity polygon (-1..W_KEY+1, -D_KEY-1..+5.75) merged with 6 front Gasket pockets (-D_KEY-5.25)."""
    x0, x1 = -1.0, W_KEY + 1.0
    y0, y1 = -D_KEY - 1.0, 5.75
    pts = [(x0, y0)]
    for tx in TAB_XS:
        pts.extend([
            (tx - 9.0, y0),
            (tx - 9.0, -D_KEY - 5.25),
            (tx + 9.0, -D_KEY - 5.25),
            (tx + 9.0, y0),
        ])
    pts.extend([(x1, y0), (x1, y1), (x0, y1)])
    return ensure_ccw(pts)


def build_top_case_mesh():
    m = Mesh3D()
    case_outer = poly_rect(-8.0, -D_KEY - 10.0, W_KEY + 8.0, 13.0, r=4.0, arc_segs=8)
    cav_gasket = cavity_with_gasket_notches()
    inserts = [poly_circle(sx, sy, 1.725, segs=20) for sx, sy in SCREW_CENTERS]

    # Key windows + knob + OLED shapes
    c = 0.75
    key_wins = [
        poly_rect(0 - c, -6.25 * U - c, 4 * U + c, -1.25 * U + c, r=1.5),
        poly_rect(4.25 * U - c, -6.25 * U - c, 19.25 * U + c, -1.25 * U + c, r=1.5),
        poly_rect(19.5 * U - c, -1.0 * U - c, 22.5 * U + c, 0.0 + c, r=1.5),
        poly_rect(19.5 * U - c, -3.25 * U - c, 22.5 * U + c, -1.25 * U + c, r=1.5),
    ]
    for x0_u, x1_u in [(4.25, 5.25), (6.25, 10.25), (10.75, 14.75), (15.25, 19.25)]:
        key_wins.append(poly_rect(x0_u * U - c, -1.0 * U - c, x1_u * U + c, 0.0 + c, r=1.5))
    # Arrow merged T
    ax0, ax1 = 19.5 * U - c, 22.5 * U + c
    ux0, ux1 = 20.5 * U - c, 21.5 * U + c
    ay_top, ay_mid, ay_bot = -4.25 * U + c, -5.25 * U + c, -6.25 * U - c
    key_wins.append(ensure_ccw([
        (ux0, ay_top), (ux1, ay_top), (ux1, ay_mid), (ax1, ay_mid),
        (ax1, ay_bot), (ax0, ay_bot), (ax0, ay_mid), (ux0, ay_mid),
    ]))

    knob_hole = poly_circle(KNOB_CX, KNOB_CY, 11.75, segs=36)
    oled_mod = poly_rect(OLED_CX - 19.5, OLED_CY - 7.0, OLED_CX + 19.5, OLED_CY + 7.0, r=1.0)
    oled_win = poly_rect(OLED_CX - 13.0, OLED_CY - 4.5, OLED_CX + 13.0, OLED_CY + 4.5, r=1.5)
    oled_lens = poly_rect(OLED_CX - 16.0, OLED_CY - 6.5, OLED_CX + 16.0, OLED_CY + 6.5, r=1.5)

    # 12 Gasket pockets (strictly inside cav_gasket by 0.05 mm margin for clean nesting!)
    gaskets = []
    for tx in TAB_XS:
        gaskets.append(poly_rect(tx - 8.95, 1.05, tx + 8.95, 5.25))
        gaskets.append(poly_rect(tx - 8.95, -D_KEY - 5.20, tx + 8.95, -D_KEY - 1.05))

    zc = lambda val: (lambda x, y: val)

    # Outer perimeter wall (-0.75 -> +6.50)
    m.add_wall(case_outer, zc(-0.75), zc(6.50), outward_ccw=True)

    # Bottom split face at -0.75 (-Z)
    m.add_cap(case_outer, [cav_gasket] + inserts, zc(-0.75), facing_up=False)

    # Inner cavity wall (-0.75 -> +0.50) + ceiling at +0.50 (-Z)
    m.add_wall(cav_gasket, zc(-0.75), zc(0.50), outward_ccw=False)
    holes_at_050 = key_wins + [knob_hole, oled_mod] + gaskets
    m.add_cap(cav_gasket, holes_at_050, zc(0.50), facing_up=False)

    # Gasket upper pockets (+0.50 -> +1.40) + 12 ceilings at +1.40 (-Z)
    for g in gaskets:
        m.add_wall(g, zc(0.50), zc(1.40), outward_ccw=False)
        m.add_cap(g, [], zc(1.40), facing_up=False)

    # 10 M2.5 heat-set blind holes (-0.75 -> +4.25) + ceilings at +4.25 (-Z)
    for ins in inserts:
        m.add_wall(ins, zc(-0.75), zc(4.25), outward_ccw=False)
        m.add_cap(ins, [], zc(4.25), facing_up=False)

    # Through windows (+0.50 -> +6.50)
    for kw in key_wins + [knob_hole]:
        m.add_wall(kw, zc(0.50), zc(6.50), outward_ccw=False)

    # Stepped OLED: (+0.50 -> +3.80 oled_mod) -> (+3.80 -> +5.00 oled_win) -> (+5.00 -> +6.50 oled_lens)
    m.add_wall(oled_mod, zc(0.50), zc(3.80), outward_ccw=False)
    m.add_cap(oled_mod, [oled_win], zc(3.80), facing_up=False)
    m.add_wall(oled_win, zc(3.80), zc(5.00), outward_ccw=False)
    m.add_cap(oled_lens, [oled_win], zc(5.00), facing_up=True)
    m.add_wall(oled_lens, zc(5.00), zc(6.50), outward_ccw=False)

    # Top bezel face at +6.50 (+Z) — clean solid bezel above right arrow keys!
    m.add_cap(case_outer, key_wins + [knob_hole, oled_lens], zc(6.50), facing_up=True)
    return m


def build_bottom_case_mesh():
    """Build Bottom Case with 6-deg flat desk floor, battery bay, Gasket shelves, M2.5 counterbores,
    and rear USB-C + Mode Switch cutouts."""
    m = Mesh3D()
    zc = lambda val: (lambda x, y: val)
    z_desk = lambda x, y: z_prime_desk(y)

    # Outer polygon: standard CASE_OUTER, and in Z=[-10.10, -6.30] we indent rear ports?
    # Even cleaner: keep CASE_OUTER intact around perimeter except split rear wall with USB-C & Mode Switch slots
    # Wait: an enclosed tunnel or top-open U-slot? No, USB-C is a closed rectangular/oval window in the rear wall
    # Z' in [-10.10, -6.30]! Let's build Bottom_Case cleanly across Z-bands so the rear wall has a genuine CLOSED
    # bridge above Z' = -6.30 (-6.30..-0.75 is solid rear wall!) and solid wall below Z' = -10.10!
    case_outer = poly_rect(-8.0, -D_KEY - 10.0, W_KEY + 8.0, 13.0, r=4.0, arc_segs=8)
    main_cav = poly_rect(-1.0, -D_KEY - 1.0, W_KEY + 1.0, 5.75, r=2.0, arc_segs=6)
    cav_gasket = cavity_with_gasket_notches()
    # Battery pocket (150 x 70 mm) + 30 x 9.5 mm rear wire & JST-PH connector relief channel!
    batt = ensure_ccw([
        (140.0, -75.0), (290.0, -75.0), (290.0, -5.0),
        (265.0, -5.0), (265.0, 4.5), (235.0, 4.5), (235.0, -5.0),
        (140.0, -5.0),
    ])

    cbore_holes = [poly_circle(sx, sy, 2.75, segs=24) for sx, sy in SCREW_CENTERS]
    thru_holes = [poly_circle(sx, sy, 1.40, segs=20) for sx, sy in SCREW_CENTERS]

    # Port band Z' in [-10.00, -5.60] & Outer Shroud / Slider Track band Z' in [-12.00, -3.60]:
    # 1) Rear wall center ONLY: USB-C inner slot (9.6x4.4mm) + outer plug shroud pocket (16x8.4x5.5mm deep!)
    # 2) Left side wall: Large switch inner slot (14x4.4mm) + outer slider track (18x8.4x3.5mm deep)
    usb_x0, usb_x1 = X_MID - 4.80, X_MID + 4.80
    shroud_x0, shroud_x1 = X_MID - 8.00, X_MID + 8.00
    lsw_y0, lsw_y1 = -29.0, -15.0
    lsw_rec_y0, lsw_rec_y1 = -31.0, -13.0
    dg_x0, dg_x1 = 392.0, 408.0  # Hidden rear-right USB dongle magnetic garage!

    def arc_pts(cx, cy, r, a0, a1, segs=6):
        return [(cx + r * math.cos(a0 + (a1 - a0) * i / segs),
                 cy + r * math.sin(a0 + (a1 - a0) * i / segs)) for i in range(segs + 1)]

    # Outer closed loop for Z <= -12.00 and Z >= -3.60 (with split points at shroud & lsw_rec!)
    tl_outer_full = [(shroud_x0, 13.0)] + arc_pts(-4.0, 9.0, 4.0, 0.5 * math.pi, math.pi) + [(-8.0, lsw_rec_y1)]
    main_outer_full = (
        [(-8.0, lsw_rec_y0)]
        + arc_pts(-4.0, -D_KEY - 6.0, 4.0, math.pi, 1.5 * math.pi)
        + arc_pts(W_KEY + 4.0, -D_KEY - 6.0, 4.0, 1.5 * math.pi, 2.0 * math.pi)
        + arc_pts(W_KEY + 4.0, 9.0, 4.0, 0.0, 0.5 * math.pi)
        + [(dg_x1, 13.0), (dg_x0, 13.0), (shroud_x1, 13.0)]
    )
    exact_outer = ensure_ccw(tl_outer_full + main_outer_full)

    # Indented outer chains for Z in [-12.00, -3.60] (carving rear USB-C plug pocket & left slider track!)
    tl_outer_ind = (
        [(usb_x0, 7.50), (shroud_x0, 7.50)]
        + tl_outer_full
        + [(-4.50, lsw_rec_y1), (-4.50, lsw_y1)]
    )
    main_outer_ind = (
        [(-4.50, lsw_y0), (-4.50, lsw_rec_y0)]
        + main_outer_full
        + [(shroud_x1, 7.50), (usb_x1, 7.50)]
    )
    outer_indented = ensure_ccw(tl_outer_ind + main_outer_ind)

    # Inner cavity CW chains matching tl_outer_ind & main_outer_ind across the [-10.00, -5.60] port band
    tl_cav = [(-1.0, lsw_y1)] + arc_pts(1.0, 3.75, 2.0, math.pi, 0.5 * math.pi) + [(usb_x0, 5.75)]
    main_cav_cw = (
        [(usb_x1, 5.75)]
        + arc_pts(W_KEY - 1.0, 3.75, 2.0, 0.5 * math.pi, 0.0)
        + arc_pts(W_KEY - 1.0, -D_KEY + 1.0, 2.0, 2.0 * math.pi, 1.5 * math.pi)
        + [pt for tx in reversed(TAB_XS) for pt in ((tx + 9.0, -D_KEY - 1.0), (tx - 9.0, -D_KEY - 1.0))]
        + arc_pts(1.0, -D_KEY + 1.0, 2.0, 1.5 * math.pi, math.pi)
        + [(-1.0, lsw_y0)]
    )
    tl_piece = ensure_ccw(tl_outer_ind + tl_cav)
    main_piece = ensure_ccw(main_outer_ind + main_cav_cw)

    usb_shroud_rect = ensure_ccw([
        (shroud_x0, 7.50), (usb_x0, 7.50), (usb_x1, 7.50),
        (shroud_x1, 7.50), (shroud_x1, 13.0), (shroud_x0, 13.0),
    ])
    lsw_track_rect = ensure_ccw([
        (-8.0, lsw_rec_y0), (-4.50, lsw_rec_y0), (-4.50, lsw_y0),
        (-4.50, lsw_y1), (-4.50, lsw_rec_y1), (-8.0, lsw_rec_y1),
    ])
    usb_tunnel_rect = ensure_ccw([(usb_x0, 5.75), (usb_x1, 5.75), (usb_x1, 7.50), (usb_x0, 7.50)])
    lsw_tunnel_rect = ensure_ccw([(-4.50, lsw_y0), (-1.0, lsw_y0), (-1.0, lsw_y1), (-4.50, lsw_y1)])
    dg_tunnel_rect = ensure_ccw([(dg_x0, -11.0), (dg_x1, -11.0), (dg_x1, 13.0), (dg_x0, 13.0)])

    exact_cav = ensure_ccw(list(reversed(tl_cav)) + list(reversed(main_cav_cw)))

    def build_exact_cav_gasket():
        pts = (
            arc_pts(1.0, 3.75, 2.0, 0.5 * math.pi, math.pi)
            + [(-1.0, lsw_y1), (-1.0, lsw_y0)]
            + arc_pts(1.0, -D_KEY + 1.0, 2.0, math.pi, 1.5 * math.pi)
            + [pt for tx in TAB_XS for pt in ((tx - 9.0, -D_KEY - 1.0), (tx - 9.0, -D_KEY - 5.25),
                                              (tx + 9.0, -D_KEY - 5.25), (tx + 9.0, -D_KEY - 1.0))]
            + arc_pts(W_KEY - 1.0, -D_KEY + 1.0, 2.0, 1.5 * math.pi, 2.0 * math.pi)
            + arc_pts(W_KEY - 1.0, 3.75, 2.0, 0.0, 0.5 * math.pi)
            + [(usb_x1, 5.75), (usb_x0, 5.75)]
        )
        return ensure_ccw(pts)

    exact_cav_gasket = build_exact_cav_gasket()
    front_gasket_floors = [
        ensure_ccw([(tx - 9.0, -D_KEY - 5.25), (tx + 9.0, -D_KEY - 5.25),
                    (tx + 9.0, -D_KEY - 1.0), (tx - 9.0, -D_KEY - 1.0)])
        for tx in TAB_XS
    ]

    # 1. Flat desk bottom face at z_desk (-Z)
    m.add_cap(exact_outer, cbore_holes, z_desk, facing_up=False)

    # 2. Slab 1: z_desk -> -12.00 outer wall with hidden rear-right USB dongle tunnel (-21..-13, zero T-junctions!)
    n_eo = len(exact_outer)
    for i in range(n_eo):
        p1, p2 = exact_outer[i], exact_outer[(i + 1) % n_eo]
        zd1, zd2 = z_desk(p1[0], p1[1]), z_desk(p2[0], p2[1])
        if abs(p1[1] - 13.0) < 1e-6 and abs(p2[1] - 13.0) < 1e-6 and abs(p1[0] - dg_x1) < 1e-6 and abs(p2[0] - dg_x0) < 1e-6:
            for zlo, zhi in ((zd1, -21.00), (-13.00, -12.00)):
                m.tris.extend([
                    ((p1[0], p1[1], zlo), (p2[0], p2[1], zlo), (p2[0], p2[1], zhi)),
                    ((p1[0], p1[1], zlo), (p2[0], p2[1], zhi), (p1[0], p1[1], zhi)),
                ])
            for a_pt, b_pt in (((dg_x1, 13.0), (dg_x1, -11.0)), ((dg_x1, -11.0), (dg_x0, -11.0)), ((dg_x0, -11.0), (dg_x0, 13.0))):
                m.tris.extend([
                    ((a_pt[0], a_pt[1], -21.00), (b_pt[0], b_pt[1], -21.00), (b_pt[0], b_pt[1], -13.00)),
                    ((a_pt[0], a_pt[1], -21.00), (b_pt[0], b_pt[1], -13.00), (a_pt[0], a_pt[1], -13.00)),
                ])
        elif abs(p1[1] - 13.0) < 1e-6 and abs(p2[1] - 13.0) < 1e-6 and abs(p2[0] - dg_x1) < 1e-6:
            m.tris.extend([
                ((p1[0], p1[1], zd1), (p2[0], p2[1], zd2), (p2[0], p2[1], -21.00)),
                ((p1[0], p1[1], zd1), (p2[0], p2[1], -21.00), (p2[0], p2[1], -13.00)),
                ((p1[0], p1[1], zd1), (p2[0], p2[1], -13.00), (p2[0], p2[1], -12.00)),
                ((p1[0], p1[1], zd1), (p2[0], p2[1], -12.00), (p1[0], p1[1], -12.00)),
            ])
        elif abs(p1[1] - 13.0) < 1e-6 and abs(p2[1] - 13.0) < 1e-6 and abs(p1[0] - dg_x0) < 1e-6:
            m.tris.extend([
                ((p1[0], p1[1], zd1), (p2[0], p2[1], zd2), (p1[0], p1[1], -21.00)),
                ((p1[0], p1[1], -21.00), (p2[0], p2[1], zd2), (p1[0], p1[1], -13.00)),
                ((p1[0], p1[1], -13.00), (p2[0], p2[1], zd2), (p1[0], p1[1], -12.00)),
                ((p1[0], p1[1], -12.00), (p2[0], p2[1], zd2), (p2[0], p2[1], -12.00)),
            ])
        else:
            b1 = (p1[0], p1[1], zd1)
            b2 = (p2[0], p2[1], zd2)
            t2 = (p2[0], p2[1], -12.00)
            t1 = (p1[0], p1[1], -12.00)
            m.tris.extend([(b1, b2, t2), (b1, t2, t1)])
    m.add_cap(dg_tunnel_rect, [], zc(-21.00), facing_up=True)
    m.add_cap(dg_tunnel_rect, [], zc(-13.00), facing_up=False)
    for cb in cbore_holes:
        m.add_wall(cb, z_desk, zc(-6.00), outward_ccw=False)

    # 2b. Outer pocket floors at -12.00 (+Z) & indented outer wall (-12.00 -> -10.00)
    m.add_cap(usb_shroud_rect, [], zc(-12.00), facing_up=True)
    m.add_cap(lsw_track_rect, [], zc(-12.00), facing_up=True)
    m.add_wall(outer_indented, zc(-12.00), zc(-10.00), outward_ccw=True)

    # 3. Battery floor at -15.60 (+Z) & battery walls (-15.60 -> -10.20)
    m.add_cap(batt, [], zc(-15.60), facing_up=True)
    m.add_wall(batt, zc(-15.60), zc(-10.20), outward_ccw=False)

    # 4. Main cavity floor at -10.20 (+Z): exact_cav \ batt, and main cavity wall (-10.20 -> -10.00)
    m.add_cap(exact_cav, [batt], zc(-10.20), facing_up=True)
    m.add_wall(exact_cav, zc(-10.20), zc(-10.00), outward_ccw=False)

    # 5. Inner Port band: -10.00 -> -5.60 (Rear centered USB-C lip + Left side-wall slider slot!)
    m.add_cap(usb_tunnel_rect, [], zc(-10.00), facing_up=True)
    m.add_cap(lsw_tunnel_rect, [], zc(-10.00), facing_up=True)
    m.add_wall(tl_piece, zc(-10.00), zc(-5.60), outward_ccw=True)
    m.add_wall(main_piece, zc(-10.00), zc(-5.60), outward_ccw=True)
    m.add_cap(usb_tunnel_rect, [], zc(-5.60), facing_up=False)
    m.add_cap(lsw_tunnel_rect, [], zc(-5.60), facing_up=False)

    # 6. Indented band -5.60 -> -3.60, outer pocket ceilings at -3.60 (-Z), then solid outer wall -3.60 -> -0.75!
    m.add_wall(outer_indented, zc(-5.60), zc(-3.60), outward_ccw=True)
    m.add_cap(usb_shroud_rect, [], zc(-3.60), facing_up=False)
    m.add_cap(lsw_track_rect, [], zc(-3.60), facing_up=False)
    m.add_wall(exact_outer, zc(-3.60), zc(-0.75), outward_ccw=True)
    m.add_wall(exact_cav, zc(-5.60), zc(-2.90), outward_ccw=False)

    # 7. At -6.00: 10 cbore_holes step inward to thru_holes (-Z annular rings)
    for cb, th in zip(cbore_holes, thru_holes):
        m.add_cap(cb, [th], zc(-6.00), facing_up=False)
        m.add_wall(th, zc(-6.00), zc(-0.75), outward_ccw=False)

    # 8. At -2.90: 6 front gasket pockets open (+Z floors) & exact_cav_gasket wall (-2.90 -> -0.75)
    for fg in front_gasket_floors:
        m.add_cap(fg, [], zc(-2.90), facing_up=True)
    m.add_wall(exact_cav_gasket, zc(-2.90), zc(-0.75), outward_ccw=False)

    # 9. Top split face at -0.75 (+Z)
    m.add_cap(exact_outer, [exact_cav_gasket] + thru_holes, zc(-0.75), facing_up=True)
    return m


def build_pcb_mesh():
    m = Mesh3D()
    outer = poly_rect(0.0, -D_KEY, W_KEY, 5.0, r=2.0, arc_segs=6)
    zc = lambda val: (lambda x, y: val)
    m.add_cap(outer, [], zc(-6.60), facing_up=False)
    m.add_cap(outer, [], zc(-5.00), facing_up=True)
    m.add_wall(outer, zc(-6.60), zc(-5.00), outward_ccw=True)
    return m


def build_switch_slider_mesh():
    """Printable Keychron-style snap-on switch slider cap riding in the left-wall track
    (-8.0..-4.5 track, -4.5..-1.0 slot) with a rear U-socket gripping the PCB switch lever at X=-0.2..-2.2."""
    m = Mesh3D()

    def add_x_ring(x_val, outer_yz, inner_yz, normal_plus_x):
        # outer_yz and inner_yz are 4-point rectangles [(y0,z0),(y1,z0),(y1,z1),(y0,z1)] in CCW (y,z) order
        # Normal +X corresponds to CCW in (y, z) because (+Y) x (+Z) = +X!
        def emit_tri(p0, p1, p2):
            a = (x_val, p0[0], p0[1])
            b = (x_val, p1[0], p1[1])
            c = (x_val, p2[0], p2[1])
            m.tris.append((a, b, c) if normal_plus_x else (a, c, b))

        if inner_yz is None:
            emit_tri(outer_yz[0], outer_yz[1], outer_yz[2])
            emit_tri(outer_yz[0], outer_yz[2], outer_yz[3])
        else:
            for i in range(4):
                j = (i + 1) % 4
                emit_tri(outer_yz[i], outer_yz[j], inner_yz[j])
                emit_tri(outer_yz[i], inner_yz[j], inner_yz[i])

    def add_x_tube(x0, x1, yz_loop, outward):
        # Extrude yz_loop (CCW in Y,Z) from x0 to x1; outward=+1 means normal points away from interior
        for i in range(4):
            j = (i + 1) % 4
            a0 = (x0, yz_loop[i][0], yz_loop[i][1])
            a1 = (x0, yz_loop[j][0], yz_loop[j][1])
            b1 = (x1, yz_loop[j][0], yz_loop[j][1])
            b0 = (x1, yz_loop[i][0], yz_loop[i][1])
            if outward:
                # (a0->a1) is tangent in (Y,Z); (a0->b0) is +X; tangent x (+X) points OUTWARD!
                m.tris.extend([(a0, a1, b1), (a0, b1, b0)])
            else:
                m.tris.extend([(a0, b1, a1), (a0, b0, b1)])

    def rect_yz(y0, y1, z0, z1):
        return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]

    # 1) Outer thumb paddle: X=-8.8..-4.7 (protrudes 0.8 mm proud of left case wall X=-8.0)
    r_pad = rect_yz(-26.0, -18.0, -11.5, -4.1)
    # 2) Inner stem riding inside left slot: X=-4.7..-0.2
    r_stem = rect_yz(-24.5, -19.5, -9.6, -6.0)
    # 3) Back socket pocket clasping standard 2.0 mm PCB slide switch lever: X=-2.2..-0.2
    r_sock = rect_yz(-23.1, -20.9, -8.9, -6.7)

    # Leftmost cap at X=-8.8 (-X)
    add_x_ring(-8.8, r_pad, None, normal_plus_x=False)
    # Paddle outer wall (-8.8 -> -4.7)
    add_x_tube(-8.8, -4.7, r_pad, outward=True)
    # Step shoulder at X=-4.7 (+X, annular ring from r_pad to r_stem)
    add_x_ring(-4.7, r_pad, r_stem, normal_plus_x=True)
    # Stem outer wall (-4.7 -> -0.2)
    add_x_tube(-4.7, -0.2, r_stem, outward=True)
    # Rightmost rim at X=-0.2 (+X, annular ring from r_stem to r_sock)
    add_x_ring(-0.2, r_stem, r_sock, normal_plus_x=True)
    # Socket inner walls (-2.2 -> -0.2, inward normals) & socket floor at X=-2.2 (+X)
    add_x_tube(-2.2, -0.2, r_sock, outward=False)
    add_x_ring(-2.2, r_sock, None, normal_plus_x=True)
    return m


def export_html_viewer(path, parts):
    """Zero-dependency offline WebGL interactive 3D viewer with Orbit, Zoom, Pan, Explode slider & part toggles."""
    js_parts = []
    for name, color, mesh, z_explode in parts:
        verts = []
        norms = []
        for a, b, c in mesh.world_triangles():
            # Center around keyboard midpoint (~214.3, -55, 17)
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            n_tup = [round(nx / ln, 3), round(ny / ln, 3), round(nz / ln, 3)]
            for v in (a, b, c):
                verts.extend([round(v[0] - 214.3, 2), round(v[1] + 55.0, 2), round(v[2] - 15.0, 2)])
                norms.extend(n_tup)
        js_parts.append({
            "name": name, "color": color, "explode": z_explode,
            "verts": verts, "norms": norms,
        })

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>SP108 一体式键盘 3D 结构交互预览</title>
<style>
  body {{ margin:0; background:#12141a; color:#e5e7eb; font-family:system-ui,-apple-system,sans-serif; overflow:hidden; }}
  #ui {{ position:fixed; top:16px; left:16px; background:rgba(24,28,38,0.92); padding:16px 20px; border-radius:12px;
         border:1px solid rgba(255,255,255,0.12); box-shadow:0 10px 30px rgba(0,0,0,0.45); width:290px; z-index:10; }}
  h1 {{ font-size:15px; margin:0 0 6px; color:#fff; }}
  p {{ font-size:12px; color:#9ca3af; margin:0 0 12px; line-height:1.5; }}
  .row {{ display:flex; align-items:center; justify-content:space-between; margin:8px 0; font-size:13px; }}
  input[type=range] {{ width:150px; accent-color:#60a5fa; }}
  label {{ cursor:pointer; display:flex; align-items:center; gap:8px; }}
  .swatch {{ width:12px; height:12px; border-radius:3px; display:inline-block; }}
  .btns {{ display:flex; gap:6px; margin-top:12px; flex-wrap:wrap; }}
  button {{ background:#252b3b; color:#e5e7eb; border:1px solid #3b445e; border-radius:6px; padding:5px 10px;
            font-size:12px; cursor:pointer; }}
  button:hover {{ background:#343d54; }}
  canvas {{ display:block; width:100vw; height:100vh; }}
</style>
</head>
<body>
<div id="ui">
  <h1>SP108 左置数字键盘 3D 模型</h1>
  <p>左键拖拽旋转 · 滚轮缩放 · 右键平移<br>左上角：<b>最左旋钮 + 右侧 0.91" OLED</b><br>后壁正中：<b>带插头沉槽 USB-C</b> · 左侧壁：<b>大号滑块开关</b></p>
  <div class="row"><span>爆炸分解图</span><input id="exp" type="range" min="0" max="60" value="0"></div>
  <div id="toggles"></div>
  <div class="btns">
    <button onclick="setView(-0.55, 0.72, 520)">默认斜视</button>
    <button onclick="setView(0.0, 0.01, 540)">正俯视</button>
    <button onclick="setView(3.1416, 1.48, 460)">后视 (USB口)</button>
    <button onclick="setView(1.57, 1.45, 360)">左视 (6°倾角)</button>
  </div>
</div>
<canvas id="c"></canvas>
<script>
const PARTS = {json.dumps(js_parts, separators=(",", ":"))};
const canvas = document.getElementById('c');
const gl = canvas.getContext('webgl', {{antialias:true}});

const vs = `
attribute vec3 aPos, aNorm;
uniform mat4 uMVP;
uniform float uZOff;
varying vec3 vNorm, vPos;
void main() {{
  vec3 p = aPos + vec3(0.0, 0.0, uZOff);
  vPos = p;
  vNorm = aNorm;
  gl_Position = uMVP * vec4(p, 1.0);
}}`;
const fs = `
precision mediump float;
uniform vec3 uColor;
varying vec3 vNorm, vPos;
void main() {{
  vec3 n = normalize(vNorm);
  vec3 l1 = normalize(vec3(0.4, -0.6, 0.85));
  vec3 l2 = normalize(vec3(-0.5, 0.7, 0.4));
  float d = max(dot(n, l1), 0.0) * 0.65 + max(dot(n, l2), 0.0) * 0.25 + 0.25;
  gl_FragColor = vec4(uColor * d, 1.0);
}}`;

function sh(t, s) {{ const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; }}
const prog = gl.createProgram();
gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs));
gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs));
gl.linkProgram(prog);
gl.useProgram(prog);
gl.enable(gl.DEPTH_TEST);

const aPos = gl.getAttribLocation(prog, 'aPos');
const aNorm = gl.getAttribLocation(prog, 'aNorm');
const uMVP = gl.getUniformLocation(prog, 'uMVP');
const uColor = gl.getUniformLocation(prog, 'uColor');
const uZOff = gl.getUniformLocation(prog, 'uZOff');

const toggleDiv = document.getElementById('toggles');
const buffers = PARTS.map((p, idx) => {{
  const pb = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, pb);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(p.verts), gl.STATIC_DRAW);
  const nb = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, nb);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(p.norms), gl.STATIC_DRAW);
  p.visible = true;
  const row = document.createElement('div');
  row.className = 'row';
  const hex = '#' + p.color.map(c => Math.round(c*255).toString(16).padStart(2,'0')).join('');
  row.innerHTML = `<label><input type="checkbox" checked data-i="${{idx}}"><span class="swatch" style="background:${{hex}}"></span>${{p.name}}</label>`;
  row.querySelector('input').onchange = e => {{ PARTS[idx].visible = e.target.checked; draw(); }};
  toggleDiv.appendChild(row);
  return {{ pb, nb, count: p.verts.length / 3 }};
}});

let yaw = -0.55, pitch = 0.72, dist = 520, panX = 0, panY = 0;
function setView(y, p, d) {{ yaw = y; pitch = p; dist = d; panX = 0; panY = 0; draw(); }}

function mul(a, b) {{
  const r = new Float32Array(16);
  for (let i=0;i<4;i++) for (let j=0;j<4;j++) for (let k=0;k<4;k++) r[j*4+i] += a[k*4+i]*b[j*4+k];
  return r;
}}
function persp(fov, asp, n, f) {{
  const t = 1 / Math.tan(fov/2), nf = 1/(n-f);
  return new Float32Array([t/asp,0,0,0, 0,t,0,0, 0,0,(f+n)*nf,-1, 0,0,2*f*n*nf,0]);
}}
function lookAt(ex,ey,ez, cx,cy,cz) {{
  let zx=ex-cx, zy=ey-cy, zz=ez-cz; let l=Math.hypot(zx,zy,zz); zx/=l; zy/=l; zz/=l;
  let ux=0, uy=0, uz=1;
  if (Math.abs(zz) > 0.999) {{ ux=0; uy=1; uz=0; }}
  let xx=uy*zz-uz*zy, xy=uz*zx-ux*zz, xz=ux*zy-uy*zx; l=Math.hypot(xx,xy,xz); xx/=l; xy/=l; xz/=l;
  ux=zy*xz-zz*xy; uy=zz*xx-zx*xz; uz=zx*xy-zy*xx;
  return new Float32Array([
    xx, ux, zx, 0,
    xy, uy, zy, 0,
    xz, uz, zz, 0,
    -(xx*ex+xy*ey+xz*ez), -(ux*ex+uy*ey+uz*ez), -(zx*ex+zy*ey+zz*ez), 1
  ]);
}}

function draw() {{
  const dpr = window.devicePixelRatio || 1;
  canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr;
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0.07, 0.08, 0.10, 1);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

  const ex = panX + dist * Math.sin(pitch) * Math.sin(yaw);
  const ey = panY - dist * Math.sin(pitch) * Math.cos(yaw);
  const ez = dist * Math.cos(pitch);
  const mvp = mul(persp(0.65, canvas.width/canvas.height, 5, 3000), lookAt(ex, ey, ez, panX, panY, 0));
  gl.uniformMatrix4fv(uMVP, false, mvp);
  const expVal = parseFloat(document.getElementById('exp').value);

  PARTS.forEach((p, i) => {{
    if (!p.visible) return;
    gl.uniform3fv(uColor, p.color);
    gl.uniform1f(uZOff, p.explode * expVal);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffers[i].pb);
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffers[i].nb);
    gl.enableVertexAttribArray(aNorm);
    gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLES, 0, buffers[i].count);
  }});
}}

let drag = 0, lx = 0, ly = 0;
canvas.oncontextmenu = e => e.preventDefault();
canvas.onmousedown = e => {{ drag = e.button === 2 ? 2 : 1; lx = e.clientX; ly = e.clientY; }};
window.onmouseup = () => drag = 0;
window.onmousemove = e => {{
  if (!drag) return;
  const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY;
  if (drag === 1) {{ yaw += dx * 0.007; pitch = Math.max(0.05, Math.min(3.05, pitch - dy * 0.007)); }}
  else {{ panX -= dx * 0.4; panY += dy * 0.4; }}
  draw();
}};
canvas.onwheel = e => {{ dist = Math.max(120, Math.min(1500, dist * (1 + e.deltaY * 0.001))); draw(); }};
document.getElementById('exp').oninput = draw;
window.onresize = draw;
draw();
</script>
</body>
</html>
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    case_dir = os.path.dirname(script_dir)
    stl_dir = os.path.join(case_dir, "stl")
    preview_dir = os.path.join(case_dir, "preview")
    os.makedirs(stl_dir, exist_ok=True)
    os.makedirs(preview_dir, exist_ok=True)
    switches = parse_switches()

    plate = build_plate_mesh(switches)
    top_case = build_top_case_mesh()
    bot_case = build_bottom_case_mesh()
    pcb_ref = build_pcb_mesh()
    slider_cap = build_switch_slider_mesh()

    ok1 = plate.verify_manifold("Plate_FR4")
    ok2 = top_case.verify_manifold("Top_Case")
    ok3 = bot_case.verify_manifold("Bottom_Case")
    ok4 = pcb_ref.verify_manifold("PCB_Ref")
    ok5 = slider_cap.verify_manifold("Switch_Slider_Cap")
    assert ok1 and ok2 and ok3 and ok4 and ok5, "Manifold verification failed!"

    plate.save_binary_stl(os.path.join(stl_dir, "sp108_plate.stl"))
    top_case.save_binary_stl(os.path.join(stl_dir, "sp108_top_case.stl"))
    bot_case.save_binary_stl(os.path.join(stl_dir, "sp108_bottom_case.stl"))
    slider_cap.save_binary_stl(os.path.join(stl_dir, "sp108_switch_slider.stl"))

    export_html_viewer(
        os.path.join(preview_dir, "sp108_3d_preview.html"),
        [
            ("上壳 Top_Case", [0.85, 0.87, 0.90], top_case, 1.3),
            ("定位板 Plate_FR4 (1.5mm)", [0.83, 0.68, 0.28], plate, 0.45),
            ("电路板 PCB_Ref (1.6mm)", [0.16, 0.48, 0.30], pcb_ref, -0.35),
            ("底壳 Bottom_Case (6°楔形)", [0.24, 0.27, 0.33], bot_case, -1.2),
            ("左侧滑块拨帽 Switch_Slider", [0.92, 0.45, 0.22], slider_cap, -1.2),
        ],
    )
    print("Saved watertight STLs and interactive HTML 3D viewer successfully!")


if __name__ == "__main__":
    main()
