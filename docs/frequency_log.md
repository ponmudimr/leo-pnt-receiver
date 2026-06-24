# Frequency Log — RTL-SDR V4 Field Observations

**Station:** Coimbatore region, Tamil Nadu, India (near Sulur AFB)
**Approx. coordinates:** 11.0205° N, 77.2257° E, ~420 m AMSL
**Receiver:** RTL-SDR Blog V4 (R828D tuner), stub antenna (V-dipole upgrade pending)
**Software:** SDRSharp (Windows), SatDump v1.2.2, Fldigi 4.2.11, JAERO v1.0.4.13
**Logged by:** Team 404 — Ponmudi M R (22EC004), Dinesh, Pratiksha

> All frequencies confirmed by direct reception. Times are local (IST, UTC+5:30)
> unless noted. This log seeds the `signal_classifier.py` label set and the
> target list for `orbit_predictor.py` pass scheduling.

---

## 1. LEO Satellite Signals of Opportunity (primary targets)

| Frequency (MHz) | Source | Type / Modulation | Status | Notes |
|-----------------|--------|-------------------|--------|-------|
| 137.912 | Orbcomm FM109 | STX SDPSK data bursts | ✅ Confirmed | Clear data bursts; primary Doppler target |
| 137.279 | Orbcomm (downlink) | Carrier / beeps | ✅ Confirmed | Strong carrier, good for Doppler zero-crossing |
| 137.620 | NOAA 15 | APT, 2400 Hz AM subcarrier | ⚠️ Partial | 58 MB WAV recorded; partial APT image; pass too low |

**Observations**
- Orbcomm downlinks (137.0–137.8 MHz) show the textbook S-shaped Doppler
  sweep across a pass — ideal for the instantaneous-Doppler solver.
- NOAA APT needs a better antenna; stub antenna SNR insufficient for full
  image. V-dipole (cut for 137 MHz) is the next hardware step.
- Iridium (1616–1626 MHz) **not yet attempted** — needs L-band antenna and
  higher sample rate; on roadmap.

---

## 2. Aeronautical / Navigation Beacons

| Frequency (MHz) | Source | Type | Status | Notes |
|-----------------|--------|------|--------|-------|
| 115.200 | Coimbatore VOR (CBE) | VOR AM | ✅ Confirmed | Ident "CBE" in Morse on subcarrier |
| 128.300 | Sulur approach control | AM voice | ✅ Confirmed | Live ATC voice |
| 228.796 | TACAN beacon | Morse ident | ✅ Confirmed | Decoded via Fldigi (military nav) |

---

## 3. Military / Government Band (UHF)

| Frequency (MHz) | Source | Type | Status | Notes |
|-----------------|--------|------|--------|-------|
| 253.760 | MilSat band | Downlink carrier | ✅ Observed | SATCOM band |
| 262.077 | MilSat band | Downlink carrier | ✅ Observed | SATCOM band |
| 274.558 | MilSat band | Downlink carrier | ✅ Observed | SATCOM band |
| 313.630 | IAF aircraft | IFF / datalink burst | ✅ Observed | Intermittent bursts |
| 332.799 | IAF aircraft | IFF / datalink burst | ✅ Observed | Intermittent bursts |
| 345.700 | IAF aircraft | IFF / datalink burst | ✅ Observed | Intermittent bursts |

> These are logged for spectral situational awareness only. They are not
> decoded or recorded beyond presence/frequency. Listed to document the RF
> environment the cognitive scheduler must coexist with.

---

## 4. Terrestrial / Amateur / Utility

| Frequency (MHz) | Source | Type | Status | Notes |
|-----------------|--------|------|--------|-------|
| 12.095 | Shortwave broadcast | AM | ✅ Confirmed | HF propagation reference |
| 28.800 | 10 m amateur band | SSB/CW | ✅ Confirmed | Sporadic-E openings |
| 145.599 | Indian ham beacon | FM / CW | ⚠️ Partial | VU callsign partially decoded |
| 160.500 | Indian Railways | NFM voice | ✅ Confirmed | VHF railway comms |
| 222.849 | Meteor scatter | Ping reflections | ✅ Observed | Brief pings |
| 446.400 | PMR446 | NFM voice | ✅ Confirmed | Consumer walkie-talkie |

---

## 5. Doppler-Measurement Candidate Ranking

For the LEO-PNT prototype, candidates are ranked by suitability for
range-rate extraction (clean carrier, predictable orbit, good SNR):

1. **Orbcomm 137.279 MHz** — strong carrier, clean Doppler S-curve. *Primary.*
2. **Orbcomm 137.912 MHz (FM109)** — data bursts; track burst carrier.
3. **NOAA 15 137.620 MHz** — usable once antenna upgraded.
4. **Iridium L-band** — future; needs L-band front end.

---

## 6. Reception Conditions Log

| Date | Sky | Antenna | Best LEO SNR | Notes |
|------|-----|---------|--------------|-------|
| (fill) | clear | stub | ~12 dB (Orbcomm) | baseline before V-dipole |
| (fill) | clear | V-dipole | (TBD) | post-upgrade target ≥20 dB |

---

### Methodology notes
- IQ baseband recordings stored as `.wav` (SDR#) or `.raw` (rtl_sdr),
  excluded from git via `.gitignore`; only metadata is committed.
- Frequencies verified against published allocations and confirmed by
  ident / Doppler behaviour, not assumed.
- Pass timing cross-checked against `orbit_predictor.predict_passes()`
  using fresh TLEs from CelesTrak.
