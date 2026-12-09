# SDR

Лабораторные работы с ADALM-Pluto.

| Неделя | Работа |
|---|---|
| 1–2 | [FM-приёмник](Week_1-2/README.md) |
| 3 | [SoapySDR](Week_3/README.md) |
| 4 | [Чтение PCM и график I/Q](Week_4/README.md) |
| 5 | [Приём и передача на двух Pluto](Week_5/README.md) |
| 6 | [Приём двухтонового сигнала](Week_6/README.md) |
| 7 | [Формирование и передача BPSK](Week_7/README.md) |
| 8 | [Приём BPSK и символьная синхронизация](Week_8/README.md) |
| 9 | [Символьная синхронизация методом Гарднера](Week_9/README.md) |
| 10 | [Окно BPSK-приёмника и live-просмотр](Week_10/README.md) |

Код разделён по задачам:

- `common/cli.c` разбирает аргументы запуска.
- `common/radio.c` настраивает Pluto, принимает, передаёт и сохраняет PCM.
- `experiments/pulse/waveform.c` формирует прямоугольный импульс.
- `experiments/two_tone/waveform.c` формирует сигнал с двумя тонами.
- `experiments/bpsk/waveform.c` формирует BPSK из PRBS-7.
- `experiments/bpsk/timing.py` обрабатывает запись и выбирает фазу выборки.

В `main.c` каждого варианта задаются усиления, имя записи и генератор сигнала.

Сборка:

```bash
cmake -S . -B build
cmake --build build -j2
```

Запуск с URI своих плат, сначала RX, потом TX:

```bash
SoapySDRUtil --find
./build/sdr rx USB_URI_RX rx_new.pcm
./build/sdr tx USB_URI_TX
```

Для BPSK используются отдельные программы из той же сборки:

```bash
./build/experiments/bpsk/sdr_bpsk rx USB_URI_RX rx_bpsk.pcm
./build/experiments/bpsk/sdr_bpsk tx USB_URI_TX
```

Остановка — Ctrl+C. Приём создаёт новый файл и не заменяет существующий.
При разрыве временных меток запись останавливается. Зависимости описаны в [BUILD.md](BUILD.md).

Для недель 7–8 есть [проверка без плат и обработка PCM](experiments/bpsk/README.md).
Скрипт `timing.py` выбирает одну из 10 фаз. [Окно приёмника Dear ImGui](experiments/bpsk/README.md#окно-приёмника-dear-imgui)
показывает работу петли Gardner на готовом PCM и во время записи.
Петля отслеживает дрейф в пределах каждого окна. Декодирование битов пока не реализовано.
Графики за 7–8 неделю построены на генераторе и модели канала.

Графики:

```bash
python3 plot.py rxdata.pcm --start 37063000 --count 8000
python3 spectrum.py rxdata.pcm
```

`plot.py` показывает I/Q выбранного участка. В `spectrum.py` выбраны два участка из этой записи; для другого файла их нужно поменять. Скрипты открывают окна Matplotlib, а с `--save имя.png` сохраняют картинку.

PCM остаются локально. Программа `sdr` передаёт прямоугольный импульс, а запись `rxdata.pcm` по частотам и периоду совпадает с двухтоновой версией.
