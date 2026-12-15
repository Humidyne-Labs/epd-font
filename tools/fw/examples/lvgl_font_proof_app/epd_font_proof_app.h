/**
 * @file epd_font_proof_app.h
 * @brief Generic, drop-in LVGL >= 9.6.0 hardware font proofing controller for epd-font v4.1.0.
 *
 * Designed to run inside any LVGL v9 application (ESP-IDF, H1OS, or standalone) on a
 * 1-bit monochrome EPD (200x200 Waveshare 1.54" V2 or any custom panel).
 *
 * SPDX-License-Identifier: MIT
 */

#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "humid1_epd_font_test.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    EPD_PROOF_MODE_STRIKE_CARD = 0, /**< Per-strike pangram, telemetry & anti-confusable check */
    EPD_PROOF_MODE_OVERVIEW    = 1, /**< Multi-strike comparison overview (4 strikes per page) */
    EPD_PROOF_MODE_GLYPH_GRID  = 2, /**< Dense ASCII + symbol visual inspection grid           */
} epd_font_proof_mode_t;

typedef struct {
    epd_font_proof_mode_t initial_mode;
    lv_event_cb_t         event_cb;       /**< Optional LVGL screen event callback (NULL if unused) */
    uint32_t              auto_step_ms;   /**< >0 creates an lv_timer to auto-advance pages (ms)    */
} epd_font_proof_config_t;

/** Start the proofing UI on the active LVGL screen. Returns the rendered screen object. */
lv_obj_t *epd_font_proof_app_start(const epd_font_proof_config_t *cfg);

/** Stop any active auto-step timer created by epd_font_proof_app_start(). */
void epd_font_proof_app_stop(void);

/** Advance forward (+1) or backward (-1) within the current proofing mode. */
lv_obj_t *epd_font_proof_app_step(int32_t delta);

/** Switch between STRIKE_CARD -> OVERVIEW -> GLYPH_GRID modes and re-render. */
lv_obj_t *epd_font_proof_app_cycle_mode(void);

/** Render a specific strike index in the specified proofing mode. */
lv_obj_t *epd_font_proof_app_show(epd_font_proof_mode_t mode, size_t index);

/** Query the current active proofing mode. */
epd_font_proof_mode_t epd_font_proof_app_get_mode(void);

#ifdef __cplusplus
}
#endif
