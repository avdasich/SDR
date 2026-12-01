#include "cli.h"

#include <stdio.h>
#include <string.h>

static void usage(const char *program, const RadioConfig *config)
{
    printf("Приём:    %s rx USB_URI [новый_файл.pcm]\n", program);
    printf("Передача: %s tx USB_URI\n", program);
    printf("URI: iio_info -s; остановка: Ctrl+C; RX по умолчанию: %s.\n",
           config->default_output);
}

int run_cli(int argc, char **argv, const RadioConfig *config)
{
    if (argc == 2 && !strcmp(argv[1], "--help")) {
        usage(argv[0], config);
        return 0;
    }
    if (argc < 3 || argc > 4 || (strcmp(argv[1], "rx") && strcmp(argv[1], "tx")) ||
        (argc == 4 && !strcmp(argv[1], "tx"))) {
        usage(argv[0], config);
        return 1;
    }
    const char *output = argc == 4 ? argv[3] : config->default_output;
    return run_radio(argv[2], !strcmp(argv[1], "tx"), output, config);
}
