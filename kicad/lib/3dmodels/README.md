# 3D モデル

基板 (`kicad/hoshidukiyo_left/right.kicad_pcb`) の全部品に 3D モデルを割り当てています。
パスは `${KIPRJMOD}/../lib/3dmodels/hoshidukiyo.3dshapes/...` なので、リポジトリをどこに置いても KiCad の 3D ビューアで表示されます。

| 部品 | モデル | 出どころ |
|---|---|---|
| MX スイッチ + Kailh ホットスワップソケット | `MX_Switch_Kailh_Hotswap.step` | 寸法から作成 |
| キーキャップ 1u / 1.5u（初期状態は非表示） | `Keycap_1u.step` / `Keycap_1.5u.step` | 寸法から作成 |
| SK6812MINI-E（逆実装） | `LED_SK6812MINI-E_Reverse.step` | 寸法から作成 |
| ダイオード 1N4148（スルーホール） | `D_DO-35_SOD27_P7.62mm_Horizontal.step` | KiCad 公式ライブラリ |
| TRRS ジャック MJ-4PP-9（基板裏） | `Jack_3.5mm_MJ-4PP-9.step` | 寸法から作成 |
| Pro Micro（5.6mm ソケットの上） | `Arduino_Pro_Micro_Socketed.step` | 寸法から作成 |
| リセットスイッチ 2P 6x3.5mm | `SW_Tactile_6x3.5mm_2P_Rear.step` | 寸法から作成 |
| 電池用 2 ピン | `PinHeader_1x02_P2.54mm_Vertical.step` | KiCad 公式ライブラリ |
| XCL103 昇圧モジュール | `Module_XCL103.step` | 寸法から作成 |
| 抵抗・コンデンサ・ピンヘッダ・スライドスイッチ | もともと設定されていた KiCad 標準モデル（`${KICAD9_3DMODEL_DIR}`） | KiCad 公式ライブラリ |
| 取付穴 / LED の光穴 | なし（穴なので部品がない） | — |

- 寸法から作ったモデルは簡略形状です。形を変えたいときは `gen_models.py` を編集して実行してください（`pip install cadquery-ocp`）。
- 割り当て直しは `assign_models.py` で行います。変更するのは各フットプリントの `(model ...)` だけで、配線と回路はそのままです。
- 公式モデルのライセンスは KiCad ライブラリのもの（CC-BY-SA 4.0 + 例外）に従います。
