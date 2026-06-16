# 🛰️ Cognitive Opportunistic LEO-PNT Receiver System

**GPS down? No problem.** This project builds a GPS-independent Positioning, Navigation and Timing (PNT) receiver that hijacks signals never meant for navigation — Signals of Opportunity (SoOp) from Low Earth Orbit satellites — and turns them into a working position fix.

> Built by **Team 404**, Bannari Amman Institute of Technology (BIT Sathy)

---

## 🚀 The Idea

GPS is precise, but it's also fragile — jammed or spoofed and you're blind. Meanwhile, the sky is full of LEO satellites (Orbcomm, Starlink, Iridium, etc.) constantly broadcasting signals for completely unrelated purposes. This receiver listens in, extracts Doppler shifts from those signals, cross-references predicted orbits, and fuses it all with inertial sensor data to estimate position — **without a single GPS signal**.

## 🧠 How It Works

| Stage | What it does |
|---|---|
| 📡 RF Capture | RTL-SDR Blog V4 listens for LEO satellite transmissions |
| 🛰️ Orbit Prediction | TLE data predicts where each satellite *should* be |
| 〜 Doppler Processing | Measures frequency shift to infer relative motion |
| 🤖 ML Signal Classification | Identifies which satellite/constellation is transmitting |
| 🎯 Sensor Fusion | Extended Kalman Filter blends Doppler + IMU data into a position estimate |

## 🎯 Objectives

- ✅ Operate in GPS-denied environments
- ✅ Detect and classify LEO satellite signals
- ✅ Estimate position using Doppler measurements
- ✅ Fuse inertial and RF measurements
- ✅ Build a low-cost, indigenous prototype

## 🔧 Hardware Status

| Component | Status |
|---|---|
| RTL-SDR Blog V4 | ✅ In hand |
| Laptop (test platform) | ✅ Running |
| Raspberry Pi 5 | 🔜 Planned |
| IMU Sensor | 🔜 Planned |
| Orbcomm Signal Reception | 🚧 In progress |

## 📁 Repository Structure

```
├── docs/            → Documentation
├── images/          → Screenshots and diagrams
├── src/             → Source code
│   ├── doppler_processing/
│   ├── orbit_prediction/
│   ├── imu_fusion/
│   └── ml_classifier/
├── hardware/         → BOM and hardware files
│   └── antenna_designs/
└── data/             → Satellite recordings and TLE files
    ├── tle/
    └── recordings/
```

## 👨‍🚀 Author

**Ponmudi M.R.**
Team 404 · BIT Sathy
