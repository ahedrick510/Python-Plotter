"""
bode_math.py - the number crunching behind the Bode plot (no plotting here).
"""
import numpy as np
from scipy.interpolate import interp1d

SMOOTH_WINDOW = 7   # moving-average length applied to |H| and angle(H); must be odd


def compute_bode(input_signal, output_signal, sampling_rate, window_size=SMOOTH_WINDOW):
    """Estimate the transfer function H = FFT(output) / FFT(input).

    sampling_rate is the sampling rate (Hz) of the INPUT signal.  If the output has
    a different number of samples it is linearly resampled to the input's length
    (both are assumed to span the same time).

    Returns (freq_Hz, magnitude_abs, phase_deg)."""
    input_signal = np.asarray(input_signal, dtype=float)
    output_signal = np.asarray(output_signal, dtype=float)

    # Remove DC offset of the input
    input_signal = input_signal - np.mean(input_signal)

    n = len(input_signal)
    freq = np.fft.rfftfreq(n, 1 / sampling_rate)

    # Resample output if necessary so the lengths match
    if n != len(output_signal):
        f_interp = interp1d(np.linspace(0, 1, len(output_signal)), output_signal,
                            kind='linear', fill_value="extrapolate")
        output_signal = f_interp(np.linspace(0, 1, n))
    output_signal = output_signal - np.mean(output_signal)

    with np.errstate(divide='ignore', invalid='ignore'):
        H = np.fft.rfft(output_signal) / np.fft.rfft(input_signal)

    # Smooth magnitude and phase with a moving average
    kernel = np.ones(window_size) / window_size
    mag_smooth = np.convolve(np.abs(H), kernel, mode='same')
    phase_smooth = np.convolve(np.angle(H), kernel, mode='same')
    H = mag_smooth * np.exp(1j * phase_smooth)

    return freq, np.abs(H), np.angle(H, deg=True)
