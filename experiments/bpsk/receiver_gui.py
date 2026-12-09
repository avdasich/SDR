"""View a recorded or growing Pluto BPSK PCM file with Dear ImGui."""

import argparse
from pathlib import Path
from time import monotonic

import numpy as np

from receiver import preview, read_window


class ReceiverView:
    def __init__(self, args):
        self.args = args
        self.path_text = str(args.file)
        self.path = args.file.expanduser()
        self.live = args.live
        self.playing = False
        self.position = args.start / args.fs
        self.window = None
        self.result = None
        self.status = ""
        self.next_refresh = 0
        self.fit = True
        self.auto_fit = False
        self.compare_cfo = False
        self.last_samples_at = None

    def load(self):
        start = None if self.live else round(self.position * self.args.fs)
        version = self.window.version if self.window is not None else None
        try:
            window = read_window(self.path, start, self.args.count, version)
        except (OSError, ValueError) as error:
            self.window = self.result = None
            self.last_samples_at = None
            self.status = ("Waiting for the PCM file" if self.live and isinstance(error, FileNotFoundError)
                           else str(error))
            return
        if window is None:
            return

        if self.live and window.total and (
            self.window is None or window.version[:2] != self.window.version[:2]
            or window.total > self.window.total
        ):
            self.last_samples_at = monotonic()
        elif not window.total or (self.window is not None and window.total < self.window.total):
            self.last_samples_at = None
        self.window = window
        self.fit = self.fit or self.auto_fit
        self.result = None
        self.position = window.start / self.args.fs
        if len(window.samples) < 20 * self.args.sps:
            self.status = "Need at least 20 symbols of complete I/Q samples"
            return
        try:
            self.result = preview(window, self.args.sps, self.args.fs, self.args.cfo)
            self.status = ""
        except ValueError as error:
            self.status = str(error)

    def refresh(self):
        now = monotonic()
        if self.live and now >= self.next_refresh:
            self.load()
            self.next_refresh = now + 0.2
        if self.playing and self.window is not None and now >= self.next_refresh:
            next_sample = self.window.start + self.args.count
            if next_sample >= self.window.total:
                self.playing = False
                return
            self.position = next_sample / self.args.fs
            self.load()
            self.playing = self.window is not None and self.window.total > 0
            self.next_refresh = now + 0.2


def draw_plots(imgui, implot, view):
    sps, fs = view.args.sps, view.args.fs
    window_time = np.arange(min(len(view.window.samples), 20 * sps)) * (1e6 / fs)
    raw = view.window.samples[:len(window_time)].astype(np.complex128, copy=False)
    wide = imgui.get_content_region_avail().x
    side_by_side = wide >= 840
    width = (wide - imgui.get_style().item_spacing.x) / 2 if side_by_side else -1

    def start_plot(title, x, y, flags=0):
        if view.fit:
            implot.set_next_axes_to_fit()
        if not implot.begin_plot(title, imgui.ImVec2(width, 250), flags):
            return False
        implot.setup_axes(x, y)
        return True

    if start_plot("Raw I/Q", "Time in window (us)", "PCM amplitude"):
        implot.plot_line("I", window_time, raw.real.copy())
        implot.plot_line("Q", window_time, raw.imag.copy())
        implot.end_plot()
    if view.result is None:
        view.fit = True
        return
    result, filtered, fixed, tracked = view.result
    show = min(len(filtered), 20 * sps)
    mark = tracked.positions < show
    symbol = np.arange(len(tracked.symbols), dtype=float)
    nominal_positions = symbol * sps + tracked.positions[0]
    if side_by_side:
        imgui.same_line()
    if start_plot("Matched filter and symbol samples", "Time in window (us)", "Normalized I"):
        time_us = (np.arange(show) + sps - 1) * (1e6 / fs)
        samples_us = (tracked.positions[mark] + sps - 1) * (1e6 / fs)
        implot.plot_line("Filtered I", time_us, filtered[:show].real.copy())
        implot.plot_scatter("Gardner", samples_us, tracked.symbols[mark].real.copy())
        implot.end_plot()
    if view.compare_cfo:
        if start_plot("Frequency correction", "I (PCM)", "Q (PCM)", implot.Flags_.equal):
            # Keep the same contiguous time interval in both series.
            before = result["centered"][:4096]
            after = result["frequency_corrected"][:len(before)]
            implot.plot_scatter("Before CFO correction", before.real.copy(), before.imag.copy())
            implot.plot_scatter("After CFO correction", after.real.copy(), after.imag.copy())
            implot.end_plot()
    elif start_plot("Constellation", "I", "Q", implot.Flags_.equal):
        implot.plot_scatter("Fixed phase", fixed[-2000:].real.copy(), fixed[-2000:].imag.copy())
        implot.plot_scatter("Gardner", tracked.symbols[-2000:].real.copy(),
                            tracked.symbols[-2000:].imag.copy())
        implot.end_plot()
    if side_by_side:
        imgui.same_line()
    if start_plot("Timing correction", "Symbol index", "Correction (samples)"):
        implot.plot_line("Gardner vs nominal clock", symbol, tracked.positions - nominal_positions)
        implot.end_plot()
    view.fit = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=Path("rx_bpsk.pcm"))
    parser.add_argument("--live", action="store_true", help="Follow a growing PCM file")
    parser.add_argument("--start", type=int, default=0, help="Initial complex sample in file mode")
    parser.add_argument("--count", type=int, default=50000, help="Complex samples per window")
    parser.add_argument("--fs", type=float, default=1e6, help="Sample rate in Hz")
    parser.add_argument("--sps", type=int, default=10, help="Samples per symbol")
    parser.add_argument("--cfo", type=float, help="Use a known frequency offset in Hz")
    args = parser.parse_args()
    if args.fs <= 0 or not np.isfinite(args.fs) or args.start < 0:
        parser.error("Expected a positive sample rate and nonnegative start")
    if args.sps < 2 or not 20 * args.sps <= args.count <= 100000:
        parser.error("Expected SPS >= 2 and a window of 20 symbols to 100000 samples")
    if args.cfo is not None and not np.isfinite(args.cfo):
        parser.error("Expected a finite frequency offset")

    try:
        from imgui_bundle import hello_imgui, imgui, immapp, implot
    except ImportError as error:
        parser.exit(1, f"{error}\nInstall with: python -m pip install -r experiments/bpsk/requirements-gui.txt\n")

    view = ReceiverView(args)
    view.load()

    def gui():
        view.refresh()
        imgui.set_next_item_width(max(160, imgui.get_content_region_avail().x - 82))
        submitted, view.path_text = imgui.input_text(
            "##pcm_path", view.path_text, imgui.InputTextFlags_.enter_returns_true
        )
        imgui.same_line()
        if (imgui.button("Open PCM") or submitted) and view.path_text.strip():
            view.path = Path(view.path_text).expanduser()
            view.window = None
            view.last_samples_at = None
            view.position = 0
            view.playing = False
            view.fit = True
            view.load()

        changed, view.live = imgui.checkbox("Follow live", view.live)
        if changed:
            view.playing = False
            view.last_samples_at = None
            if view.live:
                view.window = None
            view.load()
        imgui.same_line()
        _, view.auto_fit = imgui.checkbox("Auto fit", view.auto_fit)
        imgui.same_line()
        if imgui.button("Fit plots"):
            view.fit = True

        imgui.same_line()
        changed, view.compare_cfo = imgui.checkbox("Compare CFO", view.compare_cfo)
        if changed:
            view.fit = True

        if not view.live and view.window is not None and view.window.total:
            imgui.set_next_item_width(max(160, imgui.get_content_region_avail().x - 260))
            seeked, position = imgui.input_double("Position (s)", view.position, format="%.6f",
                                                   flags=imgui.InputTextFlags_.enter_returns_true)
            imgui.same_line()
            back = imgui.button("Prev")
            imgui.same_line()
            advance = imgui.button("Next")
            imgui.same_line()
            if imgui.button("Pause" if view.playing else "Play"):
                if not view.playing and view.window.start + args.count >= view.window.total:
                    view.position = 0
                    view.load()
                view.playing = not view.playing and view.window is not None and view.window.total > 0
                view.next_refresh = monotonic() + 0.2
            if seeked or back or advance:
                if not seeked:
                    position = view.position + (1 if advance else -1) * args.count / args.fs
                if np.isfinite(position):
                    last = max(0, view.window.total - 1) / args.fs
                    view.position = min(last, max(0, position))
                    view.playing = False
                    view.load()

        if view.window is not None:
            end = view.window.start + len(view.window.samples)
            imgui.text(f"Samples {view.window.start:,} to {end:,} / {view.window.total:,}  |  "
                       f"{args.fs:g} Hz  |  {args.sps} samples/symbol")
        if view.live and view.window is not None:
            if view.last_samples_at is None:
                imgui.text("Live: waiting for complete I/Q samples")
            else:
                age = monotonic() - view.last_samples_at
                activity = "receiving samples" if age < 1.0 else "no new samples"
                imgui.text(f"Live: {activity}  |  last growth {age:.1f} s ago")
        if view.status:
            imgui.text_wrapped(view.status)
        if view.result is not None:
            result, _, _, tracked = view.result
            imgui.text(f"CFO {result['cfo_hz']:+.1f} Hz  |  "
                       f"Gardner {np.mean(tracked.periods[-100:]):.4f} samples/symbol  |  "
                       f"{len(tracked.symbols):,} recovered symbols")
        if view.window is not None and len(view.window.samples):
            draw_plots(imgui, implot, view)

    params = hello_imgui.RunnerParams()
    params.app_window_params.window_title = "Pluto BPSK Receiver"
    params.app_window_params.window_geometry.size = (1120, 750)
    params.ini_disable = True
    params.callbacks.show_gui = gui
    addons = immapp.AddOnsParams()
    addons.with_implot = True
    immapp.run(params, addons)


if __name__ == "__main__":
    main()
