<h1 align="center">🛰️ leo-pnt-receiver</h1>

<p align="center">
  <b>Cognitive Opportunistic LEO-PNT Receiver System</b><br>
  GPS-denied positioning from LEO Signals of Opportunity (SoOp) using Doppler + ML
</p>

<p align="center">
  <img src="https://img.shields.io/badge/status-prototype-orange" alt="status">
  <img src="https://img.shields.io/badge/SDR-RTL--SDR%20V4-blue" alt="sdr">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="python">
  <img src="https://img.shields.io/badge/domain-Defence%20PNT-darkgreen" alt="domain">
  <img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="license">
  <img src="https://img.shields.io/badge/team-Team%20404-red" alt="team">
</p>

---

## 📡 Problem Statement

Defence platforms depend on GNSS (GPS / NavIC) for Position, Navigation and
Timing. GNSS arrives at ~−130 dBm — below the noise floor — making it **easy
to jam and spoof**. In contested/GPS-denied environments, platforms fall back
to inertial navigation, which **drifts without bound**.

**We need an independent, hard-to-deny absolute-position source to bound that
drift.** See [`docs/problem_statement.md`](docs/problem_statement.md).

## 💡 Solution Concept — SoOp + Doppler + ML

Low Earth Orbit is crowded with strong, fast-moving comm/weather satellites
(Orbcomm, Iridium, NOAA…). They carry **no navigation code**, but their
**Doppler shift is fully determined by known orbits (TLEs)**. By measuring a
satellite's Doppler curve over a pass and matching it to its predicted
range-rate, we **solve for receiver position — without GPS**.

- **Opportunistic** — exploit whatever LEO emitter is overhead.
- **Cognitive** — an on-device ML classifier senses the spectrum and schedules
  the tuner to the most useful emitter.
- **Resilient** — strong LEO signals + many emitters = hard to jam; correct
  Doppler geometry for known orbits = hard to spoof.

## 🧭 System Architecture

```mermaid
flowchart LR
    A[RTL-SDR V4<br/>antenna] --> B[Spectrum Sense<br/>IQ capture]
    B --> C[ML Classifier<br/>signal_classifier.py]
    C -->|useful SoOp| D[Pass Scheduler<br/>orbit_predictor.py]
    D --> E[Doppler Tracker<br/>doppler_solver.py]
    E --> F[Range-rate -> LSQ<br/>position fix]
    G[IMU] --> H[EKF Fusion<br/>kalman_filter.py]
    F --> H
    D -. TLE / SGP4 .-> E
    H --> I[(Position / Time<br/>output)]
```

<details>
<summary>ASCII fallback</summary>

```
 Antenna ─▶ RTL-SDR ─▶ Spectrum sense ─▶ ML classify ─▶ Pass schedule
                                                            │ (TLE/SGP4)
                                                            ▼
   IMU ─▶ EKF ◀── LSQ position ◀── Range-rate ◀── Doppler track
            │
            ▼
      Position / Time
```
</details>

## 🔧 Hardware

| Item | Spec |
|------|------|
| **RTL-SDR Blog V4** | R828D tuner, 500 kHz–1.75 GHz, 8-bit, ≤3.2 MS/s |
| Antenna | Stub (have) → **137 MHz V-dipole** (upgrade) → QFH (future L-band) |
| IMU | MPU-9250 / ICM-20948 9-DoF (for EKF fusion) |
| Compute | Lenovo LOQ 15IRX10 (Win, reception) + Ubuntu dev box; Raspberry Pi 4 (future edge) |

Full bill of materials: [`hardware/BOM.md`](hardware/BOM.md).

## 🧰 Software Stack

| Tool | Role |
|------|------|
| SDRSharp (SDR#) | Reception, IQ recording (Windows) |
| SatDump v1.2.2 | NOAA/Meteor satellite decoding |
| Fldigi 4.2.11 | Morse / digital decoding |
| JAERO v1.0.4.13 | ACARS aircraft datalink |
| VB-Audio Virtual Cable | Inter-app audio routing |
| GNU Radio 3.10+ | DSP flowgraphs (Ubuntu) |
| **Python pipeline** | `pyrtlsdr`, `sgp4`, `numpy`, `scipy`, `matplotlib`, `folium`, `tensorflow-lite` |

## 📶 Signals Received So Far

Confirmed with the RTL-SDR V4 near Sulur AFB, Coimbatore (11.0205°N,
77.2257°E). Full log: [`docs/frequency_log.md`](docs/frequency_log.md).

| Freq (MHz) | Source | Type | Status |
|-----------|--------|------|--------|
| 137.912 | Orbcomm FM109 | Data bursts | ✅ **Primary Doppler target** |
| 137.279 | Orbcomm | Carrier / beeps | ✅ Clean Doppler S-curve |
| 137.620 | NOAA 15 | APT image | ⚠️ Partial (antenna-limited) |
| 228.796 | TACAN | Morse nav beacon | ✅ Decoded (Fldigi) |
| 115.200 | Coimbatore VOR | VOR | ✅ Ident "CBE" |
| 128.300 | Sulur approach | ATC voice | ✅ Live |
| 253.760 / 262.077 / 274.558 | MilSat band | Downlinks | ✅ Observed |
| 313.630 / 332.799 / 345.700 | IAF aircraft | IFF/datalink | ✅ Observed |
| 145.599 | Ham beacon | CW (VU) | ⚠️ Partial |
| 160.500 | Indian Railways | NFM | ✅ |
| 222.849 | Meteor scatter | Pings | ✅ |
| 446.400 | PMR446 | NFM | ✅ |
| 12.095 / 28.800 | SW / 10 m | AM / SSB | ✅ |

## 🗓️ Build Timeline (6 weeks)

| Week | Milestone |
|------|-----------|
| **1** | RTL-SDR setup, SDR# config, baseline reception, frequency survey |
| **2** | Confirm Orbcomm/NOAA Doppler S-curve; record labelled IQ captures |
| **3** | `orbit_predictor.py` — TLE/SGP4 pass prediction validated vs observed |
| **4** | `doppler_solver.py` — curve extraction + least-squares position fix |
| **5** | `signal_classifier.py` CNN trained; `kalman_filter.py` EKF fusion |
| **6** | Field test (V-dipole), end-to-end fix demo, report & submission |

## 🚀 How to Replicate

```bash
# 1. Clone
git clone https://github.com/<your-username>/leo-pnt-receiver.git
cd leo-pnt-receiver

# 2. Environment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Predict tonight's Orbcomm passes over the station
python src/orbit_predictor.py

# 4. Verify the Doppler position solver (synthetic self-test)
python src/doppler_solver.py

# 5. Verify the IMU + Doppler EKF (drift-bounding demo)
python src/kalman_filter.py

# 6. (optional) ML classifier feature smoke-test
python src/signal_classifier.py
```

Record IQ in SDR# (Baseband WAV) or `rtl_sdr -f 137912000 -s 2048000 cap.raw`,
drop it in `data/`, and feed it to `doppler_solver.load_iq_*`.

> Each module runs a **self-test / demo** when executed directly — no
> hardware needed to validate the maths.

## 👥 Team & Institution

**Team 404** — Second-year B.E. Electronics & Communication Engineering
**Bannari Amman Institute of Technology (BIT)**, Sathyamangalam, Tamil Nadu

| Member | Roll No. |
|--------|----------|
| Ponmudi M R | 22EC004 |
| Dinesh | — |
| Pratiksha | — |

Submitted toward the **iDEX / DRDO Defence Innovation Challenge** theme on
Cognitive Opportunistic LEO-PNT Receiver Systems.

## 📚 References

1. Z. M. Kassas et al., *"Signals of Opportunity Navigation with LEO
   Satellites,"* ASPIN Laboratory — foundational SoOp Doppler navigation.
2. Hoots & Roehrich, *Spacetrack Report #3* — SGP4/SDP4 orbit model.
3. Vallado, *Fundamentals of Astrodynamics and Applications*, 4th ed.
4. CelesTrak — TLE catalogues (https://celestrak.org).
5. Space-Track.org — authoritative TLE source.
6. RTL-SDR Blog — V4 dongle documentation (https://www.rtl-sdr.com).
7. US Navy Transit (NNSS) — historical satellite-Doppler positioning.

---

<p align="center"><i>Passive · Low-cost · GPS-independent · Hard to jam, hard to spoof.</i></p>

> **Disclaimer:** Receive-only research prototype. All signals are observed
> passively under applicable amateur/experimental norms; no transmissions are
> made. Built for academic and defence-innovation evaluation.
