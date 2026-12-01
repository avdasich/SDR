#include "cli.h"
#include "waveform.h"

static int16_t frame[2 * BPSK_SAMPLES];

static void fill_tx(int16_t *data, size_t count, size_t *position)
{
    bpsk_fill(data, count, position, frame);
    for (size_t n = 0; n < 2 * count; ++n)
        data[n] = (int16_t)(data[n] * 16);
}

int main(int argc, char **argv)
{
    bpsk_build(frame);
    const RadioConfig config = {
        .rx_gain = 50,
        .tx_gain = 60,
        .default_output = "rx_bpsk.pcm",
        .description = "BPSK PRBS-7: 127 бит, SPS=10, Rs=100 ксимв/с; без пауз.",
        .fill_tx = fill_tx,
    };
    return run_cli(argc, argv, &config);
}
