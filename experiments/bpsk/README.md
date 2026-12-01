# Передача и приём BPSK

Параметры опыта: 800 МГц, 1 МГц по отсчётам, 10 отсчётов на символ
и 100 ксимв/с. Передаём PRBS-7 непрерывно, по 127 бит в периоде.

- `main.c` задаёт параметры BPSK и подключает общий код.
- `../../common/cli.c` читает аргументы, `../../common/radio.c` управляет Pluto и пишет PCM.
- `waveform.c` формирует BPSK, `generate.c` сохраняет сигнал без платы.
- `timing.py` ищет фазу выборки и строит графики, `plot_iq.py` показывает исходный сигнал.
- `simulate.py` добавляет к переданному сигналу задержку, частотный сдвиг и шум.

Команды ниже запускаются из корня репозитория.

## Сборка

Установить зависимости из [BUILD.md](../../BUILD.md).

```bash
cmake -S experiments/bpsk -B build/bpsk
cmake --build build/bpsk -j2
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Запуск на двух Pluto

На каждом компьютере узнать URI своей платы через `iio_info -s`.
Запустить RX, затем TX на втором компьютере.

```bash
./build/bpsk/sdr_bpsk rx USB_URI_RX rx_bpsk.pcm
./build/bpsk/sdr_bpsk tx USB_URI_TX
```

Остановка через Ctrl+C. Приёмник пишет пары I и Q в формате int16
little-endian. Для следующей записи задай новое имя файла.

## Графики из записи

```bash
.venv/bin/python experiments/bpsk/timing.py rx_bpsk.pcm --start 0 --count 50000
.venv/bin/python experiments/bpsk/plot_iq.py rx_bpsk.pcm --output experiments/bpsk/output_iq
```

Если передатчик включился позднее, увеличь `--start`. Значения задаются в
комплексных отсчётах, при 1 МГц 50 000 отсчётов занимают 50 мс.

В `experiments/bpsk/output/` появятся созвездия до и после обработки,
сравнение фаз, глазковая диаграмма и файл `summary.json` с оценками.
Выбор фазы делается один раз для выбранного участка. Дрейф тактовой частоты
не отслеживается; декодирование битов и устранение неоднозначности знака BPSK
не выполняются. Даже у шума есть
максимум энергии, поэтому результат проверяем по созвездию.

## Проверка без плат

```bash
cmake -S experiments/bpsk -B build/bpsk-offline -DBUILD_RADIO=OFF
cmake --build build/bpsk-offline -j2
./build/bpsk-offline/bpsk_generate tx_bpsk.pcm 100
.venv/bin/python experiments/bpsk/simulate.py tx_bpsk.pcm demo_rx.pcm
.venv/bin/python experiments/bpsk/timing.py demo_rx.pcm --output experiments/bpsk/demo
```

Для модели ожидаются частотный сдвиг около +1370 Гц и фаза 2.

Графики в отчётах получены без плат: исходный сигнал и модель канала.
На физических Pluto этот вариант ещё нужно проверить.
