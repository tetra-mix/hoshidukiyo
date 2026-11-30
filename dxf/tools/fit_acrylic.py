#!/usr/bin/env python3
"""アクリルプレートの DXF を「ピタッと」はまる寸法に直すスクリプト

- スイッチ穴: 元データは 14.25mm 角。レーザーのカーフ (切り幅) で実寸はさらに 0.1〜0.2mm
  大きくなり、MX スイッチ (規格 14.0mm) がガタつく。基板のスイッチ中心に合わせて
  CUTOUT mm 角で描き直す (カーフで実寸がおよそ 14.0〜14.05mm になる値)。
- 穴径テスト片 dxf/fit_test.dxf も作る (CUTOUT 前後 5 種類)。

  pip install ezdxf
  python3 dxf/tools/fit_acrylic.py
"""
import os, re, math
import ezdxf
from shapely.geometry import Polygon

CUTOUT = 13.9                                   # 描くスイッチ穴の一辺 [mm]
TEST_SIZES = [13.8, 13.85, 13.9, 13.95, 14.0]   # テスト片の穴

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FILES = {
    'left':  ['left_nome_mcu.dxf', 'left_comp_dxf.dxf'],
    'right': ['right_nome_mcu_1.dxf', 'right_nome_mcu_2.dxf', 'right_comp_dxf.dxf', 'right_none_mcu.dxf'],
}

def switch_centers(side):
    """KiCad 基板からスイッチ中心を DXF 座標 (X=-x, Y=+y: 180° 回転) で取る"""
    s = open(os.path.join(ROOT, 'kicad', f'hoshidukiyo_{side}', f'hoshidukiyo_{side}.kicad_pcb'), encoding='utf-8').read()
    out = []
    for m in re.finditer(r'\(footprint "kbd_SW:[^"]+"\s*\(layer "[^"]+"\)\s*\(uuid "[^"]+"\)\s*\(at ([-\d.]+) ([-\d.]+)', s):
        out.append((-float(m.group(1)), float(m.group(2))))
    return out

def square(cx, cy, size, ang):
    h = size / 2; c, s = math.cos(ang), math.sin(ang)
    return [(cx + x*c - y*s, cy + x*s + y*c) for x, y in ((-h, -h), (h, -h), (h, h), (-h, h))]

def fix(path, centers):
    doc = ezdxf.readfile(path); msp = doc.modelspace(); n = 0
    for e in list(msp.query('LWPOLYLINE')):
        if not e.closed: continue
        pts = [p[:2] for p in e.get_points('xy')]
        P = Polygon(pts)
        if not 150 < P.area < 260: continue          # スイッチ穴だけ (14mm 前後の角穴)
        c = P.centroid
        cx, cy = min(centers, key=lambda q: math.hypot(q[0] - c.x, q[1] - c.y))
        if math.hypot(cx - c.x, cy - c.y) > 0.5:
            raise SystemExit(f'{path}: スイッチ中心と合わない穴があります ({c.x:.2f},{c.y:.2f})')
        r = P.minimum_rotated_rectangle.exterior.coords
        ang = math.atan2(r[1][1] - r[0][1], r[1][0] - r[0][0]) % (math.pi / 2)
        e.set_points(square(cx, cy, CUTOUT, ang), format='xy'); e.closed = True
        n += 1
    doc.saveas(path)
    return n

def test_piece():
    doc = ezdxf.new('R2010'); doc.header['$INSUNITS'] = 4; msp = doc.modelspace()
    pitch, m = 17.0, 3.0
    w = pitch * len(TEST_SIZES) + m; h = 14.0 + 2 * m + 3.0
    msp.add_lwpolyline([(0, 0), (w, 0), (w, h), (0, h)], close=True, dxfattribs={'color': 1})
    for i, s in enumerate(TEST_SIZES):
        cx = m + pitch * i + 7.0 + 1.0; cy = m + 7.0
        msp.add_lwpolyline(square(cx, cy, s, 0), close=True, dxfattribs={'color': 1})
        for k in range(i + 1):                       # 刻印: 左から 1〜5 個の点 (赤以外 = 彫刻)
            msp.add_circle((cx - 4 + 2 * k, h - 1.8), 0.4, dxfattribs={'color': 5})
    path = os.path.join(ROOT, 'dxf', 'fit_test.dxf'); doc.saveas(path)
    return path, w, h

if __name__ == '__main__':
    for side, files in FILES.items():
        cs = switch_centers(side)
        for f in files:
            print(f, fix(os.path.join(ROOT, 'dxf', f), cs), 'holes ->', CUTOUT)
    p, w, h = test_piece(); print(p, f'{w:.0f}x{h:.0f}mm')
