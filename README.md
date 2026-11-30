# 星月夜

## フォルダ構成

```
.
├── kicad/                     KiCad 9 のプロジェクト
│   ├── hoshidukiyo_left/        左手側の基板
│   ├── hoshidukiyo_right/       右手側の基板
│   ├── hoshidukiyo_left_plate/  左手側のスイッチプレート（アクリル）
│   ├── hoshidukiyo_right_plate/ 右手側のスイッチプレート（アクリル）
│   ├── step/                    基板の STEP 書き出し
│   └── lib/                     全プロジェクト共通のライブラリ
│       ├── hoshidukiyo.kicad_sym   シンボル
│       ├── hoshidukiyo.pretty/     フットプリント（XCL103）
│       ├── 3dmodels/               3D モデルと生成スクリプト
│       ├── KiCAD_FootPrint/        Salicylic-acid3 のライブラリ
│       └── Keebio-Parts.pretty/    Keebio のライブラリ
├── dxf/                       アクリル・筐体用の DXF（穴の調整は dxf/tools/fit_acrylic.py、試し切りは fit_test.dxf）
├── case/                      3D プリント筐体
│   ├── vr4.1/                   現行版（ネジなし）
│   └── tools/case_gen.py        vr4.1 の生成スクリプト
├── firmware/
│   ├── qmk/                     QMK（左右）
│   ├── qmk_right/               QMK（右のみ）
│   └── hoshidukiyo_default.hex
└── layout/                    キー配列（keyboard-layout-editor）
```

ライブラリのパスはすべて `${KIPRJMOD}/../lib/...` の相対パスなので、リポジトリをどこに clone しても KiCad でそのまま開けます。
KiCad 標準ライブラリ（MountingHole など）と、リポジトリに含まれていない `kbd` シンボルライブラリはグローバル設定のものを使います。

### フットプリントライブラリ
* 下記リンクを使用
* https://github.com/Salicylic-acid3/KiCAD_FootPrint
* https://github.com/keebio/Keebio-Parts.pretty

## Issue
* qmk_rightだと右側が動くが左込みのqmkだと動かない
 * おそらくsplitの問題？

旧筐体 vr3.x（Fusion 360 の f3d・STL・3MF）は `release/vr3.2` ブランチの `3DCase/` に残してあります。

## ライセンス

| 対象 | ライセンス |
|---|---|
| 基板・プレート・筐体・DXF・スクリプトなど（下記以外） | MIT（[`LICENSE`](LICENSE)） |
| `firmware/`（QMK） | GPL-2.0-or-later（[`firmware/LICENSE`](firmware/LICENSE)） |

### 他の人が作ったデータ

| データ | 使っている場所 | 出どころ | ライセンス |
|---|---|---|---|
| フットプリント kbd_Parts / kbd_SW / kbd_SW_Hole / kbd_Hole、シンボル Salicylic_kbd | `kicad/lib/KiCAD_FootPrint/`、基板・回路図 | [Salicylic-acid3/KiCAD_FootPrint](https://github.com/Salicylic-acid3/KiCAD_FootPrint) | MIT（© 2020 Salicylic_acid3、[`Licence.txt`](kicad/lib/KiCAD_FootPrint/Licence.txt)） |
| フットプリント Keebio-Parts（ArduinoProMicro など） | `kicad/lib/Keebio-Parts.pretty/`、基板 | [keebio/Keebio-Parts.pretty](https://github.com/keebio/Keebio-Parts.pretty) | MIT（© 2018 Keebio、[`LICENSE`](kicad/lib/Keebio-Parts.pretty/LICENSE)） |
| シンボル kbd（ProMicro、SW_PUSH） | 回路図に埋め込み | [foostan/kbd](https://github.com/foostan/kbd) | MIT（© 2020 foostan） |
| KiCad 標準のシンボル・フットプリント（Device、power、MountingHole など） | 回路図・基板に埋め込み | KiCad 公式ライブラリ | CC-BY-SA 4.0 + 例外（設計に使うだけなら制限なし） |
| 3D モデル `D_DO-35_SOD27_P7.62mm_Horizontal.step`、`PinHeader_1x02_P2.54mm_Vertical.step` | `kicad/lib/3dmodels/hoshidukiyo.3dshapes/` | KiCad 公式ライブラリ | CC-BY-SA 4.0 + 例外 |
| シンボル C-EUC0603、GND1（IchigoMintG-eagle-import） | 右手側の回路図に埋め込み | 不明（Eagle からの取り込み。汎用のコンデンサと GND の記号） | 不明 |

XCL103 のシンボル・フットプリント（`kicad/lib/hoshidukiyo.*`）と、`kicad/lib/3dmodels/` の上記以外の 3D モデルは、このリポジトリで作ったものです。
