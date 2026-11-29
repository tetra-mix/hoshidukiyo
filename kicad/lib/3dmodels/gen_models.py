#!/usr/bin/env python3
"""星月夜 用の 3D モデル (STEP) を寸法から作るスクリプト

KiCad 公式ライブラリにない部品を、データシートの代表寸法から簡略形状で作ります。
  pip install cadquery-ocp
  python3 kicad/lib/3dmodels/gen_models.py

座標は KiCad の 3D モデルの決まりどおり: 原点 = フットプリント原点, z=0 が基板の表面 (F.Cu),
基板の裏面は z=-1.6, モデルの +y はフットプリントの -y (上向き)。
"""
import os, math
from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir, gp_Vec, gp_Trsf
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_Transform
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TDataStd import TDataStd_Name
from OCP.Interface import Interface_Static

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hoshidukiyo.3dshapes')
PCB = 1.6

# ---------------------------------------------------------------- 形状ヘルパ (引数はフットプリント座標: y 下向き)
def box(x0, x1, y0, y1, z0, z1):
    # フットプリントの y を反転してモデル座標へ
    ya, yb = sorted((-y0, -y1))
    return BRepPrimAPI_MakeBox(gp_Pnt(min(x0, x1), ya, z0), abs(x1 - x0), yb - ya, z1 - z0).Shape()

def boxc(cx, cy, w, h, z0, z1):
    return box(cx - w/2, cx + w/2, cy - h/2, cy + h/2, z0, z1)

def cyl(cx, cy, r, z0, z1):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(cx, -cy, z0), gp_Dir(0, 0, 1)), r, z1 - z0).Shape()

def cyl_y(cx, cy0, cy1, cz, r):
    """フットプリント y 方向の円柱"""
    a, b = sorted((-cy0, -cy1))
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(cx, a, cz), gp_Dir(0, 1, 0)), r, b - a).Shape()

def frustum(cx, cy, w0, h0, z0, w1, h1, z1):
    def sq(w, h, z):
        p = BRepBuilderAPI_MakePolygon()
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p.Add(gp_Pnt(cx + dx*w/2, -cy + dy*h/2, z))
        p.Close()
        return p.Wire()
    t = BRepOffsetAPI_ThruSections(True, True)
    t.AddWire(sq(w0, h0, z0)); t.AddWire(sq(w1, h1, z1))
    t.Build()
    return t.Shape()

def fuse(*shapes):
    s = shapes[0]
    for o in shapes[1:]:
        s = BRepAlgoAPI_Fuse(s, o).Shape()
    return s

def cut(a, *bs):
    for b in bs:
        a = BRepAlgoAPI_Cut(a, b).Shape()
    return a

# ---------------------------------------------------------------- 色付き STEP 書き出し
COL = {
    'black': (0.08, 0.08, 0.09), 'dark': (0.22, 0.22, 0.24), 'gray': (0.55, 0.55, 0.58),
    'metal': (0.80, 0.80, 0.82), 'gold': (0.85, 0.68, 0.25), 'red': (0.80, 0.10, 0.10),
    'white': (0.94, 0.94, 0.92), 'lens': (0.95, 0.95, 0.80), 'blue': (0.10, 0.20, 0.55),
    'green': (0.10, 0.45, 0.25), 'keycap': (0.90, 0.90, 0.88),
}

def write(name, parts):
    doc = TDocStd_Document(TCollection_ExtendedString('XmlOcaf'))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for i, (shape, color) in enumerate(parts):
        lab = st.AddShape(shape, False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(f'{name}_{i}'))
        r, g, b = COL[color]
        ct.SetColor(lab, Quantity_Color(r, g, b, Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    Interface_Static.SetCVal_s('write.step.unit', 'MM')
    w = STEPCAFControl_Writer()
    w.SetColorMode(True); w.SetNameMode(True)
    w.Transfer(doc, STEPControl_AsIs)
    path = os.path.join(OUT, name + '.step')
    w.Write(path)
    print('wrote', path)

# ---------------------------------------------------------------- 部品
def mx_switch_hotswap():
    """Cherry MX 互換スイッチ + Kailh MX ホットスワップソケット (基板裏)"""
    bottom = boxc(0, 0, 14.0, 14.0, 0.0, 5.0)
    top = frustum(0, 0, 14.6, 14.6, 5.0, 10.6, 10.6, 11.6)
    stem = fuse(boxc(0, 0, 4.1, 1.17, 11.6, 15.2), boxc(0, 0, 1.17, 4.1, 11.6, 15.2), boxc(0, 0, 5.5, 5.5, 11.0, 11.6))
    post = cyl(0, 0, 1.95, -3.2, 0.0)
    pegs = fuse(cyl(-5.08, 0, 0.85, -3.2, 0.0), cyl(5.08, 0, 0.85, -3.2, 0.0))
    pins = fuse(cyl(-3.81, -2.54, 0.75, -3.3, 0.0), cyl(2.54, -5.08, 0.75, -3.3, 0.0))
    zb0, zb1 = -PCB - 1.8, -PCB
    sock = fuse(box(-5.9, -0.4, -4.4, -0.7, zb0, zb1), box(-1.6, 4.6, -7.0, -3.1, zb0, zb1))
    sock = cut(sock, cyl(-3.81, -2.54, 1.5, zb0 - 1, zb1 + 1), cyl(2.54, -5.08, 1.5, zb0 - 1, zb1 + 1))
    tabs = fuse(boxc(-7.0, -2.58, 2.4, 1.6, zb1 - 0.2, zb1), boxc(5.7, -5.12, 2.4, 1.6, zb1 - 0.2, zb1))
    write('MX_Switch_Kailh_Hotswap', [(bottom, 'dark'), (top, 'black'), (stem, 'red'),
                                     (fuse(post, pegs), 'dark'), (pins, 'gold'), (sock, 'black'), (tabs, 'metal')])

def keycap(units):
    w = 19.05 * units - 1.05
    cap = frustum(0, 0, w, 18.0, 11.4, w - 5.5, 12.5, 18.9)
    write(f'Keycap_{units:g}u', [(cap, 'keycap')])

def sk6812mini_e():
    """SK6812MINI-E 逆実装 (基板の穴に本体が入り、足は裏面パッドへ)"""
    body = boxc(0, 0, 3.2, 2.8, -PCB - 0.5, -0.2)
    lens = boxc(0, 0, 2.4, 2.0, -0.2, -0.15)
    legs = [boxc(sx * 2.45, sy * 0.75, 1.7, 0.5, -PCB - 0.15, -PCB) for sx in (-1, 1) for sy in (-1, 1)]
    write('LED_SK6812MINI-E_Reverse', [(body, 'white'), (lens, 'lens'), (fuse(*legs), 'metal')])

def mj_4pp_9(pads):
    """MJ-4PP-9 (3.5mm 4極ジャック, 基板裏面実装)。差し込み口はフットプリント -y 側"""
    z1 = -PCB; z0 = z1 - 5.0; az = z1 - 2.5
    body = box(-3.0, 3.0, -6.1, 5.9, z0, z1)
    body = cut(body, cyl_y(0, -6.2, 5.0, az, 1.8))
    pins = fuse(*[cyl(x, y, 0.4, z1, 1.5) for x, y in pads])
    write('Jack_3.5mm_MJ-4PP-9', [(body, 'black'), (pins, 'metal')])

def pro_micro():
    """Arduino Pro Micro (ピンソケット 5.6mm の上に載せた状態)"""
    zb = 5.6
    board = box(-17.78, 15.24, -9.0, 9.0, zb, zb + 1.6)
    usb = box(-19.3, -13.8, -3.8, 3.8, zb + 1.6, zb + 4.2)
    mcu = boxc(0.5, 0, 7.0, 7.0, zb + 1.6, zb + 2.6)
    sockets = fuse(boxc(0, 7.62, 30.5, 2.54, 0.0, zb), boxc(0, -7.62, 30.5, 2.54, 0.0, zb))
    pins = fuse(*[cyl(-13.97 + 2.54 * i, s * 7.62, 0.32, -3.0, zb + 3.6) for i in range(12) for s in (-1, 1)])
    write('Arduino_Pro_Micro_Socketed', [(board, 'blue'), (usb, 'metal'), (mcu, 'black'), (sockets, 'black'), (pins, 'gold')])

def reset_sw():
    """2 ピン タクトスイッチ 6x3.5mm (低背 2.5mm)。シルクが裏面なので裏面実装"""
    z1 = -PCB
    body = boxc(0, 0, 6.0, 3.5, z1 - 2.5, z1)
    btn = boxc(0, 0, 3.0, 1.6, z1 - 3.3, z1 - 2.5)
    pins = fuse(cyl(3.25, 0, 0.45, z1 - 0.5, 1.0), cyl(-3.25, 0, 0.45, z1 - 0.5, 1.0))
    write('SW_Tactile_6x3.5mm_2P_Rear', [(body, 'black'), (btn, 'white'), (pins, 'metal')])

def xcl103():
    """XCL103 昇圧 DC-DC モジュール (6 ピン, ピンヘッダ実装)"""
    zb = 2.5
    hdr = fuse(boxc(3.81, 3.75, 2.54, 7.62, 0.0, zb), boxc(-3.81, 3.75, 2.54, 7.62, 0.0, zb))
    board = box(-5.0, 5.0, 0.0, 7.5, zb, zb + 1.0)
    ic = boxc(0, 3.75, 2.5, 2.0, zb + 1.0, zb + 2.0)
    pins = fuse(*[cyl(sx * 3.81, y, 0.32, -3.0, zb + 1.8) for sx in (-1, 1) for y in (1.21, 3.75, 6.29)])
    write('Module_XCL103', [(board, 'green'), (hdr, 'black'), (ic, 'dark'), (pins, 'gold')])

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    import re
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    trrs = open(os.path.join(root, 'KiCAD_FootPrint/kbd_Parts/TRRS_MJ-4PP-9.kicad_mod')).read()
    pads = [(float(a), float(b)) for a, b in re.findall(r'\(pad "\w*" thru_hole \w+\s*\(at ([-\d.]+) ([-\d.]+)', trrs)]
    mx_switch_hotswap(); keycap(1); keycap(1.5); sk6812mini_e(); mj_4pp_9(pads)
    pro_micro(); reset_sw(); xcl103()
