/**
 * @file epd_font_proof_app.c
 * @brief Generic, drop-in LVGL >= 9.6.0 hardware font proofing controller for epd-font v4.1.0.
 * SPDX-License-Identifier: MIT
 */

#include "epd_font_proof_app.h"
#include "humid1_fonts.h"

#include <stdio.h>

static epd_font_proof_mode_t s_mode = EPD_PROOF_MODE_STRIKE_CARD;
static size_t                s_index = 0U;
static lv_event_cb_t         s_event_cb = NULL;
static lv_timer_t           *s_auto_timer = NULL;

static const char *const k_grid_lines[] = {
    "0123456789 +-=<>",
    "ABCDEFGHIJKLM",
    "NOPQRSTUVWXYZ",
    "abcdefghijklm",
    "nopqrstuvwxyz",
    "0O 1Il| PQR wxy",
    "23.5\xc2\xb0""C 48%RH \xc2\xb1""0.1",
};

static lv_obj_t *render_glyph_grid(size_t index)
{
    size_t count = humid1_epd_font_test_get_count();
    if (count == 0U) {
        return NULL;
    }
    if (index >= count) {
        index %= count;
    }
    const humid1_epd_font_test_entry_t *ent = humid1_epd_font_test_get_entry(index);
    if (ent == NULL || ent->font == NULL) {
        return NULL;
    }

    lv_obj_t *scr = lv_screen_active();
    if (scr == NULL) {
        return NULL;
    }
    lv_obj_clean(scr);
    lv_obj_set_style_bg_color(scr, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(scr, LV_OPA_COVER, 0);
    if (s_event_cb != NULL) {
        lv_obj_remove_event_cb(scr, s_event_cb);
        lv_obj_add_event_cb(scr, s_event_cb, LV_EVENT_ALL, NULL);
    }

    char hdr[48];
    snprintf(hdr, sizeof(hdr), "GRID %u/%u: %s %upx",
             (unsigned)(index + 1U), (unsigned)count,
             ent->style ? ent->style : "", (unsigned)ent->size_px);

    lv_obj_t *lbl_hdr = lv_label_create(scr);
    lv_label_set_text(lbl_hdr, hdr);
#if defined(HUMID1_DEFAULT_FONT)
    const lv_font_t *hdr_font = HUMID1_DEFAULT_FONT;
#elif defined(LV_FONT_DEFAULT)
    const lv_font_t *hdr_font = LV_FONT_DEFAULT;
#else
    const lv_font_t *hdr_font = ent->font;
#endif
    lv_obj_set_style_text_font(lbl_hdr, hdr_font, 0);
    lv_obj_set_style_text_color(lbl_hdr, lv_color_black(), 0);
    lv_obj_align(lbl_hdr, LV_ALIGN_TOP_LEFT, HUMID1_EPD_TEST_SAFE_MARGIN_PX, 2);

    int32_t y = 24;
    int32_t step_y = (int32_t)ent->line_height_px + 2;
    if (step_y < 14) {
        step_y = 14;
    }
    size_t num_lines = sizeof(k_grid_lines) / sizeof(k_grid_lines[0]);
    for (size_t i = 0U; i < num_lines; ++i) {
        if (y + (int32_t)ent->line_height_px > HUMID1_EPD_TEST_HEIGHT_PX - 2) {
            break;
        }
        lv_obj_t *row = lv_label_create(scr);
        lv_label_set_text(row, k_grid_lines[i]);
        lv_label_set_long_mode(row, LV_LABEL_LONG_CLIP);
        lv_obj_set_width(row, HUMID1_EPD_TEST_USABLE_W_PX);
        lv_obj_set_style_text_font(row, ent->font, 0);
        lv_obj_set_style_text_color(row, lv_color_black(), 0);
        lv_obj_set_pos(row, HUMID1_EPD_TEST_SAFE_MARGIN_PX, y);
        y += step_y;
    }

    s_index = index;
    return scr;
}

static void auto_step_timer_cb(lv_timer_t *timer)
{
    (void)timer;
    epd_font_proof_app_step(1);
}

lv_obj_t *epd_font_proof_app_show(epd_font_proof_mode_t mode, size_t index)
{
    s_mode = mode;
    s_index = index;
    switch (mode) {
    case EPD_PROOF_MODE_OVERVIEW:
        return humid1_epd_font_test_render_overview(index, s_event_cb);
    case EPD_PROOF_MODE_GLYPH_GRID:
        return render_glyph_grid(index);
    case EPD_PROOF_MODE_STRIKE_CARD:
    default:
        return humid1_epd_font_test_render_page(index, s_event_cb);
    }
}

lv_obj_t *epd_font_proof_app_start(const epd_font_proof_config_t *cfg)
{
    epd_font_proof_app_stop();
    s_mode = cfg ? cfg->initial_mode : EPD_PROOF_MODE_STRIKE_CARD;
    s_event_cb = cfg ? cfg->event_cb : NULL;
    s_index = 0U;

    lv_obj_t *scr = epd_font_proof_app_show(s_mode, s_index);
    if (cfg != NULL && cfg->auto_step_ms > 0U) {
        s_auto_timer = lv_timer_create(auto_step_timer_cb, cfg->auto_step_ms, NULL);
    }
    return scr;
}

void epd_font_proof_app_stop(void)
{
    if (s_auto_timer != NULL) {
        lv_timer_delete(s_auto_timer);
        s_auto_timer = NULL;
    }
}

lv_obj_t *epd_font_proof_app_step(int32_t delta)
{
    if (s_mode == EPD_PROOF_MODE_GLYPH_GRID) {
        size_t n = humid1_epd_font_test_get_count();
        if (n == 0U) {
            return NULL;
        }
        int32_t next = ((int32_t)s_index + delta) % (int32_t)n;
        if (next < 0) {
            next += (int32_t)n;
        }
        return render_glyph_grid((size_t)next);
    }
    return humid1_epd_font_test_step(delta, s_mode == EPD_PROOF_MODE_OVERVIEW, s_event_cb);
}

lv_obj_t *epd_font_proof_app_cycle_mode(void)
{
    epd_font_proof_mode_t next = (epd_font_proof_mode_t)(((int)s_mode + 1) % 3);
    return epd_font_proof_app_show(next, 0U);
}

epd_font_proof_mode_t epd_font_proof_app_get_mode(void)
{
    return s_mode;
}
