#include "cli.h"
#include "waveform.h"

int main(int argc, char **argv)
{
    const RadioConfig config = {
        .rx_gain = 30,
        .tx_gain = 40,
        .default_output = "rxdata.pcm",
        .description = "Сигнал: 2 мс +5 кГц, 2 мс +10 кГц, 300 мс нулей; повтор.",
        .fill_tx = fill_tx,
    };
    return run_cli(argc, argv, &config);
}
