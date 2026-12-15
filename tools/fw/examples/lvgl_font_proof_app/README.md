# Generic LVGL v9 Hardware Font Proofing App (`epd_font_proof_app`)

Drop-in proofing API for verifying every compiled `epd-font` v4.1.0 strike directly on a `200 x 200` 1-bit EPD (or any LVGL `>= 9.6.0` display).

## Quick Integration (ESP-IDF / LVGL v9)

1. Include `fonts/humid1_epd_font_test.c` and `examples/lvgl_font_proof_app/epd_font_proof_app.c` in your app or component `SRCS`, and add both folders to `INCLUDE_DIRS`.
2. After initializing LVGL and your display driver, start the proofer:

```c
#include "epd_font_proof_app.h"

const epd_font_proof_config_t cfg = {
    .initial_mode = EPD_PROOF_MODE_GLYPH_GRID,
    .event_cb     = NULL,
    .auto_step_ms = 4000U, /* Set to 0 for manual button control */
};
epd_font_proof_app_start(&cfg);
```

3. For button/encoder control, call:
   - `epd_font_proof_app_step(+1)` / `epd_font_proof_app_step(-1)` — next / previous strike.
   - `epd_font_proof_app_cycle_mode()` — cycle between **Strike Card**, **4-Row Overview**, and **Glyph Grid** (`0123456789`, `A-Z`, `a-z`, `0O 1Il| PQR wxy`, `23.5°C 48%RH ±0.1`).
   - `epd_font_proof_app_stop()` — stop the auto-advance timer before returning to your main UI.
