#!/usr/bin/env python3
"""基板ファイルの各フットプリントに 3D モデルを割り当てる (配線・回路は変更しない)

  python3 kicad/lib/3dmodels/assign_models.py
"""
import os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))  # kicad/
D = '${KIPRJMOD}/../lib/3dmodels/hoshidukiyo.3dshapes/'

# フットプリント → [(モデル, offset(xyz), rotate(xyz), hide)]
# offset はモデル座標 (y 上向き)
MX = (D + 'MX_Switch_Kailh_Hotswap.step', (0, 0, 0), (0, 0, 0), False)
MODELS = {
    'kbd_SW:CherryMX_Hotswap_1u':   [MX, (D + 'Keycap_1u.step', (0, 0, 0), (0, 0, 0), True)],
    'kbd_SW:CherryMX_Hotswap_1.5u': [MX, (D + 'Keycap_1.5u.step', (0, 0, 0), (0, 0, 0), True)],
    'kbd_Parts:LED_SK6812MINI-E_BL': [(D + 'LED_SK6812MINI-E_Reverse.step', (0, 0, 0), (0, 0, 0), False)],
    # 1N4148 スルーホール (DO-35)
    'kbd_Parts:Diode_TH_SMD_double': [(D + 'D_DO-35_SOD27_P7.62mm_Horizontal.step', (-3.9, 0, 0), (0, 0, 0), False)],
    'kbd_Parts:TRRS_MJ-4PP-9':       [(D + 'Jack_3.5mm_MJ-4PP-9.step', (0, 0, 0), (0, 0, 0), False)],
    'Keebio-Parts:ArduinoProMicro':  [(D + 'Arduino_Pro_Micro_Socketed.step', (0, 0, 0), (0, 0, 0), False)],
    'kbd_Parts:ResetSW':             [(D + 'SW_Tactile_6x3.5mm_2P_Rear.step', (0, 0, 0), (0, 0, 0), False)],
    'kbd_Parts:Battery_BMP_2pin':    [(D + 'PinHeader_1x02_P2.54mm_Vertical.step', (0, 1.544, 0), (0, 0, 0), False)],
    'hoshidukiyo:XCL103':            [(D + 'Module_XCL103.step', (0, 0, 0), (0, 0, 0), False)],
}

def block_end(s, i):
    depth, j, ins = 0, i, False
    while True:
        ch = s[j]
        if ins:
            if ch == '\\': j += 1
            elif ch == '"': ins = False
        elif ch == '"': ins = True
        elif ch == '(': depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0: return j
        j += 1

def model_text(path, off, rot, hide):
    f = lambda v: ' '.join(f'{x:g}' for x in v)
    h = '\t\t\t(hide yes)\n' if hide else ''
    return (f'\t\t(model "{path}"\n{h}'
            f'\t\t\t(offset\n\t\t\t\t(xyz {f(off)})\n\t\t\t)\n'
            f'\t\t\t(scale\n\t\t\t\t(xyz 1 1 1)\n\t\t\t)\n'
            f'\t\t\t(rotate\n\t\t\t\t(xyz {f(rot)})\n\t\t\t)\n\t\t)\n')

def process(path):
    s = open(path, encoding='utf-8').read()
    out, pos, n = [], 0, 0
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"', s):
        lib = m.group(1)
        if lib not in MODELS: continue
        a = m.start() + 1; b = block_end(s, a)
        fp = s[a:b]
        # 既存の model を削除
        while True:
            k = fp.find('\n\t\t(model ')
            if k < 0: break
            e = block_end(fp, k + 3)
            fp = fp[:k] + fp[e + 1:]
        fp = fp.rstrip() + '\n' + ''.join(model_text(*mm) for mm in MODELS[lib]) + '\t'
        out.append(s[pos:a]); out.append(fp); pos = b
        n += 1
    out.append(s[pos:])
    open(path, 'w', encoding='utf-8').write(''.join(out))
    print(path, n, 'footprints')

for side in ('left', 'right'):
    process(os.path.join(ROOT, f'hoshidukiyo_{side}', f'hoshidukiyo_{side}.kicad_pcb'))
