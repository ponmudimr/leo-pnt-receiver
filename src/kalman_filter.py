"""
kalman_filter.py
================
Extended Kalman Filter fusing IMU dead-reckoning with intermittent
satellite Doppler position fixes.

Part of the Cognitive Opportunistic LEO-PNT Receiver System.
Team 404 - Bannari Amman Institute of Technology.

Why an EKF here
---------------
LEO SoOp fixes are *sparse*: a usable Doppler curve only arrives during a
pass (minutes long, several times an hour). Between fixes the receiver must
coast on inertial data. The EKF:

  * predicts position/velocity from IMU specific-force + gyro at high rate,
  * corrects with a Doppler position fix (from doppler_solver.py) whenever
    one is available,
  * tracks an accelerometer bias so dead-reckoning drift stays bounded.

State vector (9):  [ px py pz  vx vy vz  bax bay baz ]  in local ENU [m, m/s, m/s^2]
Process input   :  IMU specific force (3) + gravity, integrated in predict().
Measurement     :  ENU position from the Doppler solver.

This is intentionally a local-ENU formulation around a reference origin so
the maths stays readable; convert the Doppler ECEF fix to ENU before update().

Dependencies:
    pip install numpy
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

GRAVITY = np.array([0.0, 0.0, -9.80665])  # ENU gravity vector [m/s^2]


# --------------------------------------------------------------------------- #
# ENU reference frame helpers
# --------------------------------------------------------------------------- #
@dataclass
class ENUOrigin:
    """A local tangent-plane frame anchored at a reference lat/lon/alt."""
    lat_deg: float
    lon_deg: float
    alt_m: float

    def ecef_to_enu(self, ecef: np.ndarray) -> np.ndarray:
        from orbit_predictor import GroundStation

        ref = GroundStation(self.lat_deg, self.lon_deg, self.alt_m).ecef
        lat = math.radians(self.lat_deg)
        lon = math.radians(self.lon_deg)
        d = ecef - ref
        sl, cl = math.sin(lat), math.cos(lat)
        so, co = math.sin(lon), math.cos(lon)
        e = -so * d[0] + co * d[1]
        n = -sl * co * d[0] - sl * so * d[1] + cl * d[2]
        u = cl * co * d[0] + cl * so * d[1] + sl * d[2]
        return np.array([e, n, u])


# --------------------------------------------------------------------------- #
# EKF
# --------------------------------------------------------------------------- #
@dataclass
class EKFConfig:
    accel_noise: float = 0.20        # IMU accel white noise [m/s^2/sqrt(Hz)]
    accel_bias_walk: float = 1e-3    # accel bias random walk [m/s^3/sqrt(Hz)]
    pos_meas_noise: float = 25.0     # Doppler fix std [m] (1-sigma)
    init_pos_var: float = 1e4        # [m^2]
    init_vel_var: float = 1.0        # [(m/s)^2]
    init_bias_var: float = 1e-2      # [(m/s^2)^2]


@dataclass
class EKFState:
    x: np.ndarray = field(default_factory=lambda: np.zeros(9))
    P: np.ndarray = field(default_factory=lambda: np.eye(9))


class IMUSatelliteEKF:
    """
    9-state EKF for IMU + Doppler-fix fusion in a local ENU frame.

    Usage::

        ekf = IMUSatelliteEKF(EKFConfig())
        ekf.initialize(pos0_enu, vel0_enu)
        for imu in stream:                # high rate
            ekf.predict(imu.accel, imu.dt)
        ekf.update(doppler_fix_enu)       # whenever a pass yields a fix
        print(ekf.position, ekf.velocity)
    """

    def __init__(self, config: EKFConfig | None = None):
        self.cfg = config or EKFConfig()
        self.state = EKFState()
        self._initialized = False

    # -- lifecycle ------------------------------------------------------- #
    def initialize(self, pos_enu: np.ndarray, vel_enu: np.ndarray | None = None):
        x = np.zeros(9)
        x[0:3] = pos_enu
        if vel_enu is not None:
            x[3:6] = vel_enu
        P = np.diag([
            *( [self.cfg.init_pos_var] * 3 ),
            *( [self.cfg.init_vel_var] * 3 ),
            *( [self.cfg.init_bias_var] * 3 ),
        ])
        self.state = EKFState(x, P)
        self._initialized = True

    # -- prediction (IMU) ------------------------------------------------ #
    def predict(self, accel_body: np.ndarray, dt: float):
        """
        Propagate with measured specific force over interval dt.

        Bias is subtracted from the raw accel; gravity is added back to
        get inertial acceleration. A constant-acceleration discretisation
        is used (fine for the dt < 0.05 s IMU rates we expect).
        """
        if not self._initialized:
            raise RuntimeError("EKF not initialized")

        x = self.state.x
        pos, vel, bias = x[0:3], x[3:6], x[6:9]
        accel = (accel_body - bias) + GRAVITY

        # State propagation
        pos_new = pos + vel * dt + 0.5 * accel * dt ** 2
        vel_new = vel + accel * dt
        x_new = np.concatenate([pos_new, vel_new, bias])

        # Jacobian F = d f / d x
        F = np.eye(9)
        F[0:3, 3:6] = np.eye(3) * dt
        F[0:3, 6:9] = -0.5 * np.eye(3) * dt ** 2   # pos depends on -bias
        F[3:6, 6:9] = -np.eye(3) * dt              # vel depends on -bias

        # Process noise Q (accel white noise + bias random walk)
        qa = self.cfg.accel_noise ** 2
        qb = self.cfg.accel_bias_walk ** 2
        Q = np.zeros((9, 9))
        Q[0:3, 0:3] = np.eye(3) * qa * dt ** 3 / 3
        Q[0:3, 3:6] = np.eye(3) * qa * dt ** 2 / 2
        Q[3:6, 0:3] = np.eye(3) * qa * dt ** 2 / 2
        Q[3:6, 3:6] = np.eye(3) * qa * dt
        Q[6:9, 6:9] = np.eye(3) * qb * dt

        self.state.x = x_new
        self.state.P = F @ self.state.P @ F.T + Q

    # -- correction (Doppler fix) --------------------------------------- #
    def update(self, pos_meas_enu: np.ndarray, meas_noise: float | None = None):
        """
        Correct with a position measurement (the Doppler-solver fix in ENU).
        """
        if not self._initialized:
            raise RuntimeError("EKF not initialized")

        H = np.zeros((3, 9))
        H[0:3, 0:3] = np.eye(3)
        r = float(meas_noise if meas_noise is not None else self.cfg.pos_meas_noise)
        R = np.eye(3) * r ** 2

        x, P = self.state.x, self.state.P
        y = pos_meas_enu - H @ x            # innovation
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)      # Kalman gain

        self.state.x = x + K @ y
        # Joseph form for numerical stability of the covariance
        I_KH = np.eye(9) - K @ H
        self.state.P = I_KH @ P @ I_KH.T + K @ R @ K.T
        return {"innovation": y, "nis": float(y @ np.linalg.inv(S) @ y)}

    # -- accessors ------------------------------------------------------- #
    @property
    def position(self) -> np.ndarray:
        return self.state.x[0:3].copy()

    @property
    def velocity(self) -> np.ndarray:
        return self.state.x[3:6].copy()

    @property
    def accel_bias(self) -> np.ndarray:
        return self.state.x[6:9].copy()

    @property
    def position_std(self) -> np.ndarray:
        return np.sqrt(np.diag(self.state.P)[0:3])


# --------------------------------------------------------------------------- #
# Demo: coast on IMU, correct on sparse fixes, watch drift get reined in
# --------------------------------------------------------------------------- #
def _demo() -> None:
    rng = np.random.default_rng(404)
    dt = 0.02                       # 50 Hz IMU
    duration = 60.0                 # seconds
    steps = int(duration / dt)

    # Truth: constant easterly velocity of 5 m/s, no real acceleration.
    true_vel = np.array([5.0, 0.0, 0.0])
    true_pos = np.zeros(3)
    true_bias = np.array([0.05, -0.03, 0.02])  # unknown accel bias

    ekf = IMUSatelliteEKF(EKFConfig())
    ekf.initialize(np.zeros(3), np.array([4.0, 0.0, 0.0]))

    drift_only = np.zeros(3)
    drift_vel = np.array([4.0, 0.0, 0.0])

    for k in range(steps):
        t = k * dt
        true_pos = true_pos + true_vel * dt

        # IMU reads gravity-compensated specific force + bias + noise.
        accel_meas = (-GRAVITY) + true_bias + rng.normal(0, 0.2, 3)
        ekf.predict(accel_meas, dt)

        # Pure dead-reckoning for comparison (no filter correction).
        drift_acc = (accel_meas + GRAVITY)
        drift_vel = drift_vel + drift_acc * dt
        drift_only = drift_only + drift_vel * dt

        # A Doppler fix arrives every 15 s (sparse, like a real pass).
        if k > 0 and k % int(15 / dt) == 0:
            noisy_fix = true_pos + rng.normal(0, 25.0, 3)
            ekf.update(noisy_fix)

    print("IMU + Doppler EKF demo (60 s run)")
    print(f"  truth position      : {true_pos}")
    print(f"  EKF  position       : {ekf.position}")
    print(f"  dead-reckon only    : {drift_only}")
    print(f"  EKF  error  [m]     : {np.linalg.norm(ekf.position - true_pos):.2f}")
    print(f"  drift error [m]     : {np.linalg.norm(drift_only - true_pos):.2f}")
    print(f"  estimated accel bias: {ekf.accel_bias}  (true {true_bias})")


if __name__ == "__main__":
    _demo()
