#!/usr/bin/env python3
"""スイッチ穴の「抜き」(約 13.9mm 角) に彫刻を入れるデータを作るスクリプト

トッププレートのスイッチ穴を切り抜く前に、同じ位置へ彫刻を入れておくと、
抜けたアクリルがそのまま「刻印入りの小さなタイル」になる。

作るもの (dxf/engrave/):
  <plate>_legend.dxf  … 各キーの刻印 (ベース / Shift / Fn レイヤーの文字)
  <plate>_star.dxf    … 星月夜テーマのイラスト (数字段 = 月の満ち欠け 14 段階、
                         ほかは星座・流れ星・土星・渦巻きなど)
  preview_*.png       … 確認用の画像

DXF の中身:
  レイヤー CUT     (赤, color 1) … 元の切り抜き線 (dxf/*.dxf のコピー。元ファイルは触らない)
  レイヤー ENGRAVE (青, color 5) … 彫刻。閉じた輪郭線だけで描いてあるので、
                                    Ruby で「彫刻 (塗りつぶし)」として読み込める
Ruby/JobControl では彫刻 → 切断の順に流すこと (先に穴を切ると抜きが落ちてズレる)。

向き: 彫刻はレーザー側の面 (上を向けて置いた面) に入り、その面から見て正しく読める。
裏から透かして見せたい (裏彫り) ときは --mirror を付ける。

  pip install ezdxf shapely matplotlib
  python3 dxf/tools/engrave_tiles.py [--mirror]
"""
import os, re, math, sys
import ezdxf
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties, findfont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'dxf', 'engrave')
PLATES = {'left': ['left_nome_mcu.dxf'], 'right': ['right_nome_mcu_1.dxf', 'right_nome_mcu_2.dxf']}
ART = 10.6          # 彫刻を収める正方形の一辺 [mm] (穴 13.9 に対して片側 1.65mm 余白)
MIRROR = '--mirror' in sys.argv

LATIN = FontProperties(family='DejaVu Sans', weight='bold')
JP = FontProperties(fname=findfont(FontProperties(family=['IPAGothic', 'IPAPGothic', 'Noto Sans CJK JP'])))

# ---------------------------------------------------------------- キー割り当て
# KiCad の SW 番号 -> (ベース, Shift, Fn)   firmware/qmk/keymaps/default/keymap.c (JIS) より
LEGENDS = {
    'left': {
        'SW1': ('半/全', '', 'Esc'), 'SW2': ('1', '!', 'F1'), 'SW3': ('2', '"', 'F2'),
        'SW4': ('3', '#', 'F3'), 'SW5': ('4', '$', 'F4'), 'SW6': ('5', '%', 'F5'),
        'SW7': ('Tab', '', ''), 'SW8': ('Q', '', ''), 'SW9': ('W', '', ''),
        'SW10': ('E', '', ''), 'SW11': ('R', '', ''), 'SW12': ('T', '', ''),
        'SW13': ('Ctrl', '', 'Caps'), 'SW14': ('A', '', ''), 'SW15': ('S', '', ''),
        'SW16': ('D', '', ''), 'SW17': ('F', '', ''), 'SW18': ('G', '', ''),
        'SW19': ('Shift', '', ''), 'SW20': ('Z', '', ''), 'SW21': ('X', '', ''),
        'SW22': ('C', '', ''), 'SW23': ('V', '', ''), 'SW24': ('B', '', ''),
        'SW25': ('Win', '', ''), 'SW26': ('Alt', '', ''), 'SW27': ('Space', '', 'Fn'),
    },
    'right': {
        'SW1': ('6', '&', 'F6'), 'SW2': ('7', "'", 'F7'), 'SW3': ('8', '(', 'F8'),
        'SW4': ('9', ')', 'F9'), 'SW5': ('0', '', 'F10'), 'SW6': ('-', '=', 'F11'),
        'SW7': ('^', '~', 'F12'), 'SW8': ('¥', '|', 'Del'),
        'SW9': ('Y', '', 'Home'), 'SW10': ('U', '', ''), 'SW11': ('I', '', ''),
        'SW12': ('O', '', ''), 'SW13': ('P', '', 'End'), 'SW14': ('@', '`', ''),
        'SW15': ('_', '', ''), 'SW16': ('[', '{', ''),
        'SW17': ('H', '', '←'), 'SW18': ('J', '', ''), 'SW19': ('K', '', ''),
        'SW20': ('L', '', ''), 'SW21': (';', '+', ''), 'SW22': (':', '*', ''),
        'SW23': ('↑', '', 'PgUp'), 'SW24': (']', '}', ''),
        'SW25': ('N', '', ''), 'SW26': ('M', '', ''), 'SW27': (',', '<', ''),
        'SW28': ('.', '>', ''), 'SW29': ('/', '?', ''), 'SW30': ('←', '', ''),
        'SW31': ('↓', '', ''), 'SW32': ('→', '', ''),
        'SW33': ('Enter', '', 'Fn'), 'SW34': ('変換', '', ''), 'SW35': ('BS', '', 'Del'),
    },
}
# 数字段 (左→右で 14 キー) は月の満ち欠け。新月→満月→新月 と一周する
MOON_ROW = [('left', f'SW{i}') for i in range(1, 7)] + [('right', f'SW{i}') for i in range(1, 9)]

# ---------------------------------------------------------------- 図形ユーティリティ
def _is_cjk(ch):
    return ord(ch) > 0x2000 and ch not in '←↑→↓'

def text_shape(s, size):
    """文字列を塗りつぶし用ポリゴンに (原点 = 文字列の外接箱中心)"""
    shapes, x = [], 0.0
    for ch in s:
        fp = JP if _is_cjk(ch) else LATIN
        tp = TextPath((x, 0), ch, size=size, prop=fp)
        polys = [Polygon(p) for p in tp.to_polygons() if len(p) >= 3]
        g = Polygon()
        for p in sorted(polys, key=lambda p: -abs(p.area)):   # 外周と穴を偶奇で合成
            g = g.symmetric_difference(p.buffer(0))
        shapes.append(g)
        x += TextPath((0, 0), ch, size=size, prop=fp).get_extents().width + size * 0.08 \
            if ch != ' ' else size * 0.3
    g = unary_union(shapes)
    if g.is_empty:
        return g
    x0, y0, x1, y1 = g.bounds
    return affinity.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2)

def fit(g, w, h, max_scale=1.0):
    x0, y0, x1, y1 = g.bounds
    k = min(w / (x1 - x0), h / (y1 - y0), max_scale)
    return affinity.scale(g, k, k, origin=(0, 0))

def place(g, x, y, anchor='c'):
    """anchor: c / tl / bl / br … 指定点にその角を合わせる"""
    x0, y0, x1, y1 = g.bounds
    ax = {'l': x0, 'r': x1, 'c': (x0 + x1) / 2}[anchor[-1] if anchor != 'c' else 'c']  # 'bc' = 下辺の中央
    ay = {'t': y1, 'b': y0, 'c': (y0 + y1) / 2}[anchor[0] if anchor != 'c' else 'c']
    return affinity.translate(g, x - ax, y - ay)

def legend_art(base, shift, fn):
    H = ART / 2
    parts = []
    if shift:                                   # 記号キー: 上に Shift、下にベース (キーキャップ風)
        parts.append(place(fit(text_shape(shift, 5), 4.6, 4.2), -H + 0.4, H, 'tl'))
        parts.append(place(fit(text_shape(base, 5), 4.6, 4.2), -H + 0.4, -H + (2.6 if fn else 0.4), 'bl'))
    elif base == '_':
        parts.append(place(fit(text_shape(base, 7), 6.0, 6.6), 0, -H + (2.6 if fn else 0.6), 'bc'))
    elif len(base) == 1:                        # 1 文字キーは大きく真ん中
        parts.append(place(fit(text_shape(base, 7), 7.0, 6.6), 0, 0.9 if fn else 0.3, 'c'))
    else:                                       # Tab / Shift / 半/全 など
        parts.append(place(fit(text_shape(base, 4), ART - 0.6, 3.6), 0, 0.9 if fn else 0, 'c'))
    if fn:                                      # Fn レイヤーは右下に小さく
        parts.append(place(fit(text_shape(fn, 2), 6.0, 1.7), H, -H, 'br'))
    return unary_union(parts)

# ---- イラスト
def star5(cx, cy, r, ri=0.42, rot=90):
    pts = []
    for i in range(10):
        a = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * ri
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return Polygon(pts)

def sparkle(cx, cy, r, ri=0.18):
    """4 本光のキラッとした星"""
    pts = []
    for i in range(32):
        a = i * math.pi / 16
        t = abs(math.cos(2 * a)) ** 3
        rr = ri * r + (1 - ri) * r * t
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return Polygon(pts)

def stroke(pts, w):
    return LineString(pts).buffer(w / 2, cap_style=1, join_style=1)

def moon(phase, r=4.9):
    """phase 0 = 新月, 0.5 = 満月 (北半球の見え方: 満ちる時は右側から光る)"""
    k = math.cos(2 * math.pi * phase)
    n = 64
    limb = [(math.sqrt(max(r * r - y * y, 0)), y) for y in (r * math.sin(math.pi * (i / n - 0.5)) for i in range(n + 1))]
    term = [(k * x, y) for x, y in reversed(limb)]
    lit = Polygon(limb + term).buffer(0) if abs(k) < 0.999 or k < 0 else Polygon()
    if k <= -0.999:
        lit = Point(0, 0).buffer(r, 64)
    if phase > 0.5:
        lit = affinity.scale(lit, -1, 1, origin=(0, 0))
    ring = Point(0, 0).buffer(r, 64).difference(Point(0, 0).buffer(r - 0.35, 64))
    return unary_union([lit, ring])

def constellation(stars, lines, name):
    """stars: [(x, y, 等級 0..2)] を 0..1 で。lines: 星番号の組"""
    xs = [s[0] for s in stars]; ys = [s[1] for s in stars]
    sc = (ART - 1.6) / max(max(xs) - min(xs), max(ys) - min(ys))
    P = [((x - (min(xs) + max(xs)) / 2) * sc, (y - (min(ys) + max(ys)) / 2) * sc) for x, y, _ in stars]
    g = [stroke([P[a], P[b]], 0.25) for a, b in lines]
    g += [sparkle(*P[i], 1.15 - 0.3 * m, 0.3) if m == 0 else Point(P[i]).buffer(0.62 - 0.14 * m, 24)
          for i, (_, _, m) in enumerate(stars)]
    return unary_union(g)

CONST = {   # 星座 (形はだいたい。左右・上下は夜空で見た向き)
    'big_dipper': ([(0, .55, 1), (.17, .62, 1), (.33, .58, 1), (.47, .5, 1), (.53, .3, 1), (.78, .26, 1), (.82, .5, 1)],
                   [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)]),
    'orion': ([(.15, .95, 0), (.85, .88, 1), (.42, .5, 2), (.5, .47, 2), (.58, .44, 2), (.25, .05, 1), (.82, .1, 0)],
              [(0, 2), (1, 4), (2, 3), (3, 4), (2, 5), (4, 6), (0, 1)]),
    'cassiopeia': ([(0, .7, 1), (.25, .3, 1), (.5, .55, 0), (.72, .2, 1), (1, .45, 1)],
                   [(0, 1), (1, 2), (2, 3), (3, 4)]),
    'cygnus': ([(.5, 1, 0), (.5, .62, 1), (.5, .2, 2), (.5, 0, 1), (.1, .72, 1), (.9, .55, 1)],
               [(0, 1), (1, 2), (2, 3), (4, 1), (1, 5)]),
    'lyra': ([(.5, 1, 0), (.35, .7, 2), (.62, .7, 2), (.3, .2, 1), (.58, .15, 1)],
             [(0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4)]),
    'scorpius': ([(0, .95, 1), (.08, .7, 1), (.12, .45, 1), (.3, .48, 0), (.45, .38, 2), (.55, .2, 1),
                  (.72, .05, 1), (.9, .12, 1), (.98, .32, 1), (.88, .45, 2)],
                 [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 9)]),
    'southern_cross': ([(.5, 1, 0), (.5, 0, 0), (.08, .55, 1), (.88, .62, 1), (.68, .4, 2)],
                       [(0, 1), (2, 3)]),
    'leo': ([(.1, .9, 1), (.0, .65, 2), (.15, .45, 1), (.35, .35, 0), (.25, .75, 1), (.7, .55, 1), (1, .3, 1), (.75, .25, 2)],
            [(0, 1), (1, 2), (2, 3), (0, 4), (4, 2), (2, 5), (5, 6), (6, 7), (7, 3)]),
    'summer_triangle': ([(.1, .9, 0), (.95, .75, 0), (.3, .05, 0)], [(0, 1), (1, 2), (2, 0)]),
    'gemini': ([(.15, .95, 0), (.45, 1, 0), (.1, .6, 1), (.45, .62, 1), (.2, .2, 1), (.6, .25, 1), (.05, .05, 2), (.85, .1, 1)],
               [(0, 2), (2, 4), (4, 6), (1, 3), (3, 5), (5, 7), (0, 1)]),
}

def pleiades():
    pts = [(.2, .7, 1), (.45, .82, 0), (.62, .6, 1), (.8, .72, 1), (.38, .45, 2), (.65, .3, 1), (.25, .25, 2)]
    return constellation(pts, [], 'pleiades')

def shooting_star():
    g = [sparkle(2.4, 2.4, 2.6, 0.22)]
    for i, (dx, w) in enumerate([(0, 0.7), (1.0, 0.4), (-1.0, 0.4)]):
        a = (2.4 - 1.6 + dx * 0.5, 2.4 - 1.6 - dx * 0.5)
        b = (a[0] - 6.2 + abs(dx), a[1] - 6.2 + abs(dx))
        g.append(LineString([a, b]).buffer(w / 2, cap_style=1))
    g += [star5(-3.5, 3.4, 1.0), Point(3.9, -3.2).buffer(0.45)]
    return unary_union(g)

def comet():
    head = Point(3, 3).buffer(1.5, 48)
    tail = Polygon([(3 + 1.4, 3 - 0.5), (3 - 0.5, 3 + 1.4), (-4.6, -3.2), (-4.0, -4.6)])
    gap = stroke([(1.9, 1.0), (-4.2, -4.0)], 0.3)
    return unary_union([head, tail]).difference(gap).union(Point(-3.6, 3.8).buffer(0.5))

def saturn():
    body = Point(0, 0).buffer(3.0, 64)
    ring = affinity.rotate(affinity.scale(Point(0, 0).buffer(1, 96), 5.1, 1.5), 18)
    ring_band = ring.difference(affinity.rotate(affinity.scale(Point(0, 0).buffer(1, 96), 4.4, 1.05), 18))
    front = ring_band.difference(box(-6, 0, 6, 6).buffer(0).intersection(body))  # 本体の後ろは隠す
    gap = ring.buffer(0.3).difference(ring)  # 輪と本体の間にすき間
    return unary_union([body.difference(ring.buffer(0.3)), front, star5(-4.1, 4.0, 0.9), Point(4.3, -4.0).buffer(0.4)])

def swirl():
    """『星月夜』の渦 (アルキメデス螺旋)"""
    pts = [(0.28 * t * math.cos(t), 0.28 * t * math.sin(t)) for t in [i * 0.08 for i in range(0, 240)]]
    pts = [(x, y) for x, y in pts if math.hypot(x, y) <= 5.0]
    return unary_union([stroke(pts, 0.55), sparkle(3.9, 4.0, 1.2, 0.3)])

def crescent_star():
    c = Point(0, 0).buffer(4.6, 64).difference(Point(1.9, 1.2).buffer(4.0, 64))
    return unary_union([c, star5(2.5, 0.8, 1.6), Point(3.6, -3.2).buffer(0.45), Point(-0.6, 4.3).buffer(0.35)])

def star_field():
    return unary_union([star5(-1.4, 1.2, 3.4), sparkle(3.3, 3.6, 1.6), sparkle(3.4, -2.8, 1.2),
                        Point(-3.9, -3.9).buffer(0.45), Point(0.8, -4.2).buffer(0.35)])

def twin_sparkle():
    return unary_union([sparkle(-1.1, 0.8, 4.2), sparkle(3.4, -3.0, 1.8), Point(3.6, 3.8).buffer(0.4),
                        Point(-4.2, -4.0).buffer(0.35)])

MOTIFS = [
    ('big_dipper', lambda: constellation(*CONST['big_dipper'], '')), ('crescent', crescent_star),
    ('orion', lambda: constellation(*CONST['orion'], '')), ('shooting_star', shooting_star),
    ('cassiopeia', lambda: constellation(*CONST['cassiopeia'], '')), ('saturn', saturn),
    ('cygnus', lambda: constellation(*CONST['cygnus'], '')), ('swirl', swirl),
    ('lyra', lambda: constellation(*CONST['lyra'], '')), ('star', star_field),
    ('scorpius', lambda: constellation(*CONST['scorpius'], '')), ('comet', comet),
    ('southern_cross', lambda: constellation(*CONST['southern_cross'], '')), ('pleiades', pleiades),
    ('leo', lambda: constellation(*CONST['leo'], '')), ('sparkle', twin_sparkle),
    ('summer_triangle', lambda: constellation(*CONST['summer_triangle'], '')),
    ('gemini', lambda: constellation(*CONST['gemini'], '')),
]

def star_art(side, ref, idx):
    if (side, ref) in MOON_ROW:
        return moon((MOON_ROW.index((side, ref)) + 1) / (len(MOON_ROW) + 1))   # 新月そのものは飛ばす
    g = MOTIFS[idx % len(MOTIFS)][1]()
    m = max(abs(v) for v in g.bounds)          # はみ出す図案は原点まわりに縮めて収める
    return affinity.scale(g, (ART / 2) / m, (ART / 2) / m, origin=(0, 0)) if m > ART / 2 else g

# ---------------------------------------------------------------- 配置
def switches(side):
    s = open(os.path.join(ROOT, 'kicad', f'hoshidukiyo_{side}', f'hoshidukiyo_{side}.kicad_pcb'), encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'\(footprint "kbd_SW:[^"]+"\s*\(layer "[^"]+"\)\s*\(uuid "[^"]+"\)\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\)(.{0,800}?)"Reference" "(SW\d+)"', s, re.S):
        out[m.group(4)] = (-float(m.group(1)), float(m.group(2)))      # DXF 座標 (fit_acrylic.py と同じ)
    return out

def holes(doc):
    res = []
    for e in doc.modelspace().query('LWPOLYLINE'):
        if not e.closed: continue
        P = Polygon([p[:2] for p in e.get_points('xy')])
        if not 150 < P.area < 260: continue
        r = P.minimum_rotated_rectangle.exterior.coords
        ang = math.degrees(math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0])) % 90
        if ang > 45: ang -= 90
        res.append((P, ang))
    return res

def polys(g):
    if g.is_empty: return []
    return list(g.geoms) if isinstance(g, MultiPolygon) or hasattr(g, 'geoms') else [g]

def build(side, fname, kind, counter):
    src = ezdxf.readfile(os.path.join(ROOT, 'dxf', fname))
    doc = ezdxf.new('R2010'); doc.header['$INSUNITS'] = 4
    doc.layers.add('CUT', color=1); doc.layers.add('ENGRAVE', color=5)
    msp = doc.modelspace()
    for e in src.modelspace():
        if e.dxftype() == 'POINT': continue
        c = e.copy(); c.dxf.layer = 'CUT'; c.dxf.color = 1; msp.add_entity(c)
    sw = switches(side)
    art_all = []
    for P, ang in holes(src):
        c = P.centroid
        ref = min(sw, key=lambda k: math.hypot(sw[k][0] - c.x, sw[k][1] - c.y))
        if math.hypot(sw[ref][0] - c.x, sw[ref][1] - c.y) > 0.5:
            raise SystemExit(f'{fname}: スイッチと合わない穴 ({c.x:.2f},{c.y:.2f})')
        idx = int(ref[2:]) + (0 if side == 'left' else 40)
        art = legend_art(*LEGENDS[side][ref]) if kind == 'legend' else star_art(side, ref, idx)
        lim = box(-ART / 2 - 1e-6, -ART / 2 - 1e-6, ART / 2 + 1e-6, ART / 2 + 1e-6)
        if not lim.contains(art):
            raise SystemExit(f'{side} {ref} {kind}: 彫刻が {ART}mm 角からはみ出しています {art.bounds}')
        if MIRROR: art = affinity.scale(art, -1, 1, origin=(0, 0))
        art = affinity.translate(affinity.rotate(art, ang, origin=(0, 0)), c.x, c.y)
        if not P.buffer(-0.5).contains(art):
            raise SystemExit(f'{side} {ref}: 彫刻が穴の外に出ています')
        art_all.append(art)
        for p in polys(art):
            for ring in [p.exterior, *p.interiors]:
                msp.add_lwpolyline(list(ring.coords)[:-1], close=True, dxfattribs={'layer': 'ENGRAVE', 'color': 5})
        counter[0] += 1
    name = fname.replace('.dxf', f'_{kind}{"_mirror" if MIRROR else ""}.dxf')
    doc.saveas(os.path.join(OUT, name))
    return name, src, art_all

# ---------------------------------------------------------------- プレビュー
def preview(results, path, title):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    plt.rcParams['font.family'] = ['IPAGothic', 'DejaVu Sans']
    fig, axs = plt.subplots(1, len(results), figsize=(6.5 * len(results), 7), facecolor='#0d1430')
    for ax, (name, src, arts) in zip(axs, results):
        ax.set_facecolor('#0d1430'); ax.set_aspect('equal'); ax.axis('off')
        for e in src.modelspace():
            t = e.dxftype()
            if t == 'LWPOLYLINE':
                pts = [p[:2] for p in e.get_points('xy')] + ([e.get_points('xy')[0][:2]] if e.closed else [])
                ax.plot(*zip(*pts), color='#ff5a5a', lw=0.6)
            elif t == 'LINE':
                ax.plot([e.dxf.start.x, e.dxf.end.x], [e.dxf.start.y, e.dxf.end.y], color='#ff5a5a', lw=0.6)
            elif t in ('ARC', 'CIRCLE'):
                a0, a1 = (e.dxf.start_angle, e.dxf.end_angle) if t == 'ARC' else (0, 360)
                if a1 < a0: a1 += 360
                ts = [math.radians(a0 + (a1 - a0) * i / 40) for i in range(41)]
                ax.plot([e.dxf.center.x + e.dxf.radius * math.cos(t_) for t_ in ts],
                        [e.dxf.center.y + e.dxf.radius * math.sin(t_) for t_ in ts], color='#ff5a5a', lw=0.6)
        for g in arts:
            for p in polys(g):
                verts, codes = [], []
                for ring in [p.exterior, *p.interiors]:
                    cs = list(ring.coords)
                    verts += cs; codes += [MPath.MOVETO] + [MPath.LINETO] * (len(cs) - 2) + [MPath.CLOSEPOLY]
                ax.add_patch(PathPatch(MPath(verts, codes), fc='#f3e6b8', ec='none'))
        ax.set_title(name, color='white', fontsize=11)
    fig.suptitle(title, color='white', fontsize=14)
    fig.tight_layout(); fig.savefig(path, dpi=170, facecolor=fig.get_facecolor()); plt.close(fig)

def tile_sheet(path):
    """全タイルを 1 枚に並べた見本 (キーボードの並び順)"""
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch, Rectangle
    from matplotlib.path import Path as MPath
    rows = {
        'left':  [['SW1', 'SW2', 'SW3', 'SW4', 'SW5', 'SW6'], ['SW7', 'SW8', 'SW9', 'SW10', 'SW11', 'SW12'],
                  ['SW13', 'SW14', 'SW15', 'SW16', 'SW17', 'SW18'], ['SW19', 'SW20', 'SW21', 'SW22', 'SW23', 'SW24'],
                  [None, None, None, 'SW25', 'SW26', 'SW27']],
        'right': [[f'SW{i}' for i in range(1, 9)], [f'SW{i}' for i in range(9, 17)],
                  [f'SW{i}' for i in range(17, 25)], [f'SW{i}' for i in range(25, 33)],
                  ['SW33', 'SW34', 'SW35', None, None, None, None, None]],
    }
    fig, axs = plt.subplots(2, 1, figsize=(15, 13), facecolor='#0d1430')
    for ax, kind in zip(axs, ['legend', 'star']):
        ax.set_facecolor('#0d1430'); ax.set_aspect('equal'); ax.axis('off')
        for side, x0 in (('left', 0), ('right', 6 * 16 + 14)):
            for r, row in enumerate(rows[side]):
                for ci, ref in enumerate(row):
                    if ref is None: continue
                    cx, cy = x0 + ci * 16, -r * 16
                    ax.add_patch(Rectangle((cx - 6.95, cy - 6.95), 13.9, 13.9, fc='#1f2a55', ec='#ff5a5a', lw=0.6))
                    idx = int(ref[2:]) + (0 if side == 'left' else 40)
                    g = legend_art(*LEGENDS[side][ref]) if kind == 'legend' else star_art(side, ref, idx)
                    if MIRROR: g = affinity.scale(g, -1, 1, origin=(0, 0))
                    g = affinity.translate(g, cx, cy)
                    for p in polys(g):
                        verts, codes = [], []
                        for ring in [p.exterior, *p.interiors]:
                            cs = list(ring.coords)
                            verts += cs; codes += [MPath.MOVETO] + [MPath.LINETO] * (len(cs) - 2) + [MPath.CLOSEPOLY]
                        ax.add_patch(PathPatch(MPath(verts, codes), fc='#f3e6b8', ec='none'))
        ax.autoscale_view()
        ax.set_title({'legend': 'キー刻印 (legend)', 'star': '星月夜イラスト (star)  — 数字段は月の満ち欠け'}[kind],
                     color='white', fontsize=14, fontfamily=['IPAGothic'])
    fig.tight_layout(); fig.savefig(path, dpi=150, facecolor=fig.get_facecolor()); plt.close(fig)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    sfx = '_mirror' if MIRROR else ''
    for kind in ('legend', 'star'):
        res, n = [], [0]
        for side, files in PLATES.items():
            for f in files:
                res.append(build(side, f, kind, n))
                print(res[-1][0])
        print(kind, n[0], 'tiles')
        preview(res, os.path.join(OUT, f'preview_plates_{kind}{sfx}.png'), f'彫刻入りプレート ({kind})')
    tile_sheet(os.path.join(OUT, f'preview_tiles{sfx}.png'))
