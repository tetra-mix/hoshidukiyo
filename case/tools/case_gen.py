#!/usr/bin/env python3
"""星月夜 ネジなし筐体ジェネレータ (vr4.1)

アクリルプレートの外形 (dxf/*_comp_dxf.dxf) と、KiCad の基板データ
(取付穴・ホットスワップの位置) から、3Dプリント用の筐体 STL を作ります。
回路・基板は変更しません。

  pip install numpy shapely trimesh manifold3d ezdxf
  python3 case/tools/case_gen.py            # 左右とも生成
  python3 case/tools/case_gen.py left       # 片側だけ

座標は旧 vr3.x の STL と同じ (x = KiCad x, y = -KiCad y, z = 上)。
z=0 が筐体の底面です。
"""
import math, re, sys, os
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Polygon, Point, LineString, box
from shapely import affinity
import trimesh
import ezdxf, ezdxf.path
import manifold3d as m3d

# ---------------------------------------------------------------- パラメータ
FLOOR_T   = 2.0    # 床の厚さ (旧 4.2)
PCB_T     = 1.6
PCB_Z     = 5.6    # 基板の下面の高さ。TRRSジャック(基板裏, 高さ約5.4)が床の抜き穴にちょうど収まる
ACRYLIC_T = 2.0    # SFC メディアセンター支給アクリル
CLR       = 0.05   # アクリル外形 (= 基板外形 + 0.4) と内壁のすき間 (片側)。レーザーの焼け幅で外形は約0.08小さくなる
WALL      = 1.2    # 壁の厚さ (旧 1.0)
POST_R    = 2.0    # 基板を受ける柱の半径
PIN_R     = 0.85   # 基板の M2 穴 (Φ2.2) に入る位置決めピンの半径
PIN_UP    = 1.0    # ピンが基板上面から出る長さ
SOCKET_GAP = 0.2   # ホットスワップソケットと支えブロックのすき間
SOCKET_H  = 1.85   # ホットスワップソケットの高さ
# スナップ爪
TAB_W     = 8.0    # 爪の幅
SLOT_W    = 0.8    # 爪の両側のスリット幅
HOOK      = 0.75   # 爪が内壁から内側へ出る量 (アクリルに 0.75-CLR=0.7mm 掛かる)
HOOK_H    = 1.4    # 爪の斜面の高さ
HOOK_CLR  = 0.03   # アクリル上面と爪の下面のすき間 (受け台とのあいだが ACRYLIC_T + 0.03 になる)
LEDGE     = 0.35   # 爪の下側の受け台が内側へ出る量 (基板の端とは約 0.1 空く)
LEDGE_H   = 0.25   # 受け台の水平部分の高さ (その下は 45° の面取り)
TAB_SPACING = 65.0 # 爪の間隔の目安 (外周に沿って)

PLATE_BOTTOM = PCB_Z + PCB_T + (5.0 - ACRYLIC_T)   # MX: 基板上面からプレート上面まで 5.0
PLATE_TOP    = PLATE_BOTTOM + ACRYLIC_T
WALL_TOP     = PLATE_TOP                           # 壁はアクリル上面と面一

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

# TRRS ジャック (MJ-4PP-9, 基板裏面実装, 本体 6x12mm)
# ジャックの差し込み口は基板の端から約 2.2mm 内側にあるので、プラグの根元が太いと基板に当たる。
# 筐体側では、差し込み口の前の壁と床をできるだけ大きく取り除いて、太いプラグでも届く範囲を広げる。
JACK_BODY_W   = 6.0 + 0.6   # 床の抜き (本体幅 + すき間)
JACK_BODY_L   = 12.0 + 0.6
JACK_OPEN_W   = 16.0        # 差し込み口の前の開口の幅 (プラグ根元 Φ14 程度まで)
JACK_OPEN_TOP = PLATE_BOTTOM  # 開口の上端 (アクリルの下面まで開ける)

# アクリルプレートの外形 (基板外形 + 0.4mm。右は電池部分の切り欠きも覆う)
ACRYLIC_DXF = {
    'left':  'dxf/left_comp_dxf.dxf',
    'right': 'dxf/right_comp_dxf.dxf',
}

# Pro Micro の USB ケーブル側 (旧 vr3.2 で壁を切り欠いていた範囲)。ここには爪を置かない
USB_ZONE = {
    'left':  box(25.0, -147.0, 40.0, -126.0),
    'right': box(198.0, -147.5, 212.0, -128.0),
}

# ---------------------------------------------------------------- KiCad 読み込み
def _parse(s):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+', s)
    st = [[]]
    for t in tok:
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop(); st[-1].append(x)
        else:
            st[-1].append(t[1:-1] if t.startswith('"') else t)
    return st[0][0]

def _find(n, k):
    return [c for c in n if isinstance(c, list) and c and c[0] == k]

def _xy(node):
    return float(node[1]), -float(node[2])          # y を反転して STL 座標へ

def _arc_pts(s, m, e, n=24):
    (x1, y1), (x2, y2), (x3, y3) = s, m, e
    d = 2 * (x1*(y2-y3) + x2*(y3-y1) + x3*(y1-y2))
    ux = ((x1*x1+y1*y1)*(y2-y3) + (x2*x2+y2*y2)*(y3-y1) + (x3*x3+y3*y3)*(y1-y2)) / d
    uy = ((x1*x1+y1*y1)*(x3-x2) + (x2*x2+y2*y2)*(x1-x3) + (x3*x3+y3*y3)*(x2-x1)) / d
    r = math.hypot(x1-ux, y1-uy)
    a1, a2, a3 = (math.atan2(p[1]-uy, p[0]-ux) for p in (s, m, e))
    def norm(a): return a % (2*math.pi)
    ccw = norm(a2-a1) < norm(a3-a1)
    span = norm(a3-a1) if ccw else -norm(a1-a3)
    return [(ux + r*math.cos(a1+span*i/n), uy + r*math.sin(a1+span*i/n)) for i in range(n+1)]

def load_board(side):
    path = os.path.join(ROOT, 'kicad', f'hoshidukiyo_{side}', f'hoshidukiyo_{side}.kicad_pcb')
    t = _parse(open(path, encoding='utf-8').read())
    segs = []
    for g in t:
        if not (isinstance(g, list) and g and g[0] in ('gr_line', 'gr_arc')):
            continue
        if _find(g, 'layer')[0][1] != 'Edge.Cuts':
            continue
        s = _xy(_find(g, 'start')[0]); e = _xy(_find(g, 'end')[0])
        segs.append(_arc_pts(s, _xy(_find(g, 'mid')[0]), e) if g[0] == 'gr_arc' else [s, e])
    outline = _chain(segs)

    holes, sockets = [], []
    jack = None
    for fp in _find(t, 'footprint'):
        at = [float(v) for v in _find(fp, 'at')[0][1:]]
        x, y, rot = at[0], at[1], (at[2] if len(at) > 2 else 0.0)
        pads = []
        for p in _find(fp, 'pad'):
            pa = [float(v) for v in _find(p, 'at')[0][1:]]
            a = -math.radians(rot)
            px = x + pa[0]*math.cos(a) - pa[1]*math.sin(a)
            py = y + pa[0]*math.sin(a) + pa[1]*math.cos(a)
            pads.append((px, -py, p[2], _find(p, 'layers')[0][1]))
        if 'TRRS' in fp[1]:
            jack = (x, -y, rot)
        if 'MountingHole' in fp[1]:
            holes.append((x, -y))
        elif fp[1].startswith('kbd_SW:CherryMX_Hotswap'):
            # ソケット中央 (スイッチ座標 (-0.6,-3.8)) に支えブロック
            a = -math.radians(rot)
            cx = x + (-0.6)*math.cos(a) - (-3.8)*math.sin(a)
            cy = y + (-0.6)*math.sin(a) + (-3.8)*math.cos(a)
            sockets.append((cx, -cy, rot))
        else:
            pass
    # LED の光穴 (MountingHole だが SK6812 のパッドがすぐ横にある) を除外して、本当の取付穴だけ残す
    led_pads = [(px, py) for fp in _find(t, 'footprint') if 'LED_SK6812' in fp[1]
                for px, py in [_led_center(fp)]]
    mount = [h for h in holes if min((math.hypot(h[0]-lx, h[1]-ly) for lx, ly in led_pads), default=99) > 1.0]
    return outline, mount, sockets, jack

def _chain(segs, tol=0.1):
    """端点が少しずれている Edge.Cuts をつないで 1 つの閉じた外形にする"""
    segs = [list(sg) for sg in segs]
    ring = segs.pop(0)
    while segs:
        end = np.array(ring[-1])
        best = min([(np.linalg.norm(np.array(sg[0]) - end), i, False) for i, sg in enumerate(segs)] +
                   list((np.linalg.norm(np.array(sg[-1]) - end), i, True) for i, sg in enumerate(segs)))
        d, i, rev = best
        if d > tol:
            raise ValueError(f'Edge.Cuts が閉じていません (すき間 {d:.3f}mm)')
        sg = segs.pop(i)
        ring += (sg[::-1] if rev else sg)[1:]
    poly = Polygon(ring)
    return poly if poly.is_valid else poly.buffer(0)

def load_acrylic(side):
    """DXF の一番外側の輪郭を STL 座標で返す (DXF は 180° 回転して描かれている)"""
    msp = ezdxf.readfile(os.path.join(ROOT, ACRYLIC_DXF[side])).modelspace()
    lines = []
    for e in msp:
        if e.dxftype() == 'POINT':
            continue
        pts = [(round(-q.x, 3), round(-q.y, 3)) for q in ezdxf.path.make_path(e).flattening(0.02)]
        if len(pts) > 1:
            lines.append(LineString(pts))
    polys = list(shapely.ops.polygonize(shapely.ops.unary_union(lines)))
    return Polygon(max(polys, key=lambda q: q.area).exterior)

def _led_center(fp):
    at = [float(v) for v in _find(fp, 'at')[0][1:]]
    return at[0], -at[1]

# ---------------------------------------------------------------- 形状ユーティリティ
def to_cs(poly):
    poly = shapely.geometry.polygon.orient(poly, 1.0)
    rings = [np.array(poly.exterior.coords[:-1])]
    rings += [np.array(i.coords[:-1])[::-1] for i in poly.interiors]
    return m3d.CrossSection([r.tolist() for r in rings])

def extrude(poly, z0, z1):
    if poly.geom_type == 'MultiPolygon':
        out = None
        for p in poly.geoms:
            s = extrude(p, z0, z1)
            out = s if out is None else out + s
        return out
    return m3d.Manifold.extrude(to_cs(poly), z1 - z0).translate([0, 0, z0])

def cyl(x, y, r, z0, z1, r_top=None):
    return m3d.Manifold.cylinder(z1 - z0, r, r if r_top is None else r_top, 48).translate([x, y, z0])

def prism_xz(pts, width):
    """(n, z) の断面を幅 width で押し出し、n=+x 方向・幅は y 方向の中心合わせ"""
    cs = m3d.CrossSection([pts])
    return m3d.Manifold.extrude(cs, width).translate([0, 0, -width/2]).rotate([90, 0, 0])

def place(man, x, y, ang_deg):
    return man.rotate([0, 0, ang_deg]).translate([x, y, 0])

# ---------------------------------------------------------------- TRRS ジャック
def jack_cuts(outline, jack):
    x, y, rot = jack
    # 足跡の長手方向は KiCad ローカル y。STL 座標 (y 反転) での向き
    a = -math.radians(rot)
    ax = np.array([-math.sin(a), -math.cos(a)])   # ローカル +y 方向 (STL 座標)
    ends = [np.array([x, y]) + sgn * ax * 6.0 for sgn in (1, -1)]
    # 基板の端に近いほうが差し込み口
    mouth = min(ends, key=lambda e: outline.exterior.distance(Point(*e)))
    out = (mouth - np.array([x, y])) / 6.0
    side = np.array([-out[1], out[0]])
    c = np.array([x, y])
    def rect(p0, along, length, width):
        q = [p0 + side * width / 2, p0 + side * width / 2 + along * length,
             p0 - side * width / 2 + along * length, p0 - side * width / 2]
        return Polygon([tuple(v) for v in q])
    body = rect(c - out * JACK_BODY_L / 2, out, JACK_BODY_L + 30, JACK_BODY_W)
    opening = rect(mouth, out, 30, JACK_OPEN_W)
    inset = outline.exterior.distance(Point(*mouth))
    return body, opening, f'差し込み口は基板端から {inset:.2f}mm 内側'

# ---------------------------------------------------------------- スナップ爪の位置
def tab_sites(cavity, avoid):
    ring = LineString(cavity.exterior.coords)
    L = ring.length
    n = max(4, round(L / TAB_SPACING))
    sites = []
    coords = np.array(cavity.exterior.coords)
    for k in range(n * 8):
        s = (k + 0.5) * L / (n * 8)
        p = ring.interpolate(s)
        # 直線部分 (前後 TAB_W/2+3 mm が同じ向き) だけ
        a = ring.interpolate((s - TAB_W/2 - 3) % L); b = ring.interpolate((s + TAB_W/2 + 3) % L)
        a2 = ring.interpolate((s - 0.5) % L); b2 = ring.interpolate((s + 0.5) % L)
        d1 = np.array([b.x - a.x, b.y - a.y]); d2 = np.array([b2.x - a2.x, b2.y - a2.y])
        if np.linalg.norm(d1) < TAB_W + 5.9:   # 角を含む
            continue
        cosang = d1 @ d2 / (np.linalg.norm(d1) * np.linalg.norm(d2))
        if cosang < 0.999:
            continue
        if p.distance(avoid) < 8:
            continue
        sites.append((s, p, d2 / np.linalg.norm(d2)))
    # 外周に沿ってなるべく均等に n 個選ぶ
    chosen = []
    for k in range(n):
        target = k * L / n
        best = min(sites, key=lambda q: min(abs(q[0] - target), L - abs(q[0] - target)))
        if all(min(abs(best[0]-c[0]), L-abs(best[0]-c[0])) > TAB_SPACING * 0.5 for c in chosen):
            chosen.append(best)
    return chosen

# ---------------------------------------------------------------- 本体
def build(side):
    outline, mount, sockets, jack = load_board(side)
    acrylic = load_acrylic(side)
    assert outline.difference(acrylic).area < 1.0, 'アクリル外形が基板外形を覆っていません'
    cavity = acrylic.buffer(CLR, join_style='mitre')
    outer = cavity.buffer(WALL, join_style='round', quad_segs=8)
    trrs, trrs_open, jack_info = jack_cuts(outline, jack)

    body = extrude(outer, 0, WALL_TOP) - extrude(cavity, FLOOR_T, WALL_TOP + 5)

    # 基板受けの柱 + 位置決めピン (取付穴のみ)
    for x, y in mount:
        body += cyl(x, y, POST_R, FLOOR_T - 0.01, PCB_Z)
        body += cyl(x, y, PIN_R, PCB_Z - 0.01, PCB_Z + PCB_T + PIN_UP - 0.3)
        body += cyl(x, y, PIN_R, PCB_Z + PCB_T + PIN_UP - 0.3, PCB_Z + PCB_T + PIN_UP, PIN_R - 0.3)

    # ホットスワップソケットの下の支えブロック (打鍵で基板がたわまないように)
    blk_top = PCB_Z - SOCKET_H - SOCKET_GAP
    for x, y, rot in sockets:
        b = affinity.rotate(box(x - 1.5, y - 1.0, x + 1.5, y + 1.0), rot, origin=(x, y))
        if b.within(cavity) and b.distance(trrs) > 1:
            body += extrude(b, FLOOR_T - 0.01, blk_top)

    # TRRS ジャックの逃げ (床を貫通 + 壁を基板下面まで開ける)
    body -= extrude(trrs, -1, PCB_Z)
    body -= extrude(trrs_open, -1, JACK_OPEN_TOP)

    # スナップ爪
    for s, p, t in tab_sites(cavity, trrs.union(trrs_open).union(USB_ZONE[side])):
        ang = math.degrees(math.atan2(t[1], t[0]))   # 接線方向
        # 内側法線 (外周は反時計回りなので左手側が内側)
        nx, ny = -t[1], t[0]
        if not cavity.contains(Point(p.x + nx*0.5, p.y + ny*0.5)):
            nx, ny = -nx, -ny
        nang = math.degrees(math.atan2(ny, nx))
        z_slot = FLOOR_T + 1.0
        # スリット 2 本
        for sgn in (-1, 1):
            off = sgn * (TAB_W/2 + SLOT_W/2)
            c = Point(p.x + t[0]*off, p.y + t[1]*off)
            slot = affinity.rotate(box(-WALL - 1, -SLOT_W/2, 0.3, SLOT_W/2), nang, origin=(0, 0))
            slot = affinity.translate(slot, c.x, c.y)
            body -= extrude(slot, z_slot, WALL_TOP + 5)
        # 爪 (断面: n=0 が内壁面, n<0 が壁の中)
        zb = PLATE_TOP + HOOK_CLR
        pts = [(-WALL + 0.02, PLATE_TOP - 0.6), (-0.02, PLATE_TOP - 0.6), (-0.02, zb), (HOOK, zb),
               (0.0, zb + HOOK_H), (-WALL + 0.02, zb + HOOK_H)]
        hook = prism_xz(pts, TAB_W - 0.4)
        body += place(hook, p.x, p.y, nang)
        # 受け台 (アクリルを下から受けて、爪とで上下からはさむ。下面は 45° でサポート不要)
        lp = [(-0.3, PLATE_BOTTOM - LEDGE_H - LEDGE - 0.3), (-0.02, PLATE_BOTTOM - LEDGE_H - LEDGE - 0.02),
              (LEDGE, PLATE_BOTTOM - LEDGE_H), (LEDGE, PLATE_BOTTOM), (-0.3, PLATE_BOTTOM)]
        body += place(prism_xz(lp, TAB_W - 0.4), p.x, p.y, nang)

    mesh = body.to_mesh()
    tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
    tm.merge_vertices()
    return tm, dict(jack=jack_info, mount=len(mount), sockets=len(sockets), tabs=len(tab_sites(cavity, trrs.union(trrs_open).union(USB_ZONE[side]))))

def main():
    sides = sys.argv[1:] or ['left', 'right']
    outdir = os.path.join(ROOT, 'case', 'vr4.1')
    os.makedirs(outdir, exist_ok=True)
    for side in sides:
        tm, info = build(side)
        fn = os.path.join(outdir, f'hoshidukiyo_{side}_vr4.1.stl')
        tm.export(fn)
        print(f'{side}: {fn}  volume={tm.volume/1000:.1f}cm3  size={np.round(tm.extents,1).tolist()} '
              f'watertight={tm.is_watertight} {info}')
    print(f'PCB下面 z={PCB_Z}, アクリル {PLATE_BOTTOM:.1f}〜{PLATE_TOP:.1f}, 壁上端 {WALL_TOP:.1f}')

if __name__ == '__main__':
    main()
