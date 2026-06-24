# Bill of Materials (BOM) — LEO-PNT Receiver Prototype

**Team 404 — Bannari Amman Institute of Technology**
Prices are indicative (INR), 2025–26, for budgeting the prototype.

---

## 1. Core RF Front End

| Item | Spec | Qty | ~Cost (₹) | Status |
|------|------|-----|-----------|--------|
| RTL-SDR Blog V4 | R828D tuner, RTL2832U, 500 kHz–1.75 GHz, 8-bit ADC, up to 3.2 MS/s | 1 | 3,200 | ✅ Have |
| Stub antenna (kit) | Telescopic, supplied with dongle | 1 | (incl.) | ✅ Have |
| V-dipole antenna | DIY, elements cut for 137 MHz (~50.5 cm each, 120° V) | 1 | 400 | 🔜 To build |
| RG-58 coax + SMA | Low-loss feedline, ~3 m, SMA male–male | 1 | 350 | 🔜 |
| SMA–MCX adapter | To match RTL-SDR MCX/SMA as needed | 1 | 120 | 🔜 |

**Antenna note:** The 137 MHz V-dipole is the single biggest SNR upgrade for
Orbcomm/NOAA reception. Element length ≈ 0.25·λ; λ = c/f = 2.19 m at 137 MHz
⇒ each arm ≈ 50–53 cm, opened to a ~120° "V", oriented N–S for best LEO pass
coverage.

---

## 2. Optional RF Improvements

| Item | Spec | Qty | ~Cost (₹) | Priority |
|------|------|-----|-----------|----------|
| 137 MHz SAW/LNA | Inline LNA + bandpass, ~20 dB gain | 1 | 1,500 | Medium |
| FM broadcast band-stop | Reject strong 88–108 MHz QRM | 1 | 700 | Medium |
| Bias-tee (V4 built-in) | Powers inline LNA over coax | — | (built-in) | — |
| QFH antenna (L-band) | For future Iridium 1.6 GHz | 1 | 1,800 | Future |

---

## 3. Inertial Sensor (for EKF fusion)

| Item | Spec | Qty | ~Cost (₹) | Status |
|------|------|-----|-----------|--------|
| MPU-9250 / ICM-20948 IMU | 9-DoF (accel + gyro + mag), I²C | 1 | 600 | 🔜 |
| Jumper wires / breadboard | Prototyping | 1 | 150 | 🔜 |

---

## 4. Compute

| Item | Spec | Qty | ~Cost (₹) | Status |
|------|------|-----|-----------|--------|
| Windows laptop | Lenovo LOQ 15IRX10 — reception (SDRSharp) | 1 | (owned) | ✅ Have |
| Ubuntu Linux machine | Development / GNU Radio / Python pipeline | 1 | (owned) | ✅ Have |
| Raspberry Pi 4 (future) | 4 GB, edge deployment of TFLite classifier | 1 | 4,500 | Future |

---

## 5. Software (all free / open)

| Software | Version | Role |
|----------|---------|------|
| SDRSharp (SDR#) | latest | Reception, IQ recording (Windows) |
| SatDump | v1.2.2 | Satellite (NOAA/Meteor) decoding |
| Fldigi | 4.2.11 | Morse / digital mode decoding |
| JAERO | v1.0.4.13 | ACARS / aircraft datalink decoding |
| VB-Audio Virtual Cable | latest | Audio routing between apps (Windows) |
| GNU Radio | 3.10+ | Flowgraph DSP (Ubuntu) |
| Python | 3.10+ | Doppler/orbit/EKF/ML pipeline |

Python libs: `pyrtlsdr`, `sgp4`, `numpy`, `scipy`, `matplotlib`, `folium`,
`tensorflow` / `tensorflow-lite`, `requests`.

---

## 6. Indicative Total (prototype, excluding owned laptops)

| Tier | Items | ~Cost (₹) |
|------|-------|-----------|
| Minimum viable (have + V-dipole) | RTL-SDR V4 + DIY antenna + feedline | ~4,100 |
| Recommended | + LNA + filter + IMU | ~7,900 |
| Full (with edge + L-band) | + Pi 4 + QFH | ~14,200 |

> The headline message for the innovation challenge: a **functional
> GPS-denied positioning prototype for under ₹8,000** using commodity parts.
