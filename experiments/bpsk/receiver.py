"""PCM preview and Gardner timing recovery for the BPSK receiver."""

import os
import stat
from dataclasses import dataclass

import numpy as np

from timing import analyze

BYTES_PER_SAMPLE = 4


@dataclass
class PcmWindow:
    samples: np.ndarray
    start: int
    total: int
    version: tuple


def read_window(path, start, count, previous_version=None):
    if count < 1 or (start is not None and start < 0):
        raise ValueError("Expected a positive window length and nonnegative start")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Expected a regular PCM file")
        total = info.st_size // BYTES_PER_SAMPLE
        start = max(0, total - count) if start is None else min(start, max(0, total - 1))
        version = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, start, count)
        if version == previous_version:
            return None

        stream.seek(start * BYTES_PER_SAMPLE)
        data = stream.read(min(count, total - start) * BYTES_PER_SAMPLE)
    complete_bytes = len(data) // BYTES_PER_SAMPLE * BYTES_PER_SAMPLE
    iq = np.frombuffer(data, "<i2", count=complete_bytes // 2).reshape(-1, 2)
    return PcmWindow(iq[:, 0] + 1j * iq[:, 1], start, total, version)


@dataclass
class SymbolTiming:
    positions: np.ndarray
    symbols: np.ndarray
    periods: np.ndarray


def gardner(filtered, sps, initial_sample):
    def sample_at(position):
        index = int(position)
        fraction = position - index
        return filtered[index] + fraction * (filtered[index + 1] - filtered[index])

    positions, symbols, periods = [], [], []
    proportional_gain = 0.08 * sps
    integral_gain = 0.0005 * sps
    period = float(sps)
    min_period, max_period = 0.98 * sps, 1.02 * sps
    previous_time = float(initial_sample)
    previous = sample_at(previous_time)
    position = previous_time + period

    while position < len(filtered) - 1:
        current = sample_at(position)
        midpoint = sample_at((previous_time + position) / 2)
        error = ((previous - current) * midpoint.conjugate()).real
        error = min(2.0, max(-2.0, error))
        period = min(max_period, max(min_period, period + integral_gain * error))
        positions.append(position)
        symbols.append(current)
        periods.append(period)
        previous_time, previous = position, current
        position += period + proportional_gain * error

    return SymbolTiming(*(np.asarray(values) for values in (positions, symbols, periods)))


def preview(window, sps, fs, cfo=None):
    result = analyze(window.samples, sps, fs, window.start, cfo)
    scale = np.sqrt(result["power"].max())
    filtered = result["filtered"] / scale
    acquisition = filtered[:min(len(filtered) // sps, 80) * sps].reshape(-1, sps)
    initial_sample = int(np.argmax(np.mean(abs(acquisition) ** 2, axis=0)))
    fixed = filtered[initial_sample::sps]
    tracked = gardner(filtered, sps, initial_sample)
    return result, filtered, fixed, tracked
