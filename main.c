#include "cli.h"
#include "experiments/pulse/waveform.h"

int main(int argc, char **argv)
{
    const RadioConfig config = {
        .rx_gain = 30,
        .tx_gain = 40,
        .default_output = "rx_week56.pcm",
        .description = "Сигнал: 4 мс I=Q=2000, 300 мс нулей; период 304 мс.",
        .fill_tx = fill_tx,
    };
    return run_cli(argc, argv, &config);
}
