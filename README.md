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
├── dxf/                       アクリル・筐体用の DXF
├── case/                      3D プリント筐体
│   ├── vr4.0/                   現行版（ネジなし）
│   └── tools/case_gen.py        vr4.0 の生成スクリプト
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
| `kicad/lib/KiCAD_FootPrint/` | MIT（Salicylic_acid3、[`Licence.txt`](kicad/lib/KiCAD_FootPrint/Licence.txt)） |
| `kicad/lib/Keebio-Parts.pretty/` | MIT（Keebio、[`LICENSE`](kicad/lib/Keebio-Parts.pretty/LICENSE)） |
| `kicad/lib/3dmodels/` のうち KiCad 公式モデル | CC-BY-SA 4.0 + 例外（KiCad ライブラリのライセンス） |
