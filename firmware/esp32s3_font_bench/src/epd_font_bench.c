/**
 * @file epd_font_bench.c
 * @brief ESP32-S3 On-Device 1-BPP EPD Font Benchmark Implementation (LVGL >= 9.6.0)
 *
 * Zero heap allocations outside LVGL object pool; strict pointer validation on all entry points.
 * SPDX-License-Identifier: MIT
 */

#include "epd_font_bench.h"

#include <stdio.h>

static const char *const k_screen_titles[EPD_BENCH_SCREEN_COUNT] = {
    "1/5 TELEMETRY",
    "2/5 CANARY 14PX",
    "3/5 SIZE LADDER",
    "4/5 TIER-1 ICONS",
    "5/5 ASCII STRESS",
};

static lv_obj_t *add_label(
    lv_obj_t *parent,
    const lv_font_t *font,
    const char *text,
    int32_t x,
    int32_t y
)
{
    lv_obj_t *lbl = lv_label_create(parent);
    lv_obj_set_style_text_font(lbl, font, 0);
    lv_obj_set_style_text_color(lbl, lv_color_black(), 0);
    lv_obj_set_style_text_opa(lbl, LV_OPA_COVER, 0);
    lv_label_set_text(lbl, text);
    lv_obj_set_pos(lbl, x, y);
    return lbl;
}

static void render_header(lv_obj_t *parent, const char *title)
{
    add_label(parent, H1OS_FONT_UI_BODY_BOLD, title, 0, 0);

    lv_obj_t *rule = lv_obj_create(parent);
    lv_obj_remove_style_all(rule);
    lv_obj_set_size(rule, EPD_BENCH_USABLE_W_PX, 2);
    lv_obj_set_pos(rule, 0, 17);
    lv_obj_set_style_bg_color(rule, lv_color_black(), 0);
    lv_obj_set_style_bg_opa(rule, LV_OPA_COVER, 0);
}

static void render_screen_telemetry(lv_obj_t *parent)
{
    render_header(parent, k_screen_titles[0]);
    add_label(parent, H1OS_FONT_UI_BODY, "TEMP 23.4\xc2\xb0""C \xc2\xb1""0.2\xc2\xb0""C", 0, 24);
    add_label(parent, H1OS_FONT_UI_BODY, "HUMID 48.2% \xce\x94-0.4", 0, 44);
    add_label(parent, H1OS_FONT_UI_BODY, "LOAD 12.5\xc2\xb5""A 10k\xce\xa9", 0, 64);
    add_label(parent, H1OS_FONT_UI_BODY_BOLD, "BATTERY 92% OK", 0, 86);
    add_label(parent, H1OS_FONT_UI_EMPHASIS, "STATUS: nominal AV", 0, 108);
    add_label(parent, H1OS_FONT_UI_MICRO, "TER12B: 0123456789 0O1lI", 0, 134);
    add_label(parent, H1OS_FONT_UI_MICRO, "BTN: [PREV] / [NEXT]", 0, 152);
    add_label(
        parent,
        H1OS_FONT_ICON_MD,
        EPD_ICON_FA_WIFI " " EPD_ICON_FA_BATTERY_FULL " " EPD_ICON_FA_THERMOMETER " "
        EPD_ICON_FA_DROPLET " " EPD_ICON_FA_GEAR,
        0,
        170
    );
}

static void render_screen_canary(lv_obj_t *parent)
{
    render_header(parent, k_screen_titles[1]);
    add_label(parent, H1OS_FONT_UI_BODY, "REG 14px (2px stem):", 0, 24);
    add_label(parent, H1OS_FONT_UI_BODY, "easmw WMWw 8BRg0", 0, 42);
    add_label(parent, H1OS_FONT_UI_BODY, "0O1lI 5S QqJj &%", 0, 60);
    add_label(parent, H1OS_FONT_UI_BODY_BOLD, "BOLD 14px (3px):", 0, 84);
    add_label(parent, H1OS_FONT_UI_BODY_BOLD, "easmw WMWw 8BRg0", 0, 102);
    add_label(parent, H1OS_FONT_UI_BODY_BOLD, "0O1lI 5S QqJj &%", 0, 120);
    add_label(parent, H1OS_FONT_UI_EMPHASIS, "ITAL 14px (2px):", 0, 144);
    add_label(parent, H1OS_FONT_UI_EMPHASIS, "easmw 8BRg0 0O1lI", 0, 162);
}

static void render_screen_ladder(lv_obj_t *parent)
{
    render_header(parent, k_screen_titles[2]);
    add_label(parent, H1OS_FONT_UI_MICRO, "12B Terminus 23.4C", 0, 22);
    add_label(parent, H1OS_FONT_UI_BODY, "14N EPDSans 23.4C", 0, 38);
    add_label(parent, H1OS_FONT_UI_SUBTITLE, "16B EPDSans 23.4C", 0, 58);
    add_label(parent, H1OS_FONT_UI_TITLE, "20B 48.2%RH", 0, 82);
    add_label(parent, H1OS_FONT_TELEMETRY_MD, "24B 23.4\xc2\xb0""C", 0, 110);
    add_label(parent, H1OS_FONT_TELEMETRY_LG, "32B 48%", 0, 144);
}

static void render_screen_icons(lv_obj_t *parent)
{
    render_header(parent, k_screen_titles[3]);
    add_label(parent, H1OS_FONT_UI_MICRO, "FA7 SOLID 16PX / 24PX", 0, 22);
    add_label(
        parent,
        H1OS_FONT_ICON_MD,
        EPD_ICON_FA_HOUSE " " EPD_ICON_FA_GEAR " " EPD_ICON_FA_WIFI " "
        EPD_ICON_FA_BOLT " " EPD_ICON_FA_BELL " " EPD_ICON_FA_LOCK " "
        EPD_ICON_FA_SUN " " EPD_ICON_FA_MOON,
        0,
        40
    );
    add_label(
        parent,
        H1OS_FONT_ICON_LG,
        EPD_ICON_FA_BATTERY_FULL " " EPD_ICON_FA_THERMOMETER " "
        EPD_ICON_FA_DROPLET " " EPD_ICON_FA_GAUGE " " EPD_ICON_FA_MICROCHIP,
        0,
        66
    );
    add_label(parent, H1OS_FONT_UI_MICRO, "LUCIDE REGULAR 16PX / 24PX", 0, 104);
    add_label(
        parent,
        &h1os_font_icon_lucide_regular_16,
        EPD_ICON_LUCIDE_HOME " " EPD_ICON_LUCIDE_SETTINGS " " EPD_ICON_LUCIDE_WIFI " "
        EPD_ICON_LUCIDE_BLUETOOTH " " EPD_ICON_LUCIDE_CPU " " EPD_ICON_LUCIDE_ZAP " "
        EPD_ICON_LUCIDE_CLOCK,
        0,
        122
    );
    add_label(
        parent,
        &h1os_font_icon_lucide_regular_24,
        EPD_ICON_LUCIDE_BATTERY_CHARGING " " EPD_ICON_LUCIDE_THERMOMETER " "
        EPD_ICON_LUCIDE_DROPLET " " EPD_ICON_LUCIDE_GAUGE " " EPD_ICON_LUCIDE_ALERT_TRIANGLE,
        0,
        148
    );
}

static void render_screen_ascii(lv_obj_t *parent)
{
    render_header(parent, k_screen_titles[4]);
    add_label(parent, H1OS_FONT_UI_BODY, "ABCDEFGHIJKLM", 0, 22);
    add_label(parent, H1OS_FONT_UI_BODY, "NOPQRSTUVWXYZ", 0, 40);
    add_label(parent, H1OS_FONT_UI_BODY, "abcdefghijklm", 0, 58);
    add_label(parent, H1OS_FONT_UI_BODY, "nopqrstuvwxyz", 0, 76);
    add_label(parent, H1OS_FONT_UI_BODY_BOLD, "0123456789 !@#", 0, 98);
    add_label(parent, H1OS_FONT_UI_BODY_BOLD, "$%^&*()-_=+[]", 0, 118);
    add_label(parent, H1OS_FONT_UI_BODY, "{}|;:'\",.<>/?", 0, 138);
    add_label(parent, H1OS_FONT_UI_MICRO, "TER12: ABCDEFGHIJKLMN", 0, 162);
}

static void render_active_screen(epd_font_bench_t *ctx)
{
    lv_obj_clean(ctx->container);
    switch (ctx->current_screen) {
        case 0:
            render_screen_telemetry(ctx->container);
            break;
        case 1:
            render_screen_canary(ctx->container);
            break;
        case 2:
            render_screen_ladder(ctx->container);
            break;
        case 3:
            render_screen_icons(ctx->container);
            break;
        case 4:
        default:
            render_screen_ascii(ctx->container);
            break;
    }

    if (ctx->on_screen_changed != NULL) {
        ctx->on_screen_changed(
            ctx->current_screen, k_screen_titles[ctx->current_screen], ctx->user_ctx
        );
    }
    if (ctx->on_refresh_epd != NULL) {
        ctx->on_refresh_epd(true, ctx->user_ctx);
    }
}

esp_err_t epd_font_bench_init(epd_font_bench_t *ctx, const epd_font_bench_config_t *cfg)
{
    if (ctx == NULL) {
        return ESP_ERR_INVALID_ARG;
    }

    ctx->screen = NULL;
    ctx->container = NULL;
    ctx->on_refresh_epd = (cfg != NULL) ? cfg->on_refresh_epd : NULL;
    ctx->on_screen_changed = (cfg != NULL) ? cfg->on_screen_changed : NULL;
    ctx->user_ctx = (cfg != NULL) ? cfg->user_ctx : NULL;
    ctx->current_screen = 0;
    ctx->owns_screen = false;
    ctx->initialized = false;

    if (cfg != NULL && cfg->root_screen != NULL) {
        ctx->screen = cfg->root_screen;
        ctx->owns_screen = false;
    } else {
        ctx->screen = lv_obj_create(NULL);
        if (ctx->screen == NULL) {
            return ESP_ERR_INVALID_STATE;
        }
        ctx->owns_screen = true;
    }

    lv_obj_set_size(ctx->screen, EPD_BENCH_WIDTH_PX, EPD_BENCH_HEIGHT_PX);
    lv_obj_set_style_bg_color(ctx->screen, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(ctx->screen, LV_OPA_COVER, 0);
    lv_obj_clear_flag(ctx->screen, LV_OBJ_FLAG_SCROLLABLE);

    ctx->container = lv_obj_create(ctx->screen);
    if (ctx->container == NULL) {
        if (ctx->owns_screen) {
            lv_obj_delete(ctx->screen);
            ctx->screen = NULL;
        }
        return ESP_ERR_INVALID_STATE;
    }
    lv_obj_remove_style_all(ctx->container);
    lv_obj_set_size(ctx->container, EPD_BENCH_USABLE_W_PX, EPD_BENCH_USABLE_W_PX);
    lv_obj_set_pos(ctx->container, EPD_BENCH_SAFE_MARGIN_PX, EPD_BENCH_SAFE_MARGIN_PX);
    lv_obj_clear_flag(ctx->container, LV_OBJ_FLAG_SCROLLABLE);

    ctx->initialized = true;
    if (ctx->owns_screen) {
        lv_screen_load(ctx->screen);
    }
    render_active_screen(ctx);
    return ESP_OK;
}

esp_err_t epd_font_bench_deinit(epd_font_bench_t *ctx)
{
    if (ctx == NULL || !ctx->initialized) {
        return ESP_ERR_INVALID_ARG;
    }
    if (ctx->owns_screen && ctx->screen != NULL) {
        lv_obj_delete(ctx->screen);
    } else if (ctx->container != NULL) {
        lv_obj_delete(ctx->container);
    }
    ctx->screen = NULL;
    ctx->container = NULL;
    ctx->on_refresh_epd = NULL;
    ctx->on_screen_changed = NULL;
    ctx->user_ctx = NULL;
    ctx->current_screen = 0;
    ctx->owns_screen = false;
    ctx->initialized = false;
    return ESP_OK;
}

esp_err_t epd_font_bench_select_screen(epd_font_bench_t *ctx, size_t index)
{
    if (ctx == NULL || !ctx->initialized || index >= EPD_BENCH_SCREEN_COUNT) {
        return ESP_ERR_INVALID_ARG;
    }
    ctx->current_screen = index;
    render_active_screen(ctx);
    return ESP_OK;
}

esp_err_t epd_font_bench_next_screen(epd_font_bench_t *ctx)
{
    if (ctx == NULL || !ctx->initialized) {
        return ESP_ERR_INVALID_ARG;
    }
    size_t next = (ctx->current_screen + 1U) % EPD_BENCH_SCREEN_COUNT;
    return epd_font_bench_select_screen(ctx, next);
}

esp_err_t epd_font_bench_prev_screen(epd_font_bench_t *ctx)
{
    if (ctx == NULL || !ctx->initialized) {
        return ESP_ERR_INVALID_ARG;
    }
    size_t prev = (ctx->current_screen + EPD_BENCH_SCREEN_COUNT - 1U) % EPD_BENCH_SCREEN_COUNT;
    return epd_font_bench_select_screen(ctx, prev);
}

size_t epd_font_bench_get_screen(const epd_font_bench_t *ctx)
{
    if (ctx == NULL || !ctx->initialized) {
        return 0;
    }
    return ctx->current_screen;
}

const char *epd_font_bench_screen_title(size_t index)
{
    if (index >= EPD_BENCH_SCREEN_COUNT) {
        return NULL;
    }
    return k_screen_titles[index];
}

void epd_font_bench_btn_next_cb(void *user_ctx)
{
    epd_font_bench_t *ctx = (epd_font_bench_t *)user_ctx;
    (void)epd_font_bench_next_screen(ctx);
}

void epd_font_bench_btn_prev_cb(void *user_ctx)
{
    epd_font_bench_t *ctx = (epd_font_bench_t *)user_ctx;
    (void)epd_font_bench_prev_screen(ctx);
}

void epd_font_bench_lv_btn_next_cb(lv_event_t *e)
{
    if (e == NULL) {
        return;
    }
    epd_font_bench_t *ctx = (epd_font_bench_t *)lv_event_get_user_data(e);
    (void)epd_font_bench_next_screen(ctx);
}

void epd_font_bench_lv_btn_prev_cb(lv_event_t *e)
{
    if (e == NULL) {
        return;
    }
    epd_font_bench_t *ctx = (epd_font_bench_t *)lv_event_get_user_data(e);
    (void)epd_font_bench_prev_screen(ctx);
}
