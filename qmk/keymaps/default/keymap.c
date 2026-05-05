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
        JP_3,    JP_8,
        JP_2,    JP_4,    JP_7,    JP_9,
        JP_ZKHK, JP_1,    JP_5,    JP_6,    JP_0,    JP_MINS, S(KC_6), JP_YEN,

        JP_E,    JP_I,
        JP_W,    JP_R,    JP_U,    JP_O,
        KC_TAB,  JP_Q,    JP_T,    JP_Y,    JP_P,    S(KC_2), JP_UNDS, KC_LBRC,

        JP_D,    JP_K,
        JP_S,    JP_F,    JP_J,    JP_L,
        KC_LCTL, JP_A,    JP_G,    JP_H,    JP_SCLN, JP_COLN, KC_UP,   KC_RBRC,

        JP_C,    JP_COMM,
        JP_X,    JP_V,    JP_M,    JP_DOT,
        KC_LSFT, JP_Z,    JP_B,    JP_N,    JP_SLSH, KC_LEFT, KC_DOWN, KC_RGHT,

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
