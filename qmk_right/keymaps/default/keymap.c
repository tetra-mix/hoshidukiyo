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
        JP_8,
        JP_7,    JP_9,
        JP_6,    JP_0,    JP_MINS, S(KC_6), JP_YEN,

        JP_I,
        JP_U,    JP_O,
        JP_Y,    JP_P,    S(KC_2), JP_UNDS, KC_LBRC,

        JP_K,
        JP_J,    JP_L,
        JP_H,    JP_SCLN, JP_COLN, KC_UP,   KC_RBRC,

        JP_COMM,
        JP_M,    JP_DOT,
        JP_N,    JP_SLSH, KC_LEFT, KC_DOWN, KC_RGHT,

        JP_HENK, KC_BSPC, LT(_FN, KC_ENT)
    ),

    [_FN] = LAYOUT(
        KC_F8,
        KC_F7,   KC_F9,
        KC_F6,   KC_F10,  KC_F11,  KC_F12,  KC_DEL,

        _______,
        _______, _______,
        KC_HOME, KC_END,  _______, _______, _______,

        _______,
        _______, _______,
        KC_LEFT, UG_TOGG, UG_NEXT, KC_PGUP, QK_BOOT,

        _______,
        KC_MPLY, KC_MPRV,
        KC_MUTE, UG_HUEU, UG_HUED, UG_VALU, UG_VALD,

        _______, KC_DEL,  _______
    )
};
