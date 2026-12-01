#ifndef SDR_RADIO_H
#define SDR_RADIO_H

#include <stddef.h>
#include <stdint.h>

typedef struct {
    double rx_gain;
    double tx_gain;
    const char *default_output;
    const char *description;
    void (*fill_tx)(int16_t *data, size_t count, size_t *position);
} RadioConfig;

int run_radio(const char *uri, int transmit, const char *output,
              const RadioConfig *config);

#endif
