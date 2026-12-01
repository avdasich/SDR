#include "waveform.h"

#include <math.h>

#define SAMPLE_RATE 1000000
#define PULSE_SAMPLES 4000
#define TX_AMPLITUDE 2000
#define PAUSE_SAMPLES 300000
#define PERIOD_SAMPLES (PULSE_SAMPLES + PAUSE_SAMPLES)

void fill_tx(int16_t *data, size_t count, size_t *position)
{
    for (size_t i = 0; i < count; i++) {
        size_t n = *position;

        int16_t value = n < PULSE_SAMPLES ? TX_AMPLITUDE : 0;
        data[2 * i] = value;
        data[2 * i + 1] = value;
        *position = (n + 1) % PERIOD_SAMPLES;
    }
}
