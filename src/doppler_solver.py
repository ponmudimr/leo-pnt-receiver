"""
doppler_solver.py
=================
Doppler-curve extraction from RTL-SDR IQ + least-squares position solver.

Part of the Cognitive Opportunistic LEO-PNT Receiver System.
Team 404 - Bannari Amman Institute of Technology.

Pipeline
--------
1. Read complex IQ (from pyrtlsdr live, or a saved .raw/.npy capture).
2. Estimate the instantaneous carrier frequency vs time (the Doppler curve)
   using an FFT-peak tracker over short windows.
3. Convert the measured carrier offset to range-rate.
4. Given satellite ephemerides (from orbit_predictor.py) at the same epochs,
   solve for the receiver position with a Gauss-Newton / weighted
   least-squares iteration on the Doppler (range-rate) residuals.

The instantaneous-Doppler positioning principle: a single LEO satellite
sweeping overhead traces a Doppler curve whose shape and zero-crossing
encode the observer's position relative to the ground track. Combining
several such curves (multiple satellites or multiple passes) over-determines
a 2-D / 3-D fix without any timing code -- this is what makes SoOp
positioning possible from signals never designed for navigation.

Dependencies:
    pip install numpy scipy
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.signal import get_window

from orbit_predictor import (  # noqa: E402  (local module)
    C_LIGHT,
    GroundStation,
    Observation,
    ecef_to_topocentric,
)


# --------------------------------------------------------------------------- #
# IQ ingestion
# --------------------------------------------------------------------------- #
def load_iq_raw(path: str, dtype: str = "uint8") -> np.ndarray:
    """
    Load an interleaved IQ capture into a complex64 array.

    RTL-SDR / rtl_sdr write unsigned 8-bit I,Q pairs centred on 127.5.
    SDR# 'Baseband' recordings are float32 WAV; use load_iq_wav for those.
    """
    raw = np.fromfile(path, dtype=dtype)
    if dtype == "uint8":
        iq = (raw.astype(np.float32) - 127.5) / 127.5
    else:
        iq = raw.astype(np.float32)
    i = iq[0::2]
    q = iq[1::2]
    n = min(len(i), len(q))
    return (i[:n] + 1j * q[:n]).astype(np.complex64)


def load_iq_wav(path: str) -> tuple[np.ndarray, int]:
    """
    Load a 2-channel WAV produced by SDR# baseband recording as complex IQ.
    Returns (iq, sample_rate).
    """
    from scipy.io import wavfile

    fs, data = wavfile.read(path)
    if data.ndim != 2 or data.shape[1] < 2:
        raise ValueError("Expected a 2-channel (I/Q) WAV file.")
    data = data.astype(np.float32)
    if np.issubdtype(data.dtype, np.integer):
        data /= np.iinfo(data.dtype).max
    iq = data[:, 0] + 1j * data[:, 1]
    return iq.astype(np.complex64), int(fs)


# --------------------------------------------------------------------------- #
# Doppler-curve extraction
# --------------------------------------------------------------------------- #
@dataclass
class DopplerSample:
    """One point on the measured Doppler curve."""
    t_s: float           # seconds from capture start
    freq_offset_hz: float  # carrier offset from tuned centre
    snr_db: float


def extract_doppler_curve(
    iq: np.ndarray,
    fs: float,
    window_s: float = 0.5,
    overlap: float = 0.5,
    search_bw_hz: float | None = None,
) -> list[DopplerSample]:
    """
    Track the dominant carrier offset across a capture.

    For each (overlapping) window we FFT, find the strongest bin, and
    parabolically interpolate around it for sub-bin frequency resolution.
    A simple peak/median ratio gives an SNR estimate that later weights
    the least-squares solve.

    `search_bw_hz` optionally restricts the peak search to +/- that band
    around DC -- useful when the satellite has been pre-tuned close to
    centre and you want to reject out-of-band interferers.
    """
    win_n = int(window_s * fs)
    hop = max(1, int(win_n * (1 - overlap)))
    if win_n < 16 or win_n > len(iq):
        raise ValueError("window_s incompatible with capture length / fs")

    window = get_window("hann", win_n).astype(np.float32)
    freqs = np.fft.fftshift(np.fft.fftfreq(win_n, d=1.0 / fs))

    if search_bw_hz is not None:
        mask = np.abs(freqs) <= search_bw_hz
    else:
        mask = np.ones_like(freqs, dtype=bool)

    samples: list[DopplerSample] = []
    for start in range(0, len(iq) - win_n, hop):
        seg = iq[start:start + win_n] * window
        spec = np.fft.fftshift(np.fft.fft(seg))
        mag = np.abs(spec)
        mag_search = np.where(mask, mag, 0.0)

        k = int(np.argmax(mag_search))
        if k == 0 or k == len(mag) - 1:
            f_peak = freqs[k]
        else:
            f_peak = _parabolic_peak(freqs, mag, k)

        noise = np.median(mag[mag > 0]) + 1e-12
        snr_db = 20 * math.log10(mag[k] / noise)

        t_centre = (start + win_n / 2) / fs
        samples.append(DopplerSample(t_centre, float(f_peak), float(snr_db)))

    return samples


def _parabolic_peak(freqs: np.ndarray, mag: np.ndarray, k: int) -> float:
    """Quadratic interpolation of a spectral peak for sub-bin accuracy."""
    a, b, c = mag[k - 1], mag[k], mag[k + 1]
    denom = (a - 2 * b + c)
    delta = 0.5 * (a - c) / denom if denom != 0 else 0.0
    bin_hz = freqs[1] - freqs[0]
    return freqs[k] + delta * bin_hz


def doppler_to_range_rate(freq_offset_hz: float, carrier_hz: float) -> float:
    """
    Invert the Doppler relation: range-rate [m/s] from carrier offset [Hz].

    f_offset = -(range_rate / c) * carrier  ->  range_rate = -f_offset*c/carrier
    """
    return -freq_offset_hz * C_LIGHT / carrier_hz


def estimate_tca(samples: list[DopplerSample]) -> float | None:
    """
    Time of closest approach = Doppler zero-crossing (max slope point).

    Returns the interpolated time [s] where the offset crosses zero going
    from +ve (approaching) to -ve (receding), or None if no crossing.
    """
    for prev, nxt in zip(samples, samples[1:]):
        if prev.freq_offset_hz >= 0 >= nxt.freq_offset_hz:
            span = nxt.freq_offset_hz - prev.freq_offset_hz
            if span == 0:
                return prev.t_s
            frac = prev.freq_offset_hz / (prev.freq_offset_hz - nxt.freq_offset_hz)
            return prev.t_s + frac * (nxt.t_s - prev.t_s)
    return None


# --------------------------------------------------------------------------- #
# Position solver
# --------------------------------------------------------------------------- #
@dataclass
class DopplerObservation:
    """
    A measured range-rate tied to a known satellite state.

    sat_ecef / sat_vel_ecef come from orbit_predictor.observe() at the
    same instant the range-rate was measured.
    """
    sat_ecef: np.ndarray
    sat_vel_ecef: np.ndarray
    measured_range_rate: float
    weight: float = 1.0


def _predicted_range_rate(rx_ecef: np.ndarray, obs: DopplerObservation) -> float:
    los = obs.sat_ecef - rx_ecef
    rng = np.linalg.norm(los)
    return float(np.dot(obs.sat_vel_ecef, los / rng))


def solve_position_doppler(
    observations: list[DopplerObservation],
    initial_guess_ecef: np.ndarray,
    max_iter: int = 30,
    tol_m: float = 1.0,
) -> tuple[np.ndarray, dict]:
    """
    Weighted Gauss-Newton solve for receiver ECEF from range-rate residuals.

    Needs >= 3 well-spread observations for a 3-D fix (more for robustness).
    The Jacobian of range-rate w.r.t. receiver position is derived
    analytically below.

    Returns (rx_ecef, info) where info carries convergence diagnostics.
    """
    if len(observations) < 3:
        raise ValueError("Need at least 3 Doppler observations for a 3-D fix.")

    x = initial_guess_ecef.astype(float).copy()
    weights = np.array([o.weight for o in observations])
    history = []

    for it in range(max_iter):
        residuals = np.empty(len(observations))
        jac = np.empty((len(observations), 3))

        for i, obs in enumerate(observations):
            los = obs.sat_ecef - x
            rng = np.linalg.norm(los)
            u = los / rng
            pred = float(np.dot(obs.sat_vel_ecef, u))
            residuals[i] = obs.measured_range_rate - pred

            # d(range_rate)/d(rx) : derivative of v . (s-x)/|s-x|
            v = obs.sat_vel_ecef
            drdx = -(v / rng) + (np.dot(v, los) * los) / rng ** 3
            jac[i] = -drdx  # residual = meas - pred, so chain a sign

        # Gauss-Newton normal equations for r = meas - pred:
        #   r(x + d) ~= r + J d = 0  ->  J^T W J d = -J^T W r
        w = np.diag(weights)
        jtwj = jac.T @ w @ jac
        jtwr = jac.T @ w @ residuals
        # Levenberg-Marquardt damping keeps the step sane when the geometry
        # is poorly conditioned (e.g. nearly co-planar range-rate vectors).
        lm = 1e-3 * np.trace(jtwj) / 3.0
        try:
            delta = np.linalg.solve(jtwj + lm * np.eye(3), -jtwr)
        except np.linalg.LinAlgError:
            delta, *_ = np.linalg.lstsq(jtwj + lm * np.eye(3), -jtwr, rcond=None)

        # Clamp very large steps so a bad linearisation can't fling the
        # estimate off the planet before it settles.
        max_step = 5e5  # 500 km
        if np.linalg.norm(delta) > max_step:
            delta *= max_step / np.linalg.norm(delta)

        x += delta
        step = float(np.linalg.norm(delta))
        rms = float(np.sqrt(np.mean(residuals ** 2)))
        history.append((it, step, rms))
        if step < tol_m:
            break

    cov = np.linalg.pinv(jtwj)
    info = {
        "iterations": it + 1,
        "step_m": step,
        "rms_range_rate": rms,
        "converged": step < tol_m,
        "history": history,
        "covariance": cov,
        "gdop": float(np.sqrt(np.trace(cov))),
    }
    return x, info


def ecef_to_geodetic(ecef: np.ndarray) -> tuple[float, float, float]:
    """ECEF [m] -> (lat_deg, lon_deg, alt_m) via Bowring's method."""
    from orbit_predictor import WGS84_A, WGS84_E2

    x, y, z = ecef
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - WGS84_E2))
    for _ in range(8):  # Bowring converges in a handful of steps
        n = WGS84_A / math.sqrt(1 - WGS84_E2 * math.sin(lat) ** 2)
        alt = p / math.cos(lat) - n
        lat = math.atan2(z, p * (1 - WGS84_E2 * n / (n + alt)))
    return math.degrees(lat), math.degrees(lon), alt


# --------------------------------------------------------------------------- #
# End-to-end convenience
# --------------------------------------------------------------------------- #
def fix_from_passes(
    measured: list[DopplerObservation],
    initial_station: GroundStation,
) -> dict:
    """
    Run the solver from a ground-station first guess and report the fix.
    """
    x0 = initial_station.ecef
    rx, info = solve_position_doppler(measured, x0)
    lat, lon, alt = ecef_to_geodetic(rx)
    err = float(np.linalg.norm(rx - initial_station.ecef))
    return {
        "lat_deg": lat,
        "lon_deg": lon,
        "alt_m": alt,
        "ecef": rx,
        "offset_from_guess_m": err,
        **info,
    }


# --------------------------------------------------------------------------- #
# Self-test: synthesize a Doppler scenario and confirm we recover position
# --------------------------------------------------------------------------- #
def _selftest() -> None:
    """
    Build a few synthetic satellite geometries around the true station,
    generate noise-free range-rates, then verify the solver recovers the
    truth from a displaced first guess.
    """
    rng = np.random.default_rng(404)
    truth = GroundStation(11.0205, 77.2257, 420.0)
    x_true = truth.ecef

    obs_list: list[DopplerObservation] = []
    for _ in range(6):
        # Random LEO-ish satellite ~750 km up around the station.
        direction = rng.normal(size=3)
        direction /= np.linalg.norm(direction)
        sat = x_true + direction * (750e3 + rng.uniform(-50e3, 50e3))
        vel = rng.normal(size=3)
        vel = vel / np.linalg.norm(vel) * 7500.0  # ~LEO speed
        los = sat - x_true
        rr = float(np.dot(vel, los / np.linalg.norm(los)))
        obs_list.append(DopplerObservation(sat, vel, rr, weight=1.0))

    guess = GroundStation(11.2, 77.0, 0.0)
    result = fix_from_passes(obs_list, guess)
    print("Doppler position self-test")
    print(f"  true   : {truth.lat_deg:.5f}, {truth.lon_deg:.5f}")
    print(f"  solved : {result['lat_deg']:.5f}, {result['lon_deg']:.5f}")
    print(f"  3-D error vs truth: {np.linalg.norm(result['ecef'] - x_true):.2f} m")
    print(f"  iterations: {result['iterations']}, GDOP {result['gdop']:.2f}")


if __name__ == "__main__":
    _selftest()
