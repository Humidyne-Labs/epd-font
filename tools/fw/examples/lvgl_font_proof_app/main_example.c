/**
 * @file main_example.c
 * @brief Minimal example showing how to call the epd-font v4.1.0 hardware proofing API
 *        from any ESP-IDF / LVGL >= 9.6.0 application.
 *
 * Add `epd_font_proof_app.c` to your component SRCS (alongside `fonts/*.c`) and call
 * `example_start_font_proofer()` after initializing LVGL and your EPD display driver.
 */

#include "epd_font_proof_app.h"

void example_start_font_proofer(void)
{
    /* Option A: Hands-free slideshow (advances every 4 seconds — no buttons required) */
    const epd_font_proof_config_t cfg = {
        .initial_mode = EPD_PROOF_MODE_GLYPH_GRID,
        .event_cb     = NULL,
        .auto_step_ms = 4000U,
    };
    epd_font_proof_app_start(&cfg);
}

/* Option B: Hook into your button / rotary encoder handlers instead of auto_step_ms:
 *   - Next strike:  epd_font_proof_app_step(+1);
 *   - Prev strike:  epd_font_proof_app_step(-1);
 *   - Switch view:  epd_font_proof_app_cycle_mode();  // Strike Card -> Overview -> Glyph Grid
 */
