// Copyright 2026 tetra-mix
// SPDX-License-Identifier: GPL-2.0-or-later

#include QMK_KEYBOARD_H
#include "keymap_japanese.h"

enum layers {
    _BASE,
    _FN,
};

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [_BASE] = LAYOUT(
        JP_HASH, JP_LPRN,
        JP_DQUO, JP_DLR,  JP_QUOT, JP_RPRN,
        JP_ZKHK, JP_EXLM, JP_PERC, JP_AMPR, JP_0,    JP_EQL,  JP_TILD, JP_PIPE,

        KC_E,    KC_I,
        KC_W,    KC_R,    KC_U,    KC_O,
        KC_TAB,  KC_Q,    KC_T,    KC_Y,    KC_P,    JP_AT,   JP_MINS, JP_LCBR,

        KC_D,    KC_K,
        KC_S,    KC_F,    KC_J,    KC_L,
        KC_LCTL, KC_A,    KC_G,    KC_H,    JP_SCLN, JP_COLN, KC_UP,   JP_RBRC,

        KC_C,    JP_LABK,
        KC_X,    KC_V,    KC_M,    JP_RABK,
        KC_LSFT, KC_Z,    KC_B,    KC_N,    JP_QUES, KC_LEFT, KC_DOWN, KC_RGHT,

        KC_LGUI, KC_LALT, JP_HENK, KC_BSPC,
        LT(_FN, KC_SPC), LT(_FN, KC_ENT)
    ),

    [_FN] = LAYOUT(
        KC_F3,   KC_F8,
        KC_F2,   KC_F4,   KC_F7,   KC_F9,
        KC_ESC,  KC_F1,   KC_F5,   KC_F6,   KC_F10,  KC_F11,  KC_F12,  KC_DEL,

        _______, _______,
        _______, _______, _______, _______,
        _______, _______, _______, KC_HOME, KC_END,  _______, _______, _______,

        _______, _______,
        _______, _______, _______, _______,
        KC_CAPS, _______, _______, KC_LEFT, UG_TOGG, UG_NEXT, KC_PGUP, QK_BOOT,

        _______, KC_MNXT,
        _______, _______, KC_MPLY, KC_MPRV,
        _______, _______, _______, KC_MUTE, UG_HUEU, UG_HUED, UG_VALU, UG_VALD,

        _______, _______, _______, KC_DEL,
        _______, _______
    )
};
