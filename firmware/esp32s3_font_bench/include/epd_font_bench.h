/**
 * @file epd_font_bench.h
 * @brief ESP32-S3 On-Device 1-BPP EPD Font Benchmark API (LVGL >= 9.6.0)
 *
 * Target Display: 200x200 px, 188.15 DPI, 6 px safe margin (188x188 usable), 1-bpp (I1).
 * Provides deterministic screen-switching callbacks for hardware GPIO buttons and LVGL events.
 *
 * SPDX-License-Identifier: MIT
 */

#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef ESP_PLATFORM
#include "esp_err.h"
#else
typedef int32_t esp_err_t;
#define ESP_OK 0
#define ESP_ERR_INVALID_ARG 0x102
#define ESP_ERR_INVALID_STATE 0x103
#endif

#ifdef __has_include
#if __has_include("lvgl.h")
#include "lvgl.h"
#else
#include "lvgl/lvgl.h"
#endif
#else
#include "lvgl/lvgl.h"
#endif

#include "h1os_fonts.h"

#ifdef __cplusplus
extern "C" {
#endif

#define EPD_BENCH_WIDTH_PX       200
#define EPD_BENCH_HEIGHT_PX      200
#define EPD_BENCH_SAFE_MARGIN_PX 6
#define EPD_BENCH_USABLE_W_PX    (EPD_BENCH_WIDTH_PX - (2 * EPD_BENCH_SAFE_MARGIN_PX))
#define EPD_BENCH_SCREEN_COUNT   5

/** Optional hardware display flush callback triggered after each screen switch. */
typedef void (*epd_font_bench_refresh_cb_t)(bool full_refresh, void *user_ctx);

/** Optional notification callback invoked when the active benchmark screen changes. */
typedef void (*epd_font_bench_screen_cb_t)(size_t screen_idx, const char *title, void *user_ctx);

typedef struct {
    lv_obj_t *root_screen;                       /**< Existing LVGL screen, or NULL to create one. */
    epd_font_bench_refresh_cb_t on_refresh_epd;  /**< Optional SSD1681 refresh hook. */
    epd_font_bench_screen_cb_t on_screen_changed;/**< Optional screen-change observer. */
    void *user_ctx;                              /**< Opaque pointer passed to callbacks. */
} epd_font_bench_config_t;

typedef struct {
    lv_obj_t *screen;
    lv_obj_t *container;
    epd_font_bench_refresh_cb_t on_refresh_epd;
    epd_font_bench_screen_cb_t on_screen_changed;
    void *user_ctx;
    size_t current_screen;
    bool owns_screen;
    bool initialized;
} epd_font_bench_t;

/** Initialize the benchmark UI on a 200x200 1-bpp screen and render Screen 0. */
esp_err_t epd_font_bench_init(epd_font_bench_t *ctx, const epd_font_bench_config_t *cfg);

/** Clean up LVGL objects created by the benchmark and reset state. */
esp_err_t epd_font_bench_deinit(epd_font_bench_t *ctx);

/** Advance to the next benchmark screen (wraps around). */
esp_err_t epd_font_bench_next_screen(epd_font_bench_t *ctx);

/** Step back to the previous benchmark screen (wraps around). */
esp_err_t epd_font_bench_prev_screen(epd_font_bench_t *ctx);

/** Jump directly to a specific benchmark screen index [0 .. EPD_BENCH_SCREEN_COUNT - 1]. */
esp_err_t epd_font_bench_select_screen(epd_font_bench_t *ctx, size_t index);

/** Return the active screen index (0 if uninitialized). */
size_t epd_font_bench_get_screen(const epd_font_bench_t *ctx);

/** Return the human-readable title of screen `index`, or NULL if out of range. */
const char *epd_font_bench_screen_title(size_t index);

/**
 * Hardware button callback adapters (call from task context, NOT directly inside IRAM ISR).
 * Pass `epd_font_bench_t *` as `user_ctx`.
 */
void epd_font_bench_btn_next_cb(void *user_ctx);
void epd_font_bench_btn_prev_cb(void *user_ctx);

/**
 * LVGL event callback adapters (`LV_EVENT_CLICKED`).
 * Register with `lv_obj_add_event_cb(btn, epd_font_bench_lv_btn_next_cb, LV_EVENT_CLICKED, &bench)`.
 */
void epd_font_bench_lv_btn_next_cb(lv_event_t *e);
void epd_font_bench_lv_btn_prev_cb(lv_event_t *e);

#ifdef __cplusplus
}
#endif
