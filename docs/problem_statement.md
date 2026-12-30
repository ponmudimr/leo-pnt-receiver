# Problem Statement — Cognitive Opportunistic LEO-PNT Receiver System

**Project:** Second-year B.E. (ECE) project, Bannari Amman Institute of
Technology (BIT), Sathyamangalam, Tamil Nadu.
**Team:** Team 404 — Ponmudi M R (22EC004), Dinesh, Pratiksha.
**Category:** Defence innovation (iDEX / DRDO theme).

---

## 1. The Operational Problem

Modern defence platforms — UAVs, missiles, ground vehicles, dismounted
soldiers — depend heavily on GNSS (GPS, GLONASS, Galileo, NavIC) for
Position, Navigation and Timing (PNT). GNSS signals arrive at the surface
at roughly **−130 dBm**, far below the thermal noise floor, which makes
them trivially easy to **jam** (broadband noise) or **spoof** (counterfeit
signals). In a contested environment, GNSS denial is now an assumed
condition, not an edge case.

When GNSS is denied, platforms fall back to **inertial navigation (INS)**,
which drifts without bound — a tactical-grade IMU can accumulate hundreds of
metres of error within minutes. There is an operational need for an
**independent, hard-to-deny absolute-position source** to bound that drift.

---

## 2. The Opportunity: Signals of Opportunity (SoOp) from LEO

Low Earth Orbit (LEO) is now densely populated by communication and weather
constellations (Orbcomm, Iridium, Starlink, OneWeb, NOAA, Globalstar).
These satellites:

- transmit at **much higher power / lower path loss** than GNSS MEO
  satellites (LEO altitude ~500–1500 km vs ~20 000 km), so their signals
  are **orders of magnitude stronger** at the receiver and far harder to
  jam over a wide area;
- move **fast** across the sky (~7.5 km/s ground-relative), producing large,
  rapidly-changing **Doppler shifts**;
- are **not designed for navigation**, so their waveforms carry no ranging
  code — but their **Doppler signature is fully determined by orbital
  geometry**, which is publicly known via TLEs.

**Signals of Opportunity (SoOp) positioning** exploits exactly this: by
measuring the Doppler shift of a LEO downlink over a pass and comparing it
to the predicted range-rate from the satellite's orbit, the receiver's
position can be estimated — **without GPS and without cooperation from the
satellite operator.**

---

## 3. Why "Cognitive" and "Opportunistic"

- **Opportunistic** — the system uses whatever LEO emitters happen to be
  overhead, across multiple bands (VHF Orbcomm/NOAA at 137 MHz, L-band
  Iridium at 1.6 GHz), rather than a dedicated navigation signal.
- **Cognitive** — the receiver must *autonomously sense* the spectrum,
  *classify* what it is hearing (useful SoOp vs noise vs terrestrial
  interference), and *schedule* its limited tuner to the most informative
  emitter. This is where the ML signal classifier (`signal_classifier.py`)
  and the pass scheduler (`orbit_predictor.py`) come in.

---

## 4. System Concept

```
   GNSS DENIED
        │
        ▼
  ┌─────────────────────────────────────────────────────────┐
  │  Cognitive Opportunistic LEO-PNT Receiver                │
  │                                                          │
  │  RTL-SDR ─▶ Spectrum sense ─▶ ML classify ─▶ Schedule    │
  │                                   │                      │
  │                                   ▼                      │
  │              Doppler track ─▶ Range-rate ─▶ LSQ position │
  │                                                  │       │
  │   IMU ───────────────────────────────────▶ EKF fusion   │
  │                                                  │       │
  │                                                  ▼       │
  │                                         Position / Time  │
  └─────────────────────────────────────────────────────────┘
```

---

## 5. Project Scope (prototype)

**In scope (this prototype):**
- Receive Orbcomm / NOAA VHF downlinks with RTL-SDR V4.
- Extract the Doppler curve from recorded / live IQ.
- Predict passes and range-rate from TLEs (SGP4).
- Solve for position by least-squares on Doppler residuals.
- Fuse sparse fixes with IMU dead-reckoning via an EKF.
- Lightweight ML classifier to discriminate emitters.

**Out of scope (future work):**
- L-band Iridium / Starlink (needs L-band front end + higher BW).
- Carrier-phase / precise timing recovery.
- Real-time embedded (Raspberry Pi) deployment — TFLite export prepares for it.
- Anti-spoofing of the SoOp signals themselves.

---

## 6. Success Criteria

| # | Criterion | Target |
|---|-----------|--------|
| 1 | Receive & confirm Orbcomm Doppler S-curve | ✅ achieved |
| 2 | Extract range-rate from IQ within ±200 Hz | curve tracker built |
| 3 | Position fix from multi-pass Doppler | solver built; field test pending |
| 4 | Bound IMU drift with sparse fixes | EKF demo shows drift reduction |
| 5 | Classify Orbcomm vs NOAA vs noise | CNN built; needs labelled captures |

---

## 7. Defence Relevance

A working SoOp-PNT receiver provides a **GNSS-independent absolute position
update** that is:
- **hard to jam** (strong LEO signals, many emitters, multiple bands),
- **hard to spoof** (attacker must fake correct Doppler geometry for known
  orbits),
- **low cost** (commodity SDR front end),
- **passive** (receive-only, no emissions to detect).

This directly addresses the iDEX/DRDO interest in **assured PNT in
GPS-denied / contested environments.**
