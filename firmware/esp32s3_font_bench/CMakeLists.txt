# ESP-IDF Component: H1OS v5.0.0 On-Device 1-BPP EPD Font Benchmark API
idf_component_register(
    SRCS
        "src/epd_font_bench.c"
    INCLUDE_DIRS
        "include"
    REQUIRES
        lvgl
        h1os_epd_v5
)
