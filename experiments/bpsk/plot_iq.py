"""Графики I и Q из PCM: little-endian int16 I,Q."""

import argparse
from pathlib import Path

import numpy as np

def read_iq(path):
    size = Path(path).stat().st_size
    if not size or size % 4:
        raise ValueError("Нужен непустой PCM: little-endian int16 I,Q (4 байта на отсчёт)")
    return np.memmap(path, dtype="<i2", mode="r").reshape(-1, 2)

def find_activity(iq, sps, block=100000):
    n = len(iq)
    step = max(1, n // block)
    sample = iq[::step].astype(float)
    envelope = np.convolve(np.hypot(sample[:, 0], sample[:, 1]),
                           np.ones(max(1, sps // step or 1)) / max(1, sps // step or 1),
                           mode="same")
    low, high = np.percentile(envelope, [5, 99])
    if high <= 0 or high < 1.5 * max(low, 1e-9):
        return 0, False
    active = np.flatnonzero(envelope > (low + high) / 2)
    return (int(active[0]) * step if len(active) else 0), True

def decimate_minmax(values, bins):
    if len(values) <= 2 * bins:
        return None
    edge = len(values) // bins * bins
    groups = values[:edge].reshape(bins, -1)
    return groups.min(axis=1), groups.max(axis=1), edge // bins

def draw(ax, iq, start, count, fs, title, by_index=False, markers=False, sps=None):
    block = np.asarray(iq[start:start + count], dtype=float)
    if len(block) < 2:
        raise ValueError(f"Участок «{title}» за пределами записи")
    idx = np.arange(start, start + len(block))
    x = idx if by_index else idx / fs * 1e3
    for column, name, color in ((0, "I", "tab:blue"), (1, "Q", "tab:orange")):
        data = block[:, column]
        reduced = decimate_minmax(data, 1500)
        if reduced is None:
            style = "o-" if markers else "-"
            ax.plot(x, data, style, color=color, label=name, linewidth=1, markersize=3)
        else:
            low, high, width = reduced
            centers = x[:len(low) * width].reshape(len(low), -1).mean(axis=1)
            ax.fill_between(centers, low, high, color=color, alpha=0.55, linewidth=0, label=name)
    ax.set_title(title)
    ax.set_xlabel("Индекс отсчёта в PCM" if by_index else "Время, мс")
    ax.set_ylabel("Амплитуда (int16)")
    if sps and by_index:
        first = (start + sps - 1) // sps * sps
        ax.set_xticks(np.arange(first, start + len(block), sps))
        ax.tick_params(axis="x", labelrotation=90, labelsize=7)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right", ncol=2, framealpha=0.85)

def save_plots(iq, fs, sps, output, start=None, window=30000, period=127, symbols=12):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    n = len(iq)
    if n < 2 * sps:
        raise ValueError("Запись слишком короткая")
    if start is None:
        start, has_gaps = find_activity(iq, sps)
    else:
        has_gaps = None
        if not 0 <= start < n:
            raise ValueError("--start за пределами записи")

    zoom_start = max(0, start - window // 10)
    plots = (
        ("iq_1_full.png", 0, n, f"Вся запись: {n} отсчётов, {n / fs * 1e3:.1f} мс", False, False),
        ("iq_2_bursts.png", zoom_start, window, "Увеличенный участок записи", False, False),
        ("iq_3_burst.png", start, period * sps, f"Период последовательности: {period} символов, {period * sps} отсчётов", False, False),
        ("iq_4_symbols.png", start, symbols * sps, f"{symbols} символов: уровни и переходы (риски — каждые {sps} отсчётов)", True, True),
    )
    written = []
    for name, first, count, title, by_index, markers in plots:
        fig, ax = plt.subplots(figsize=(11, 4))
        draw(ax, iq, first, count, fs, title, by_index, markers, sps)
        fig.tight_layout()
        fig.savefig(output / name, dpi=130)
        plt.close(fig)
        written.append(output / name)
    return start, has_gaps, written

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", type=Path)
    parser.add_argument("--output", type=Path, default=Path("experiments/bpsk/output_iq"))
    parser.add_argument("--fs", type=float, default=1e6)
    parser.add_argument("--sps", type=int, default=10)
    parser.add_argument("--start", type=int, help="Индекс отсчёта начала посылки (по умолчанию ищется сам)")
    parser.add_argument("--window", type=int, default=30000, help="Длина второго графика, отсчётов")
    parser.add_argument("--period", type=int, default=127, help="Символов в одном периоде (PRBS-7 = 127)")
    parser.add_argument("--symbols", type=int, default=12, help="Символов на последнем графике")
    args = parser.parse_args()
    if args.sps < 2 or (args.fs <= 0 or not np.isfinite(args.fs)) or args.window < 2 or args.period < 1 or args.symbols < 1:
        parser.error("Нужны SPS>=2, Fs>0, window>=2, period>=1, symbols>=1")
    try:
        start, has_gaps, files = save_plots(read_iq(args.file), args.fs, args.sps, args.output,
                                            args.start, args.window, args.period, args.symbols)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if has_gaps is None:
        print(f"Начало посылки задано вручную: {start}")
    elif has_gaps:
        print(f"Найдено включение сигнала с отсчёта {start} (в записи есть паузы)")
    else:
        print("Паузы не найдены: передача непрерывная, начало = отсчёт 0")
    for path in files:
        print(path)

if __name__ == "__main__":
    main()
