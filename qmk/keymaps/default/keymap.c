// Copyright 2026 tetra-mix
// SPDX-License-Identifier: GPL-2.0-or-later

#include QMK_KEYBOARD_H
#include <string.h>
#include "config.h"
#include "keymap_japanese.h"
#include "rgblight_drivers.h"

#ifndef SPLIT_TRANSACTION_IDS_USER
#    define SPLIT_TRANSACTION_IDS_USER RPC_ID_LED_FRAME_SYNC
#endif

#include "transactions.h"

uint8_t rgblight_led_index(uint8_t index);

#define RGB_LED_COUNT 38
#define RGB_LEFT_COUNT 16
#define MAX_RIPPLES 6
#define ANIMATION_FRAME_MS 20
#define FRAME_SYNC_INTERVAL_MS 70

#define BRIGHT_STAR_COUNT 7
#define DIM_STAR_COUNT 5
#define AMBIENT_STAR_COUNT (BRIGHT_STAR_COUNT + DIM_STAR_COUNT)
#define MIN_ACTIVE_AMBIENT_STARS 6
#define INVALID_LED_INDEX 0xFF

#define BRIGHT_STAR_WAIT_MIN 500
#define BRIGHT_STAR_WAIT_MAX 2200
#define BRIGHT_STAR_RISE_MIN 260
#define BRIGHT_STAR_RISE_MAX 560
#define BRIGHT_STAR_HOLD_MIN 320
#define BRIGHT_STAR_HOLD_MAX 860
#define BRIGHT_STAR_FALL_MIN 520
#define BRIGHT_STAR_FALL_MAX 1400
#define BRIGHT_STAR_PULSE_MIN 132
#define BRIGHT_STAR_PULSE_MAX 220

#define DIM_STAR_WAIT_MIN 260
#define DIM_STAR_WAIT_MAX 1500
#define DIM_STAR_RISE_MIN 180
#define DIM_STAR_RISE_MAX 360
#define DIM_STAR_HOLD_MIN 220
#define DIM_STAR_HOLD_MAX 520
#define DIM_STAR_FALL_MIN 320
#define DIM_STAR_FALL_MAX 860
#define DIM_STAR_PULSE_MIN 42
#define DIM_STAR_PULSE_MAX 96

#define BRIGHT_STAR_NEIGHBOR_RADIUS 34
#define DIM_STAR_NEIGHBOR_RADIUS 20
#define BRIGHT_STAR_COOLDOWN_MS 1600
#define DIM_STAR_COOLDOWN_MS 700

#define RIPPLE_DELAY_MIN 70
#define RIPPLE_DELAY_MAX 100
#define RIPPLE_FADE_IN_MS 140
#define RIPPLE_LIFETIME_MIN 520
#define RIPPLE_LIFETIME_MAX 900
#define COMET_HEAD_RADIUS 18
#define COMET_TAIL_WIDTH 16
#define COMET_TAIL_LENGTH_MIN 54
#define COMET_TAIL_LENGTH_MAX 96

typedef struct {
    int16_t x;
    int16_t y;
} point_t;

typedef struct {
    uint8_t rgb[RGB_LED_COUNT][3];
} led_frame_t;

typedef struct {
    uint8_t rgb[RGB_LEFT_COUNT][3];
} slave_led_frame_t;

typedef struct {
    bool     active;
    uint32_t pressed_at;
    uint16_t delay_ms;
    uint16_t fade_in_ms;
    uint16_t lifetime_ms;
    uint16_t tail_length;
    uint8_t  strength;
    uint8_t  speed;
    point_t  origin;
} ripple_t;

typedef struct {
    bool     active;
    bool     bright;
    uint8_t  led_index;
    uint32_t phase_started_at;
    uint16_t wait_ms;
    uint16_t rise_ms;
    uint16_t hold_ms;
    uint16_t fall_ms;
    uint8_t  pulse_level;
    uint8_t  color_index;
} ambient_star_t;

static const point_t key_points[MATRIX_ROWS][MATRIX_COLS] = {
    [0] = {{20, 24}, {36, 24}, {52, 20}, {68, 16}, {84, 20}, {100, 24}, {-1, -1}, {-1, -1}},
    [1] = {{20, 40}, {36, 40}, {52, 36}, {68, 32}, {84, 36}, {100, 40}, {-1, -1}, {-1, -1}},
    [2] = {{20, 56}, {36, 56}, {52, 52}, {68, 48}, {84, 52}, {100, 56}, {-1, -1}, {-1, -1}},
    [3] = {{20, 72}, {36, 72}, {52, 68}, {68, 64}, {84, 68}, {100, 72}, {-1, -1}, {-1, -1}},
    [4] = {{-1, -1}, {-1, -1}, {-1, -1}, {64, 88}, {80, 88}, {119, 60}, {-1, -1}, {-1, -1}},
    [5] = {{152, 24}, {168, 20}, {184, 16}, {200, 20}, {216, 24}, {232, 24}, {248, 24}, {264, 24}},
    [6] = {{152, 40}, {168, 36}, {184, 32}, {200, 36}, {216, 40}, {232, 40}, {248, 40}, {264, 40}},
    [7] = {{152, 56}, {168, 52}, {184, 48}, {200, 52}, {216, 56}, {232, 56}, {248, 56}, {264, 56}},
    [8] = {{152, 72}, {168, 68}, {184, 64}, {200, 68}, {216, 72}, {232, 72}, {248, 72}, {264, 72}},
    [9] = {{111, 128}, {168, 88}, {184, 88}, {-1, -1}, {-1, -1}, {-1, -1}, {-1, -1}, {-1, -1}},
};

static const point_t led_points[RGB_LED_COUNT] = {
    {20, 28},  {40, 21},  {60, 16},  {80, 16},  {100, 21},
    {20, 48},  {40, 42},  {60, 37},  {80, 37},  {100, 43},
    {20, 69},  {40, 66},  {60, 59},  {80, 59},  {100, 64},
    {96, 93},
    {154, 21}, {172, 16}, {191, 16}, {209, 21}, {227, 26}, {246, 26}, {264, 26},
    {154, 42}, {172, 37}, {191, 37}, {209, 42}, {227, 47}, {246, 47}, {264, 47},
    {154, 63}, {172, 58}, {191, 58}, {209, 63}, {227, 68}, {246, 68}, {264, 68},
    {152, 93},
};

static ambient_star_t ambient_stars[AMBIENT_STAR_COUNT];
static ripple_t       ripples[MAX_RIPPLES];
static uint32_t       led_recent_used_at[RGB_LED_COUNT];
static slave_led_frame_t slave_led_frame;
static slave_led_frame_t last_synced_slave_led_frame;
static led_frame_t       current_led_frame;
static uint32_t       effect_rng      = 0x71A5C3D9;
static uint32_t       last_frame_time = 0;
static uint32_t       last_sync_time  = 0;

enum layers {
    _BASE,
    _FN,
};

static uint32_t next_random(void) {
    effect_rng = effect_rng * 1664525u + 1013904223u;
    return effect_rng;
}

static uint16_t random_range_u16(uint16_t min, uint16_t max) {
    if (max <= min) {
        return min;
    }
    return min + (next_random() % (max - min + 1));
}

static uint8_t random_range_u8(uint8_t min, uint8_t max) {
    return (uint8_t)random_range_u16(min, max);
}

static uint8_t clamp_u8(uint16_t value) {
    return value > UINT8_MAX ? UINT8_MAX : (uint8_t)value;
}

static bool is_valid_point(point_t point) {
    return point.x >= 0 && point.y >= 0;
}

static uint16_t abs_i16(int16_t value) {
    return value < 0 ? (uint16_t)(-value) : (uint16_t)value;
}

static uint16_t approx_distance(point_t a, point_t b) {
    uint16_t dx  = abs_i16(a.x - b.x);
    uint16_t dy  = abs_i16(a.y - b.y);
    uint16_t max = dx > dy ? dx : dy;
    uint16_t min = dx > dy ? dy : dx;

    return max + (min / 2);
}

static point_t point_offset(point_t point, int16_t dx, int16_t dy) {
    return (point_t){.x = (int16_t)(point.x + dx), .y = (int16_t)(point.y + dy)};
}

static uint8_t triangle_fade(uint16_t elapsed, uint16_t rise, uint16_t hold, uint16_t fall) {
    if (elapsed < rise) {
        return (uint8_t)(((uint32_t)elapsed * 255u) / rise);
    }

    elapsed -= rise;
    if (elapsed < hold) {
        return 255;
    }

    elapsed -= hold;
    if (elapsed < fall) {
        return (uint8_t)(((uint32_t)(fall - elapsed) * 255u) / fall);
    }

    return 0;
}

static uint8_t choose_star_color(bool bright) {
    uint8_t roll = random_range_u8(0, 99);

    if (roll < (bright ? 38 : 52)) {
        return 0;
    }
    if (roll < (bright ? 76 : 84)) {
        return 1;
    }
    return 2;
}

static void palette_color(uint8_t color_index, uint8_t *r, uint8_t *g, uint8_t *b) {
    switch (color_index) {
        case 1:
            *r = 255;
            *g = 184;
            *b = 52;
            break;
        case 2:
            *r = 232;
            *g = 44;
            *b = 8;
            break;
        default:
            *r = 255;
            *g = 222;
            *b = 176;
            break;
    }
}

static void add_scaled(uint8_t *rgb, uint8_t r, uint8_t g, uint8_t b, uint8_t intensity) {
    uint16_t add_r = ((uint16_t)r * intensity) / 255u;
    uint16_t add_g = ((uint16_t)g * intensity) / 255u;
    uint16_t add_b = ((uint16_t)b * intensity) / 255u;

    rgb[0] = clamp_u8((uint16_t)rgb[0] + add_r);
    rgb[1] = clamp_u8((uint16_t)rgb[1] + add_g);
    rgb[2] = clamp_u8((uint16_t)rgb[2] + add_b);
}

static void pack_slave_led_frame(const led_frame_t *frame, slave_led_frame_t *slave_frame) {
    for (uint8_t i = 0; i < RGB_LEFT_COUNT; ++i) {
        slave_frame->rgb[i][0] = frame->rgb[i][0];
        slave_frame->rgb[i][1] = frame->rgb[i][1];
        slave_frame->rgb[i][2] = frame->rgb[i][2];
    }
}

static void set_rgb_buffer_at(uint8_t index, uint8_t r, uint8_t g, uint8_t b) {
    rgblight_driver.set_color(rgblight_led_index(index), r, g, b);
}

static void apply_master_led_frame(const led_frame_t *frame) {
    for (uint8_t i = 0; i < RGB_LED_COUNT; ++i) {
        set_rgb_buffer_at(i, frame->rgb[i][0], frame->rgb[i][1], frame->rgb[i][2]);
    }
    rgblight_set();
}

static void apply_slave_led_frame(void) {
    for (uint8_t i = 0; i < RGB_LEFT_COUNT; ++i) {
        set_rgb_buffer_at(i, slave_led_frame.rgb[i][0], slave_led_frame.rgb[i][1], slave_led_frame.rgb[i][2]);
    }
    rgblight_set();
}

static uint8_t count_active_ambient_stars(void) {
    uint8_t active_count = 0;

    for (uint8_t i = 0; i < AMBIENT_STAR_COUNT; ++i) {
        if (ambient_stars[i].active && ambient_stars[i].led_index != INVALID_LED_INDEX) {
            ++active_count;
        }
    }

    return active_count;
}

static bool is_led_blocked(uint8_t led_index, bool bright, bool avoid_recent, uint8_t pass) {
    point_t  candidate     = led_points[led_index];
    uint16_t active_radius = bright ? BRIGHT_STAR_NEIGHBOR_RADIUS : DIM_STAR_NEIGHBOR_RADIUS;
    uint16_t cooldown      = bright ? BRIGHT_STAR_COOLDOWN_MS : DIM_STAR_COOLDOWN_MS;

    for (uint8_t i = 0; i < AMBIENT_STAR_COUNT; ++i) {
        if (!ambient_stars[i].active || ambient_stars[i].led_index == INVALID_LED_INDEX) {
            continue;
        }

        if (ambient_stars[i].led_index == led_index) {
            return true;
        }

        if (pass == 0 || ambient_stars[i].bright) {
            point_t  other          = led_points[ambient_stars[i].led_index];
            uint16_t dx             = abs_i16(candidate.x - other.x);
            uint16_t dy             = abs_i16(candidate.y - other.y);
            uint16_t min_distance   = ambient_stars[i].bright ? active_radius : DIM_STAR_NEIGHBOR_RADIUS;
            bool     axis_neighbor  = (dx < min_distance && dy < 10) || (dy < min_distance && dx < 10);
            bool     direct_overlap = dx < 12 && dy < 12;

            if (direct_overlap || axis_neighbor) {
                return true;
            }
        }
    }

    if (!avoid_recent) {
        return false;
    }

    if (pass < 2 && timer_elapsed32(led_recent_used_at[led_index]) < cooldown) {
        return true;
    }

    if (pass == 0) {
        for (uint8_t i = 0; i < RGB_LED_COUNT; ++i) {
            point_t  other          = led_points[i];
            uint16_t dx             = abs_i16(candidate.x - other.x);
            uint16_t dy             = abs_i16(candidate.y - other.y);
            bool     axis_neighbor  = (dx < active_radius && dy < 10) || (dy < active_radius && dx < 10);
            bool     direct_overlap = dx < 12 && dy < 12;

            if (timer_elapsed32(led_recent_used_at[i]) < cooldown && (direct_overlap || axis_neighbor)) {
                return true;
            }
        }
    }

    return false;
}

static uint8_t select_ambient_led(bool bright, bool avoid_recent) {
    for (uint8_t pass = 0; pass < 3; ++pass) {
        uint8_t start = random_range_u8(0, RGB_LED_COUNT - 1);

        for (uint8_t offset = 0; offset < RGB_LED_COUNT; ++offset) {
            uint8_t led_index = (start + offset) % RGB_LED_COUNT;

            if (!is_led_blocked(led_index, bright, avoid_recent, pass)) {
                return led_index;
            }
        }
    }

    return INVALID_LED_INDEX;
}

static void queue_ambient_star(ambient_star_t *star, bool initial) {
    star->active           = false;
    star->led_index        = INVALID_LED_INDEX;
    star->phase_started_at = timer_read32();

    if (star->bright) {
        star->wait_ms = random_range_u16(BRIGHT_STAR_WAIT_MIN, BRIGHT_STAR_WAIT_MAX);
    } else {
        star->wait_ms = random_range_u16(DIM_STAR_WAIT_MIN, DIM_STAR_WAIT_MAX);
    }

    if (initial) {
        star->phase_started_at -= random_range_u16(0, star->wait_ms);
    }
}

static void activate_ambient_star(ambient_star_t *star, bool avoid_recent, bool randomize_phase) {
    uint8_t led_index = select_ambient_led(star->bright, avoid_recent);
    uint16_t total;

    if (led_index == INVALID_LED_INDEX) {
        queue_ambient_star(star, false);
        star->phase_started_at -= star->wait_ms / 2;
        return;
    }

    star->active           = true;
    star->led_index        = led_index;
    star->phase_started_at = timer_read32();
    star->color_index      = choose_star_color(star->bright);

    if (star->bright) {
        star->rise_ms     = random_range_u16(BRIGHT_STAR_RISE_MIN, BRIGHT_STAR_RISE_MAX);
        star->hold_ms     = random_range_u16(BRIGHT_STAR_HOLD_MIN, BRIGHT_STAR_HOLD_MAX);
        star->fall_ms     = random_range_u16(BRIGHT_STAR_FALL_MIN, BRIGHT_STAR_FALL_MAX);
        star->pulse_level = random_range_u8(BRIGHT_STAR_PULSE_MIN, BRIGHT_STAR_PULSE_MAX);
    } else {
        star->rise_ms     = random_range_u16(DIM_STAR_RISE_MIN, DIM_STAR_RISE_MAX);
        star->hold_ms     = random_range_u16(DIM_STAR_HOLD_MIN, DIM_STAR_HOLD_MAX);
        star->fall_ms     = random_range_u16(DIM_STAR_FALL_MIN, DIM_STAR_FALL_MAX);
        star->pulse_level = random_range_u8(DIM_STAR_PULSE_MIN, DIM_STAR_PULSE_MAX);
    }

    led_recent_used_at[led_index] = star->phase_started_at;
    if (randomize_phase) {
        total = star->rise_ms + star->hold_ms + star->fall_ms;
        star->phase_started_at -= random_range_u16(0, total > 0 ? (uint16_t)(total - 1) : 0);
    }
}

static void render_ambient_star(led_frame_t *frame, ambient_star_t *star) {
    uint32_t age = timer_elapsed32(star->phase_started_at);

    if (!star->active) {
        if (age >= star->wait_ms || count_active_ambient_stars() < MIN_ACTIVE_AMBIENT_STARS) {
            activate_ambient_star(star, true, false);
        }
        return;
    }

    uint16_t total = star->rise_ms + star->hold_ms + star->fall_ms;
    if (age >= total) {
        queue_ambient_star(star, false);
        return;
    }

    if (star->led_index < RGB_LED_COUNT) {
        uint8_t r;
        uint8_t g;
        uint8_t b;
        uint8_t twinkle = triangle_fade((uint16_t)age, star->rise_ms, star->hold_ms, star->fall_ms);
        uint8_t pulse   = (uint8_t)(((uint16_t)star->pulse_level * twinkle) / 255u);

        palette_color(star->color_index, &r, &g, &b);
        add_scaled(frame->rgb[star->led_index], r, g, b, pulse);
    }
}

static uint8_t ripple_envelope(const ripple_t *ripple, uint16_t elapsed) {
    if (elapsed < ripple->fade_in_ms) {
        return (uint8_t)(((uint32_t)elapsed * 255u) / ripple->fade_in_ms);
    }

    elapsed -= ripple->fade_in_ms;
    uint16_t fade_out = ripple->lifetime_ms > ripple->fade_in_ms ? ripple->lifetime_ms - ripple->fade_in_ms : 1;
    if (elapsed >= fade_out) {
        return 0;
    }

    return (uint8_t)(((uint32_t)(fade_out - elapsed) * 255u) / fade_out);
}

static void render_ripple(uint8_t *rgb, ripple_t *ripple, point_t led_point) {
    uint32_t age = timer_elapsed32(ripple->pressed_at);
    if (age < ripple->delay_ms) {
        return;
    }

    age -= ripple->delay_ms;
    if (age >= ripple->lifetime_ms) {
        ripple->active = false;
        return;
    }

    uint8_t envelope = ripple_envelope(ripple, (uint16_t)age);
    int16_t progress = (int16_t)(((uint32_t)age * ripple->speed) / 14u);
    point_t head     = point_offset(ripple->origin, progress, progress);
    int16_t trail_dx = head.x - led_point.x;
    int16_t trail_dy = head.y - led_point.y;
    uint16_t line_offset = abs_i16(trail_dx - trail_dy);
    uint16_t head_distance = approx_distance(head, led_point);

    if (head_distance >= COMET_HEAD_RADIUS) {
        if (trail_dx < 0 || trail_dy < 0) {
            return;
        }

        if ((uint16_t)((trail_dx + trail_dy) / 2) >= ripple->tail_length + COMET_HEAD_RADIUS || line_offset >= (COMET_TAIL_WIDTH * 2)) {
            return;
        }
    }

    if (head_distance < COMET_HEAD_RADIUS) {
        uint8_t core = (uint8_t)(((uint32_t)(COMET_HEAD_RADIUS - head_distance) * envelope) / COMET_HEAD_RADIUS);
        core         = (uint8_t)(((uint16_t)core * ripple->strength) / 255u);
        add_scaled(rgb, 255, 246, 232, core);
        add_scaled(rgb, 255, 212, 120, core / 2);
    }

    if (trail_dx >= 0 && trail_dy >= 0) {
        uint16_t trail_progress = (uint16_t)((trail_dx + trail_dy) / 2);

        if (trail_progress < ripple->tail_length && line_offset < COMET_TAIL_WIDTH) {
            uint8_t tail = (uint8_t)(((uint32_t)(ripple->tail_length - trail_progress) * envelope) / ripple->tail_length);
            tail         = (uint8_t)(((uint16_t)tail * ripple->strength) / 255u);

            if (line_offset > 0) {
                tail = (uint8_t)(((uint32_t)tail * (COMET_TAIL_WIDTH - line_offset)) / COMET_TAIL_WIDTH);
            }

            add_scaled(rgb, 255, 214, 118, tail);
            add_scaled(rgb, 228, 54, 12, tail / 2);
        }

        if (trail_progress > ripple->tail_length / 3 && trail_progress < ripple->tail_length && line_offset < (COMET_TAIL_WIDTH / 2)) {
            uint8_t ember = (uint8_t)(((uint32_t)(ripple->tail_length - trail_progress) * envelope) / ripple->tail_length);
            ember         = (uint8_t)(((uint16_t)ember * ripple->strength) / (255u * 3u));
            add_scaled(rgb, 255, 88, 24, ember);
        }
    }
}

static void seed_effects(void) {
    uint32_t now = timer_read32();

    for (uint8_t i = 0; i < RGB_LED_COUNT; ++i) {
        led_recent_used_at[i] = now - BRIGHT_STAR_COOLDOWN_MS;
    }

    for (uint8_t i = 0; i < AMBIENT_STAR_COUNT; ++i) {
        ambient_stars[i].bright = i < BRIGHT_STAR_COUNT;
        queue_ambient_star(&ambient_stars[i], true);
        if (i < MIN_ACTIVE_AMBIENT_STARS) {
            activate_ambient_star(&ambient_stars[i], false, true);
        }
    }

    for (uint8_t i = 0; i < MAX_RIPPLES; ++i) {
        ripples[i].active = false;
    }
}

static void compute_effect_frame(led_frame_t *frame) {
    memset(frame, 0, sizeof(*frame));

    for (uint8_t i = 0; i < AMBIENT_STAR_COUNT; ++i) {
        render_ambient_star(frame, &ambient_stars[i]);
    }

    for (uint8_t i = 0; i < MAX_RIPPLES; ++i) {
        if (!ripples[i].active) {
            continue;
        }

        for (uint8_t led_index = 0; led_index < RGB_LED_COUNT; ++led_index) {
            render_ripple(frame->rgb[led_index], &ripples[i], led_points[led_index]);
        }
    }
}

static void sync_slave_led_frame(const slave_led_frame_t *frame) {
    transaction_rpc_send(RPC_ID_LED_FRAME_SYNC, sizeof(*frame), frame);
}

static void slave_led_frame_sync_handler(uint8_t in_buflen, const void *in_data, uint8_t out_buflen, void *out_data) {
    if (in_buflen == sizeof(slave_led_frame)) {
        memcpy(&slave_led_frame, in_data, sizeof(slave_led_frame));
    }

    (void)out_buflen;
    (void)out_data;
}

static void spawn_ripple(uint8_t row, uint8_t col) {
    point_t point = key_points[row][col];
    if (!is_valid_point(point)) {
        return;
    }

    uint8_t slot = 0;
    for (uint8_t i = 0; i < MAX_RIPPLES; ++i) {
        if (!ripples[i].active) {
            slot = i;
            break;
        }
        if (timer_elapsed32(ripples[i].pressed_at) > timer_elapsed32(ripples[slot].pressed_at)) {
            slot = i;
        }
    }

    ripples[slot] = (ripple_t){
        .active      = true,
        .pressed_at  = timer_read32(),
        .delay_ms    = random_range_u16(RIPPLE_DELAY_MIN, RIPPLE_DELAY_MAX),
        .fade_in_ms  = RIPPLE_FADE_IN_MS + random_range_u16(0, 40),
        .lifetime_ms = random_range_u16(RIPPLE_LIFETIME_MIN, RIPPLE_LIFETIME_MAX),
        .tail_length = random_range_u16(COMET_TAIL_LENGTH_MIN, COMET_TAIL_LENGTH_MAX),
        .strength    = random_range_u8(172, 255),
        .speed       = random_range_u8(3, 5),
        .origin      = point,
    };
}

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

void keyboard_post_init_user(void) {
    transaction_register_rpc(RPC_ID_LED_FRAME_SYNC, slave_led_frame_sync_handler);
    rgblight_enable_noeeprom();
    rgblight_mode_noeeprom(RGBLIGHT_MODE_STATIC_LIGHT);
    memset(&slave_led_frame, 0, sizeof(slave_led_frame));
    memset(&last_synced_slave_led_frame, 0, sizeof(last_synced_slave_led_frame));
    memset(&current_led_frame, 0, sizeof(current_led_frame));
    seed_effects();

    if (is_keyboard_master()) {
        compute_effect_frame(&current_led_frame);
        pack_slave_led_frame(&current_led_frame, &slave_led_frame);
        apply_master_led_frame(&current_led_frame);
    } else {
        apply_slave_led_frame();
    }
}

bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    if (record->event.pressed && record->event.key.row < MATRIX_ROWS && record->event.key.col < MATRIX_COLS) {
        spawn_ripple(record->event.key.row, record->event.key.col);
    }

    return true;
}

void housekeeping_task_user(void) {
    if (timer_elapsed32(last_frame_time) < ANIMATION_FRAME_MS) {
        return;
    }

    last_frame_time = timer_read32();

    if (is_keyboard_master()) {
        compute_effect_frame(&current_led_frame);
        pack_slave_led_frame(&current_led_frame, &slave_led_frame);
        apply_master_led_frame(&current_led_frame);

        if (memcmp(&slave_led_frame, &last_synced_slave_led_frame, sizeof(slave_led_frame)) != 0 && timer_elapsed32(last_sync_time) >= FRAME_SYNC_INTERVAL_MS) {
            sync_slave_led_frame(&slave_led_frame);
            memcpy(&last_synced_slave_led_frame, &slave_led_frame, sizeof(slave_led_frame));
            last_sync_time = timer_read32();
        }
    } else {
        apply_slave_led_frame();
    }
}
