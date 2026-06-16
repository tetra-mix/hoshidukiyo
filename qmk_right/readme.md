# hoshidukiyo

Split JIS keyboard for two Pro Micro compatible controllers.

## Firmware Notes

- Split transport: I2C over TRRS (`VCC`, `GND`, `SDA`, `SCL`)
- Master side: right half
- RGB: SK6812MINI-E per-key lighting on both halves
- Layout source: `layout/keyboard-layout.json`

The unlabeled switch shown near the left thumb cluster in the layout artwork is a physical reset switch on the PCB, so it is not part of the QMK key matrix.

## Build

After placing this keyboard in your QMK `keyboards/hoshidukiyo` directory:

```sh
qmk compile -kb hoshidukiyo -km default
```

## Flash

Because this board uses `MASTER_RIGHT`, connect USB to the right half for normal use.

Flash both halves with the same firmware.

## Bootloader

- Physical reset switch on each half
- Bootmagic using the top-left matrix key while plugging in
- `QK_BOOT` on the Fn layer
