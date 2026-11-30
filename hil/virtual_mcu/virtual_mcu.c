/*
 * Virtual MCU -- runs the device-side HIL code (vbhil_device.c + a sample
 * controller from vbhil_apps.c) on a PC, talking the wire protocol over stdin/stdout. The host
 * starts it as a child process, so HIL tests run in CI with no hardware.
 *
 *   virtual_mcu [--app NAME] [--board NAME] [--caps MASK] [--drop-every N] [--hang-after N]
 *
 *   --app         sample controller: sine (default), crawl, drive, sweep
 *   --caps        bit mask: 1 position, 2 velocity, 4 torque (default 7)
 *   --drop-every  fault injection: do not answer every N-th SENSOR
 *   --hang-after  fault injection: stop answering after N commands
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "vbhil_apps.h"

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

static void put(const uint8_t *p, int n) {
    if (n > 0) {
        fwrite(p, 1, (size_t)n, stdout);
        fflush(stdout);
    }
}

int main(int argc, char **argv) {
    const char *board = "virtual-mcu";
    int app_id = VBHIL_APP_SINE;
    unsigned caps = VBHIL_CAP_POSITION | VBHIL_CAP_VELOCITY | VBHIL_CAP_TORQUE;
    unsigned long drop_every = 0, hang_after = 0;
    for (int i = 1; i + 1 < argc; i += 2) {
        if (!strcmp(argv[i], "--board")) board = argv[i + 1];
        else if (!strcmp(argv[i], "--app")) {
            app_id = vbhil_app_from_name(argv[i + 1]);
            if (app_id < 0) {
                fprintf(stderr, "unknown app %s (sine, crawl, drive, sweep)\n", argv[i + 1]);
                return 2;
            }
        }
        else if (!strcmp(argv[i], "--caps")) caps = (unsigned)strtoul(argv[i + 1], NULL, 0);
        else if (!strcmp(argv[i], "--drop-every")) drop_every = strtoul(argv[i + 1], NULL, 0);
        else if (!strcmp(argv[i], "--hang-after")) hang_after = strtoul(argv[i + 1], NULL, 0);
        else {
            fprintf(stderr, "unknown option %s\n", argv[i]);
            return 2;
        }
    }
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    static vbhil_device dev;
    static vbhil_app app;
    vbhil_app_init(&app, app_id);
    vbhil_device_init(&dev, board, (1u << 16) | (0u << 8) | 0u, (uint16_t)caps, vbhil_app_control, &app);
    put(dev.out, vbhil_device_hello(&dev));

    unsigned long sensors = 0;
    int c;
    while ((c = getchar()) != EOF) {
        uint32_t before = dev.commands;
        int n = vbhil_device_push(&dev, (uint8_t)c);
        if (n <= 0) continue;
        if (dev.commands != before) {
            ++sensors;
            if (hang_after && dev.commands > hang_after) continue;
            if (drop_every && sensors % drop_every == 0) continue;
        }
        put(dev.out, n);
    }
    fprintf(stderr, "virtual_mcu: frames ok=%lu bad=%lu commands=%lu\n", (unsigned long)dev.frames_ok,
            (unsigned long)dev.frames_bad, (unsigned long)dev.commands);
    return 0;
}
