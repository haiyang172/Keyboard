"""
Generate 1:1 mm Vector Laser-Engraving SVG Templates & Taobao Shopping Card for SP108 Custom Backlit Keycaps.
Outputs:
  1. sp108_keycap_laser_template.svg       - Full 108-key 1:1 mm laser-etching vector sheet
  2. sp108_addon_keys_laser_template.svg   - Exact 8 add-on keys with CHINESE TAOBAO OEM/Cherry row names (R1=bottom .. R4=top!)
  3. sp108_taobao_keycap_card.html         - Ready-to-screenshot Taobao quote & verification preview card

IMPORTANT TAOBAO ROW HEIGHT CONVENTION (OEM / Cherry Sculpted Profiles):
  - 淘宝 R4 (Top 2 rows):   Esc / F1-F12 row AND `~ 1 2 3 ...` number row (includes Left Numpad 1u BS)
  - 淘宝 R3 (QWERTY row):   Tab / Q W E ... row (includes Left Numpad 1u `-`)
  - 淘宝 R2 (ASDF row):     Caps / A S D ... row (includes Left Numpad 1u `+`)
  - 淘宝 R1 (Bottom 2 rows): Shift / Z X C ... row AND Ctrl / Alt / Space bottom row (includes 3u Space, 無変換, 変換, かな, 1u Fn)
"""
import html
import json
import os

U = 19.05
CAP_BASE = 18.2   # outer keycap base width for 1u
CAP_TOP_M = 2.6   # margin from outer base to flat top face (18.2 - 5.2 = 13.0 mm top face)
MARGIN_X = 14.0
MARGIN_Y = 24.0

CLEAN_MOD_OVERRIDES = {
    "無変換\n(Fn)": ("無変換", ""),
    "変換\n(BS/Fn)": ("変換", ""),
    "カタカナ\nひらがな": ("カタカナ", "ひらがな"),
    "Space (3u)": ("", ""),  # Clean Apple-style blank spacebar (or optional subtle bar)
    "Back\nspace": ("BS", ""),
    "Num\nLock": ("Num", "Lock"),
}


def parse_kle_legends(path):
    with open(path, "r", encoding="utf-8") as f:
        rows = json.load(f)
    keys = []
    y = 0.0
    align = 4
    for r_idx, row in enumerate(rows):
        x = 0.0
        w = 1.0
        h = 1.0
        for item in row:
            if isinstance(item, dict):
                x += item.get("x", 0.0)
                y += item.get("y", 0.0)
                if "w" in item:
                    w = item["w"]
                if "h" in item:
                    h = item["h"]
                if "a" in item:
                    align = item["a"]
            else:
                label = str(item)
                if "旋钮" not in label and "OLED" not in label:
                    keys.append({
                        "x": x, "y": y, "w": w, "h": h,
                        "align": align, "raw": label, "row": r_idx,
                    })
                x += w
                w = 1.0
                h = 1.0
        y += 1.0
    return keys


def render_key_svg(k, ox, oy):
    """Render one keycap guide + vector legends in mm coordinates."""
    bw = k["w"] * U - (U - CAP_BASE)
    bh = k["h"] * U - (U - CAP_BASE)
    bx = ox + k["x"] * U + (U - CAP_BASE) / 2.0
    by = oy + k["y"] * U + (U - CAP_BASE) / 2.0
    tx = bx + CAP_TOP_M
    ty = by + CAP_TOP_M
    tw = bw - 2.0 * CAP_TOP_M
    th = bh - 2.0 * CAP_TOP_M

    parts = []
    # Guide layer (blue = DO NOT engrave)
    parts.append(
        f'<rect x="{bx:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bh:.2f}" rx="1.2" '
        f'fill="#f8fafc" stroke="#93c5fd" stroke-width="0.25"/>'
    )
    parts.append(
        f'<rect x="{tx:.2f}" y="{ty:.2f}" width="{tw:.2f}" height="{th:.2f}" rx="1.0" '
        f'fill="none" stroke="#3b82f6" stroke-width="0.18" stroke-dasharray="1.0,0.8"/>'
    )

    raw = k["raw"]
    if raw == "Space (3u)":
        # Optional subtle light-bar (note: user can also leave 3u spacebar 100% blank Apple-style!)
        bar_w, bar_h = 14.0, 0.7
        parts.append(
            f'<rect x="{tx + (tw - bar_w)/2:.2f}" y="{ty + th * 0.42:.2f}" '
            f'width="{bar_w:.2f}" height="{bar_h:.2f}" rx="0.35" fill="#9ca3af"/>'
        )
        parts.append(
            f'<text x="{tx + tw/2:.2f}" y="{ty + th*0.84:.2f}" text-anchor="middle" '
            f'font-size="2.0" fill="#6b7280">(可选透光细条 / 也可留纯白无刻)</text>'
        )
        return "\n  ".join(parts)

    if raw in CLEAN_MOD_OVERRIDES:
        l1, l2 = CLEAN_MOD_OVERRIDES[raw]
        if l2:
            fs = 2.4 if len(l1) >= 4 else (2.7 if len(l1) >= 3 else 3.1)
            parts.append(
                f'<text x="{tx + tw/2:.2f}" y="{ty + th*0.42:.2f}" text-anchor="middle" '
                f'font-size="{fs:.2f}" font-weight="600" fill="#000000">{html.escape(l1)}</text>'
            )
            parts.append(
                f'<text x="{tx + tw/2:.2f}" y="{ty + th*0.76:.2f}" text-anchor="middle" '
                f'font-size="{fs:.2f}" font-weight="600" fill="#000000">{html.escape(l2)}</text>'
            )
        else:
            fs = 3.2 if len(l1) <= 3 else 2.7
            parts.append(
                f'<text x="{tx + tw/2:.2f}" y="{ty + th*0.56:.2f}" text-anchor="middle" '
                f'font-size="{fs:.2f}" font-weight="600" fill="#000000">{html.escape(l1)}</text>'
            )
        return "\n  ".join(parts)

    lines = raw.split("\n")
    if k["align"] == 0 and len(lines) >= 2:
        tl = lines[0] if len(lines) > 0 else ""
        bl = lines[1] if len(lines) > 1 else ""
        tr = lines[2] if len(lines) > 2 else ""
        br = lines[3] if len(lines) > 3 else ""

        if tl:
            fs_tl = 3.8 if (not bl and len(tl) == 1) else 3.0
            parts.append(
                f'<text x="{tx + 1.2:.2f}" y="{ty + 4.1:.2f}" text-anchor="start" '
                f'font-size="{fs_tl:.2f}" font-weight="600" fill="#000000">{html.escape(tl)}</text>'
            )
        if bl:
            parts.append(
                f'<text x="{tx + 1.2:.2f}" y="{ty + 9.2:.2f}" text-anchor="start" '
                f'font-size="3.1" font-weight="600" fill="#000000">{html.escape(bl)}</text>'
            )
        if tr:
            parts.append(
                f'<text x="{tx + tw - 1.1:.2f}" y="{ty + 4.0:.2f}" text-anchor="end" '
                f'font-size="2.7" font-weight="500" fill="#dc2626">{html.escape(tr)}</text>'
            )
        if br:
            parts.append(
                f'<text x="{tx + tw - 1.1:.2f}" y="{ty + 9.2:.2f}" text-anchor="end" '
                f'font-size="2.8" font-weight="500" fill="#dc2626">{html.escape(br)}</text>'
            )
    else:
        txt = lines[0]
        if len(txt) == 1:
            fs = 4.2
        elif len(txt) <= 3:
            fs = 3.3
        elif len(txt) <= 5:
            fs = 2.9
        else:
            fs = 2.6
        parts.append(
            f'<text x="{tx + tw/2:.2f}" y="{ty + th*0.48:.2f}" text-anchor="middle" '
            f'font-size="{fs:.2f}" font-weight="600" fill="#000000">{html.escape(txt)}</text>'
        )
    return "\n  ".join(parts)


def build_full_svg(keys):
    total_w = 22.5 * U + 2 * MARGIN_X
    total_h = 6.25 * U + MARGIN_Y + 24.0
    body = "\n  ".join(render_key_svg(k, MARGIN_X, MARGIN_Y) for k in keys)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.2f}mm" height="{total_h:.2f}mm" viewBox="0 0 {total_w:.2f} {total_h:.2f}">
  <style>
    text {{ font-family: "Noto Sans JP", "Yu Gothic", "Meiryo", "Microsoft YaHei", "Segoe UI", sans-serif; }}
  </style>
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="{MARGIN_X:.2f}" y="10.0" font-size="4.2" font-weight="700" fill="#111827">SP108 全套 108 键 1:1 透光键帽激光镭雕矢量图 (上灯位正刻)</text>
  <text x="{MARGIN_X:.2f}" y="16.2" font-size="2.7" fill="#4b5563">工艺说明：蓝色虚线框为键帽顶面定位参考(请勿雕刻)；黑色=主字符；红色=日语假名与标点(可全雕透发白光，或浅色壳做红字丝印)。比例 1:1 (1u=19.05mm)。</text>
  <g id="SP108_All_108_Keys">
  {body}
  </g>
  <text x="{MARGIN_X:.2f}" y="{total_h - 6.5:.2f}" font-size="2.6" fill="#6b7280">淘宝 OEM/原厂行高核对：最底两排=淘宝R1(空格3u/無変換1.25u/変換1.25u/かな1u/Fn1u) | ASD排=淘宝R2(左+1u) | QWE排=淘宝R3(左-1u) | 数字与F排=淘宝R4(左BS1u)</text>
</svg>
'''


def build_addon_8keys_svg(keys):
    """Extract all 8 keys that differ in size, legend, or row height from a basic 104/108 stock set,
    labeled with UNAMBIGUOUS Chinese Taobao OEM/Cherry row heights (R1=bottom .. R4=top)!"""
    special_specs = [
        ("Space (3u)",     3.0,  "最底排(淘宝R1)", "3u 空格 (可不刻字!)"),
        ("無変換\n(Fn)",    1.25, "最底排(淘宝R1)", "1.25u (Ctrl/Alt同排)"),
        ("変換\n(BS/Fn)",   1.25, "最底排(淘宝R1)", "1.25u (Ctrl/Alt同排)"),
        ("カタカナ\nひらがな", 1.0, "最底排(淘宝R1)", "1u (Ctrl/Alt同排)"),
        ("Fn",             1.0,  "最底排(淘宝R1)", "1u (125键套自带可省)"),
        ("+",              1.0,  "ASD排(淘宝R2)",  "1u (左数字区)"),
        ("-",              1.0,  "QWE排(淘宝R3)",  "1u (左数字区)"),
        ("Back\nspace",    1.0,  "数字排(淘宝R4)", "1u (左数字区)"),
    ]
    picked = []
    for raw_target, w_req, row_cn, note in special_specs:
        for k in keys:
            if k["raw"] == raw_target and abs(k["w"] - w_req) < 1e-6:
                picked.append((k, row_cn, note))
                break

    total_w = 278.0
    total_h = 62.0
    cur_x = 0.0
    blocks = []
    for k, row_cn, note in picked:
        k_copy = dict(k)
        k_copy["x"] = cur_x
        k_copy["y"] = 0.0
        blocks.append(render_key_svg(k_copy, 12.0, 20.0))
        cx = 12.0 + (cur_x + k["w"] / 2.0) * U
        blocks.append(
            f'<text x="{cx:.2f}" y="44.5" text-anchor="middle" font-size="2.5" font-weight="700" fill="#1d4ed8">{html.escape(row_cn)}</text>'
        )
        blocks.append(
            f'<text x="{cx:.2f}" y="49.2" text-anchor="middle" font-size="2.2" fill="#374151">{html.escape(note)}</text>'
        )
        cur_x += k["w"] + 0.35

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.2f}mm" height="{total_h:.2f}mm" viewBox="0 0 {total_w:.2f} {total_h:.2f}">
  <style>
    text {{ font-family: "Noto Sans JP", "Yu Gothic", "Meiryo", "Microsoft YaHei", "Segoe UI", sans-serif; }}
  </style>
  <rect width="100%" height="100%" fill="#ffffff"/>
  <text x="12.0" y="9.0" font-size="3.9" font-weight="700" fill="#111827">SP108 增补 8 颗键 · 1:1 激光镭雕透光矢量图 (已标明淘宝 R1–R4 行高!)</text>
  <text x="12.0" y="14.6" font-size="2.5" fill="#4b5563">用法：淘宝买现货正刻透光日文套(覆盖100~101键) + 单买下方空白喷油黑透/雾透键帽寄给激光打标店按本图刻字（3u空格也可留纯空白不刻，仅刻后7颗！蓝框不刻）</text>
  <g id="SP108_8_Addon_Keys">
  {"  ".join(blocks)}
  </g>
</svg>
''', len(picked)


def write_quote_html(full_svg, addon_svg, out_path):
    # Strip xml headers for inline embedding
    f_inline = full_svg.split("?>", 1)[1]
    a_inline = addon_svg.split("?>", 1)[1]
    page = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>SP108 淘宝透光键帽定制询价卡片</title>
<style>
  body {{ font-family: "Microsoft YaHei", "Noto Sans JP", sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 14px; padding: 20px 24px; margin-bottom: 22px; }}
  h1 {{ margin: 0 0 8px; font-size: 20px; color: #fff; }}
  h2 {{ margin: 0 0 10px; font-size: 16px; color: #38bdf8; }}
  p, li {{ font-size: 14px; line-height: 1.65; color: #cbd5e1; }}
  .svgbox {{ background: #fff; border-radius: 10px; padding: 12px; overflow-x: auto; }}
  .svgbox svg {{ width: 100%; height: auto; display: block; }}
  .quote {{ background: #0f172a; border-left: 4px solid #38bdf8; padding: 12px 16px; border-radius: 6px; font-size: 14px; color: #f8fafc; user-select: all; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }}
  th, td {{ border: 1px solid #334155; padding: 8px 10px; text-align: left; }}
  th {{ background: #0f172a; color: #93c5fd; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h1>SP108 淘宝透光键帽拿货 &amp; 激光打标询价卡（截图即可发客服！）</h1>
    <p>💡 <b>核心原则</b>：高度优先统一买 <b>OEM 高度</b>（淘宝现货日文透光套、空白喷油透光键帽、3u 空格最齐全，且 100% 不卡上灯位！）。若选 XDA 均高则所有行高相同，完全不用区分 R1–R4。</p>
    <div class="quote">
      <b>【直接复制发给淘宝“激光打标/镭雕加工”客服的话术】</b><br>
      你好老板！请问你们能接<b>喷油透光 ABS 键帽（自带半透白底材）的紫外激光打标/镭雕</b>吗？我只做 1 套（或者只刻 7 颗增补键），<b>1:1 矢量 SVG 图我已经做好了可以直接导入机器，不需要你们排版</b>，只要把表面漆层打穿透光就行。我把空白键帽直接寄到你们地址，请问可以接吗？大概多少钱？
    </div>
  </div>

  <div class="card">
    <h2>方案一（推荐 · 最省钱耐磨）：现货日文透光套 + 仅补下面 8 颗（3u 空格可不刻，只刻 7 颗！）</h2>
    <div class="svgbox">{a_inline}</div>
    <table>
      <tr><th>淘宝采购项</th><th>淘宝搜索关键词</th><th>必须核对的规格</th><th>参考价</th></tr>
      <tr><td>① 现货正刻透光日文键帽套 (覆盖 100~101 键)</td><td><code>日文 正刻 透光键帽 OEM</code> 或 <code>日语假名 双色透光 键帽 130键</code></td><td><b>正刻透光</b>（非侧刻/非不透光热升华），尽量买 125~140 键套（自带 1u Fn）</td><td>¥60–¥110</td></tr>
      <tr><td>② 空白 3u 透光/黑色空格 ×1</td><td><code>3u 空格 透光 OEM</code> 或 <code>YMDK 3u 空格 透明/黑色</code></td><td><b>同高度(OEM)</b>；到手第一时间量两个卫星轴孔中心距（标准为 <b>38.1 mm</b>）！</td><td>¥12–¥30</td></tr>
      <tr><td>③ 空白喷油透光单键 ×6~7 颗</td><td><code>空白 喷油 透光键帽 无刻 OEM</code> 或 <code>ABS 喷油 透光 空白键帽</code></td><td>按上图<b>淘宝行高</b>买：<b>R1 1.25u×2、R1 1u×2、R2 1u×1、R3 1u×1、R4 1u×1</b></td><td>¥10–¥25</td></tr>
      <tr><td>④ 淘宝/闲鱼激光打标加工</td><td><code>键帽 激光镭雕 加工</code> / <code>紫外激光打标 塑料按键</code></td><td>寄空白键帽 + 发 <code>sp108_addon_keys_laser_template.svg</code></td><td>¥25–¥50</td></tr>
    </table>
  </div>

  <div class="card">
    <h2>方案二（108 颗字体与颜色 100% 统一）：买全套空白喷油透光键帽 + 按下图全套激光打标</h2>
    <div class="svgbox">{f_inline}</div>
  </div>
</div>
</body>
</html>
'''
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    keys = parse_kle_legends(os.path.join(base, "sp108-kle-legends.json"))
    assert len(keys) == 108, f"Expected 108 keys, got {len(keys)}"
    full_svg = build_full_svg(keys)
    addon_svg, n8 = build_addon_8keys_svg(keys)
    assert n8 == 8, f"Expected 8 add-on keys, got {n8}"

    full_path = os.path.join(base, "sp108_keycap_laser_template.svg")
    addon_path = os.path.join(base, "sp108_addon_keys_laser_template.svg")
    html_path = os.path.join(base, "sp108_taobao_keycap_card.html")

    with open(full_path, "w", encoding="utf-8") as f:
        f.write(full_svg)
    with open(addon_path, "w", encoding="utf-8") as f:
        f.write(addon_svg)
    write_quote_html(full_svg, addon_svg, html_path)
    print(f"OK: Generated {full_path} (108 keys), {addon_path} ({n8} keys), and {html_path}")
