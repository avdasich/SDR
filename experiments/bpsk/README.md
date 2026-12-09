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

## Окно приёмника Dear ImGui

Дополнительные зависимости для графического режима на Ubuntu:

```bash
sudo apt install python3-venv libgl1 libglfw3
python3 -m venv .venv
.venv/bin/python -m pip install -r experiments/bpsk/requirements-gui.txt
```

Обработка готовой записи:

```bash
.venv/bin/python experiments/bpsk/receiver_gui.py rx_bpsk_live.pcm
```

В поле сверху можно ввести путь к другому PCM и нажать **Open PCM**.
**Position (s)** перемещает к нужному месту записи, **Prev** и **Next**
листают окна, **Play** проигрывает их в учебном темпе по пять окон в секунду.

Просмотр во время записи:

```bash
.venv/bin/python experiments/bpsk/receiver_gui.py rx_bpsk_live.pcm --live
```

В другом терминале, из той же папки, запусти приём. Подставь URI из
`iio_info -s` и путь к своему бинарнику:

```bash
./build-radio/experiments/bpsk/sdr_bpsk rx usb:1.5.5 rx_bpsk_live.pcm
```

Используй новое имя файла и передай его обеим программам. Программа RX
пишет образцы с Pluto, а окно читает последние 50 000 полных отсчётов
из растущего файла примерно пять раз в секунду. В начале окно ждёт файл.
Индикатор **Live** показывает, когда в PCM появились новые полные отсчёты.
Через секунду без роста он выводит **no new samples**. Последний график
остаётся на экране. После остановки RX можно снять **Follow live** и
пролистать запись. **Fit plots** подгоняет оси один раз, а **Auto fit**
включает подгонку при каждом обновлении. По умолчанию **Auto fit** выключен.

Для первого запуска без своих записей можно собрать генератор из корня
этой копии и открыть синтетический PCM:

```bash
cmake -S . -B build-offline -DBUILD_RADIO=OFF &&
cmake --build build-offline -j2 &&
demo=$(mktemp -d build-offline/demo.XXXXXX) &&
./build-offline/experiments/bpsk/bpsk_generate "$demo/tx.pcm" 100 &&
.venv/bin/python experiments/bpsk/simulate.py "$demo/tx.pcm" "$demo/rx.pcm" &&
.venv/bin/python experiments/bpsk/receiver_gui.py "$demo/rx.pcm"
```

**Raw I/Q** показывает исходную запись. **Matched filter and symbol
samples** показывает выход фильтра и моменты выборки Gardner.
На **Constellation** сравниваются фиксированная фаза и Gardner.
**Compare CFO** выводит на общих осях I/Q одни и те же отсчёты до и после
частотной компенсации. Из обеих серий вычтена постоянная составляющая.
**Timing correction** показывает накопленное смещение выборки относительно
номинального шага, а строка Gardner показывает оценку числа отсчётов на символ.

Перед детектором Gardner выполняется оценка частотного сдвига через квадрат
BPSK и FFT, затем согласованный фильтр. В начале каждого окна фаза
оценивается по средней энергии первых символов. Внутри окна Gardner
обновляет момент выборки и её шаг. Чтобы проверить влияние дрейфа, сравни
созвездия и посмотри, как меняется поправка по ходу окна.
Ключи `--sps`, `--fs` и `--cfo` задают параметры обработки, а
`--count` меняет длину окна.
