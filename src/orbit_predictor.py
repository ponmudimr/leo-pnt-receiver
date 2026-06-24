"""
orbit_predictor.py
==================
TLE download + SGP4 orbit propagation + pass prediction for a fixed
ground station.

Part of the Cognitive Opportunistic LEO-PNT Receiver System.
Team 404 - Bannari Amman Institute of Technology.

This module:
  1. Downloads fresh TLEs (Space-Track preferred, CelesTrak fallback).
  2. Propagates satellite state vectors with SGP4.
  3. Converts ECI -> ECEF -> topocentric (az/el/range) for the station.
  4. Predicts visible passes (rise/culminate/set) over a time window.
  5. Computes the instantaneous range-rate, which is what produces the
     Doppler shift used by doppler_solver.py.

Default ground station is the project test site near Sulur AFB,
Coimbatore, Tamil Nadu:  11.0205 N, 77.2257 E.

Dependencies:
    pip install sgp4 numpy requests

References:
    Vallado, "Fundamentals of Astrodynamics and Applications", 4th ed.
    SGP4 model: Hoots & Roehrich, Spacetrack Report #3.
"""

from __future__ import annotations

import os
import math
import datetime as dt
from dataclasses import dataclass, field
from typing import Iterable

import numpy as np

try:
    from sgp4.api import Satrec, jday
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "python-sgp4 is required: pip install sgp4"
    ) from exc


# --------------------------------------------------------------------------- #
# Physical constants
# --------------------------------------------------------------------------- #
WGS84_A = 6378137.0              # semi-major axis [m]
WGS84_F = 1.0 / 298.257223563    # flattening
WGS84_E2 = WGS84_F * (2 - WGS84_F)  # first eccentricity squared
OMEGA_EARTH = 7.2921150e-5       # Earth rotation rate [rad/s]
C_LIGHT = 299_792_458.0          # speed of light [m/s]

# Project default ground station
DEFAULT_STATION = dict(lat_deg=11.0205, lon_deg=77.2257, alt_m=420.0)


# --------------------------------------------------------------------------- #
# Data containers
# --------------------------------------------------------------------------- #
@dataclass
class GroundStation:
    """Observer location on the WGS-84 ellipsoid."""
    lat_deg: float
    lon_deg: float
    alt_m: float = 0.0

    @property
    def ecef(self) -> np.ndarray:
        """Station position in ECEF [m]."""
        lat = math.radians(self.lat_deg)
        lon = math.radians(self.lon_deg)
        n = WGS84_A / math.sqrt(1 - WGS84_E2 * math.sin(lat) ** 2)
        x = (n + self.alt_m) * math.cos(lat) * math.cos(lon)
        y = (n + self.alt_m) * math.cos(lat) * math.sin(lon)
        z = (n * (1 - WGS84_E2) + self.alt_m) * math.sin(lat)
        return np.array([x, y, z])


@dataclass
class Observation:
    """A single topocentric look at a satellite."""
    time: dt.datetime
    az_deg: float
    el_deg: float
    range_m: float
    range_rate_ms: float           # +ve = receding
    sat_ecef: np.ndarray = field(repr=False)

    def doppler_hz(self, carrier_hz: float) -> float:
        """Classical Doppler shift for a given downlink carrier."""
        return -self.range_rate_ms / C_LIGHT * carrier_hz


@dataclass
class Pass:
    """A contiguous above-horizon visibility window."""
    aos: Observation              # acquisition of signal (rise)
    tca: Observation              # time of closest approach (max elevation)
    los: Observation              # loss of signal (set)
    samples: list[Observation] = field(default_factory=list, repr=False)

    @property
    def duration_s(self) -> float:
        return (self.los.time - self.aos.time).total_seconds()

    @property
    def max_elevation_deg(self) -> float:
        return self.tca.el_deg


# --------------------------------------------------------------------------- #
# TLE acquisition
# --------------------------------------------------------------------------- #
# CelesTrak group endpoints keyed by the constellations we care about.
CELESTRAK_GROUPS = {
    "orbcomm": "https://celestrak.org/NORAD/elements/gp.php?GROUP=orbcomm&FORMAT=tle",
    "noaa": "https://celestrak.org/NORAD/elements/gp.php?GROUP=noaa&FORMAT=tle",
    "iridium": "https://celestrak.org/NORAD/elements/gp.php?GROUP=iridium-NEXT&FORMAT=tle",
    "weather": "https://celestrak.org/NORAD/elements/gp.php?GROUP=weather&FORMAT=tle",
}


def download_tles_celestrak(group: str, cache_dir: str = "data/tle") -> str:
    """
    Fetch a TLE catalogue group from CelesTrak and cache it locally.

    CelesTrak needs no login, which makes it the practical default for a
    student project. Space-Track (see below) gives the full catalogue but
    requires credentials.
    """
    import requests

    if group not in CELESTRAK_GROUPS:
        raise ValueError(f"Unknown group '{group}'. Options: {list(CELESTRAK_GROUPS)}")

    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"{group}.tle")

    resp = requests.get(CELESTRAK_GROUPS[group], timeout=30)
    resp.raise_for_status()
    with open(path, "w", encoding="ascii") as fh:
        fh.write(resp.text)
    return path


def download_tles_spacetrack(
    norad_ids: Iterable[int],
    cache_dir: str = "data/tle",
    username: str | None = None,
    password: str | None = None,
) -> str:
    """
    Fetch the latest TLEs for specific NORAD IDs from Space-Track.org.

    Credentials are read from the arguments or the SPACETRACK_USER /
    SPACETRACK_PASS environment variables. Never hard-code them.
    """
    import requests

    username = username or os.environ.get("SPACETRACK_USER")
    password = password or os.environ.get("SPACETRACK_PASS")
    if not (username and password):
        raise RuntimeError(
            "Space-Track credentials missing. Set SPACETRACK_USER / "
            "SPACETRACK_PASS or pass them explicitly."
        )

    ids = ",".join(str(i) for i in norad_ids)
    base = "https://www.space-track.org"
    query = (
        f"{base}/basicspacedata/query/class/gp/NORAD_CAT_ID/{ids}/"
        "orderby/EPOCH%20desc/format/tle"
    )

    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "spacetrack.tle")

    with requests.Session() as sess:
        login = sess.post(
            f"{base}/ajaxauth/login",
            data={"identity": username, "password": password},
            timeout=30,
        )
        login.raise_for_status()
        data = sess.get(query, timeout=60)
        data.raise_for_status()
        with open(path, "w", encoding="ascii") as fh:
            fh.write(data.text)
    return path


def load_tle_file(path: str) -> dict[str, Satrec]:
    """
    Parse a 2- or 3-line-element file into {name: Satrec}.

    Handles both the named (3-line) and bare (2-line) variants.
    """
    sats: dict[str, Satrec] = {}
    with open(path, "r", encoding="ascii", errors="ignore") as fh:
        lines = [ln.rstrip("\n") for ln in fh if ln.strip()]

    i = 0
    while i < len(lines):
        if lines[i].startswith("1 ") and i + 1 < len(lines):
            # bare 2-line set, name unknown
            name = f"OBJECT-{lines[i][2:7].strip()}"
            l1, l2 = lines[i], lines[i + 1]
            i += 2
        elif i + 2 < len(lines) and lines[i + 1].startswith("1 "):
            name = lines[i].strip()
            l1, l2 = lines[i + 1], lines[i + 2]
            i += 3
        else:
            i += 1
            continue
        try:
            sats[name] = Satrec.twoline2rv(l1, l2)
        except (ValueError, RuntimeError):
            continue
    return sats


# --------------------------------------------------------------------------- #
# Coordinate transforms
# --------------------------------------------------------------------------- #
def gmst_rad(when: dt.datetime) -> float:
    """
    Greenwich Mean Sidereal Time [rad] using the IAU-82 polynomial.

    Good to a few arc-seconds, which is far better than we need for
    pointing an omni antenna.
    """
    jd, fr = jday(
        when.year, when.month, when.day,
        when.hour, when.minute, when.second + when.microsecond * 1e-6,
    )
    t = ((jd + fr) - 2451545.0) / 36525.0
    gmst_sec = (
        67310.54841
        + (876600 * 3600 + 8640184.812866) * t
        + 0.093104 * t * t
        - 6.2e-6 * t ** 3
    )
    return math.radians((gmst_sec % 86400) / 240.0)  # 240 s = 1 deg


def eci_to_ecef(r_eci: np.ndarray, v_eci: np.ndarray, when: dt.datetime):
    """
    Rotate a TEME/ECI state vector into ECEF, accounting for the
    Coriolis term so that the velocity (hence range-rate) is correct.
    """
    theta = gmst_rad(when)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    rot = np.array([[cos_t, sin_t, 0.0],
                    [-sin_t, cos_t, 0.0],
                    [0.0, 0.0, 1.0]])
    r_ecef = rot @ r_eci
    omega = np.array([0.0, 0.0, OMEGA_EARTH])
    v_ecef = rot @ v_eci - np.cross(omega, r_ecef)
    return r_ecef, v_ecef


def ecef_to_topocentric(sat_ecef: np.ndarray, station: GroundStation):
    """
    Return (az_deg, el_deg, range_m) of a satellite from the station.
    """
    lat = math.radians(station.lat_deg)
    lon = math.radians(station.lon_deg)
    rho = sat_ecef - station.ecef

    # ECEF -> ENU
    sin_lat, cos_lat = math.sin(lat), math.cos(lat)
    sin_lon, cos_lon = math.sin(lon), math.cos(lon)
    enu = np.array([
        -sin_lon * rho[0] + cos_lon * rho[1],
        -sin_lat * cos_lon * rho[0] - sin_lat * sin_lon * rho[1] + cos_lat * rho[2],
        cos_lat * cos_lon * rho[0] + cos_lat * sin_lon * rho[1] + sin_lat * rho[2],
    ])
    east, north, up = enu
    rng = float(np.linalg.norm(rho))
    az = math.degrees(math.atan2(east, north)) % 360.0
    el = math.degrees(math.asin(up / rng))
    return az, el, rng


# --------------------------------------------------------------------------- #
# Propagation
# --------------------------------------------------------------------------- #
def observe(sat: Satrec, station: GroundStation, when: dt.datetime) -> Observation:
    """
    Propagate one satellite to `when` and return a topocentric Observation,
    including the range-rate that drives the Doppler curve.
    """
    jd, fr = jday(
        when.year, when.month, when.day,
        when.hour, when.minute, when.second + when.microsecond * 1e-6,
    )
    err, r_teme, v_teme = sat.sgp4(jd, fr)
    if err != 0:
        raise RuntimeError(f"SGP4 propagation error code {err}")

    r_eci = np.array(r_teme) * 1000.0   # km -> m
    v_eci = np.array(v_teme) * 1000.0
    r_ecef, v_ecef = eci_to_ecef(r_eci, v_eci, when)

    az, el, rng = ecef_to_topocentric(r_ecef, station)

    # Range-rate = projection of relative velocity onto the line of sight.
    los_unit = (r_ecef - station.ecef) / rng
    range_rate = float(np.dot(v_ecef, los_unit))

    return Observation(when, az, el, rng, range_rate, r_ecef)


def predict_passes(
    sat: Satrec,
    station: GroundStation,
    start: dt.datetime,
    hours: float = 24.0,
    step_s: float = 10.0,
    min_elevation_deg: float = 5.0,
) -> list[Pass]:
    """
    Scan a time window and return every pass above `min_elevation_deg`.

    A coarse fixed step (default 10 s) is enough to bracket LEO passes,
    which last several minutes. doppler_solver.py later resamples the
    Doppler curve from real IQ at the true cadence.
    """
    passes: list[Pass] = []
    n_steps = int(hours * 3600 / step_s)

    in_pass = False
    current: list[Observation] = []

    for k in range(n_steps + 1):
        when = start + dt.timedelta(seconds=k * step_s)
        try:
            obs = observe(sat, station, when)
        except RuntimeError:
            continue

        if obs.el_deg >= min_elevation_deg:
            current.append(obs)
            in_pass = True
        elif in_pass:
            passes.append(_finalize_pass(current))
            current = []
            in_pass = False

    if current:
        passes.append(_finalize_pass(current))
    return passes


def _finalize_pass(samples: list[Observation]) -> Pass:
    tca = max(samples, key=lambda o: o.el_deg)
    return Pass(aos=samples[0], tca=tca, los=samples[-1], samples=samples)


# --------------------------------------------------------------------------- #
# CLI demo
# --------------------------------------------------------------------------- #
def _demo() -> None:
    station = GroundStation(**DEFAULT_STATION)
    print(f"Ground station ECEF: {station.ecef}")

    try:
        path = download_tles_celestrak("orbcomm")
        sats = load_tle_file(path)
    except Exception as exc:  # noqa: BLE001 - offline-friendly demo
        print(f"[!] Could not fetch live TLEs ({exc}); nothing to propagate.")
        return

    print(f"Loaded {len(sats)} Orbcomm objects.")
    now = dt.datetime.utcnow()

    # Predict passes for the first few catalogued satellites.
    for name, sat in list(sats.items())[:3]:
        passes = predict_passes(sat, station, now, hours=12.0)
        print(f"\n{name}: {len(passes)} pass(es) in next 12 h")
        for p in passes:
            print(
                f"  AOS {p.aos.time:%H:%M:%S}  "
                f"max-el {p.max_elevation_deg:5.1f} deg  "
                f"dur {p.duration_s/60:4.1f} min  "
                f"Doppler@137.5MHz peak "
                f"{p.tca.doppler_hz(137.5e6):+.0f} Hz"
            )


if __name__ == "__main__":
    _demo()
