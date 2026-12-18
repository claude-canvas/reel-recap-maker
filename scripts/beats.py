#!/usr/bin/env python
"""beats.py <audio> [window_s=8] -> strongest onsets in the window plus a tempo/phase estimate.
Look for clusters: a big hit starting each bar and small hits between them (sub-beats).
In the reference used to build this skill: bars every 1.845 s from 0.26 s, sub-beats every 0.2306 s."""
import subprocess, sys
import numpy as np
a = sys.argv[1]; win = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0; sr = 22050; hop = 256; n = 1024
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
S = np.log1p(10 * np.abs(np.fft.rfft(fr, axis=1)))
flux = np.r_[0, np.maximum(0, np.diff(S, axis=0)).sum(1)]
flux = (flux - np.convolve(flux, np.ones(16) / 16, "same")).clip(0)
t = np.arange(len(flux)) * hop / sr
ac = np.correlate(flux, flux, "full")[len(flux) - 1:]; lags = np.arange(len(ac)) * hop / sr
m = (lags > 60 / 180) & (lags < 60 / 70); L = lags[m][np.argmax(ac[m])]
pk = [i for i in range(1, len(flux) - 1) if flux[i] > flux[i - 1] and flux[i] >= flux[i + 1] and t[i] < win]
pk = sorted(sorted(pk, key=lambda i: -flux[i])[:24])
print("autocorr tempo %.1f bpm (period %.3f s)" % (60 / L, L))
print("top onsets:", " ".join("%.2f" % t[i] for i in pk))
