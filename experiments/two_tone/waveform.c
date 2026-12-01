#include "waveform.h"

#include <math.h>

#define SAMPLE_RATE 1000000
#define PART_SAMPLES 2000
#define PAUSE_SAMPLES 300000
#define PERIOD_SAMPLES (2 * PART_SAMPLES + PAUSE_SAMPLES)

void fill_tx(int16_t *data, size_t count, size_t *position)
{
    for (size_t i = 0; i < count; i++) {
        double amplitude = 0.0, frequency = 0.0;
        size_t n = *position;
        if (n < PART_SAMPLES) {
            amplitude = 8192.0;
            frequency = 5000.0;
        } else if (n < 2 * PART_SAMPLES) {
            amplitude = 4096.0;
            frequency = 10000.0;
        }
        data[2 * i] = 0;
        data[2 * i + 1] = 0;
        if (amplitude != 0.0) {
            double phase = 2.0 * 3.141592653589793 * frequency * n / SAMPLE_RATE;
            data[2 * i] = (int16_t)(amplitude * cos(phase));
            data[2 * i + 1] = (int16_t)(amplitude * sin(phase));
        }
        *position = (n + 1) % PERIOD_SAMPLES;
    }
}
