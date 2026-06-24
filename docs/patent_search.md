# Patent & Prior-Art Search — LEO SoOp Positioning

Compiled by Team 404 to establish the novelty boundary for the Cognitive
Opportunistic LEO-PNT Receiver and to ensure the prototype does not
infringe known IP. This is a **student literature/IP review**, not a legal
freedom-to-operate opinion.

---

## 1. Search scope & keywords

Databases: Google Patents, Espacenet, USPTO, Indian Patent Office (IPO)
public search.

Keyword clusters:
- `LEO`, `signals of opportunity`, `SoOp`, `opportunistic navigation`
- `Doppler positioning`, `Doppler-only navigation`, `range-rate positioning`
- `GPS-denied`, `GNSS-denied`, `alternative PNT`, `assured PNT`
- `Orbcomm`, `Iridium`, `Starlink navigation`
- `software defined radio navigation`

---

## 2. Key prior art (academic)

| Ref | Authors / Group | Contribution | Relation to our work |
|-----|-----------------|--------------|----------------------|
| A1 | Z. Kassas et al. (UC Irvine / ASPIN Lab) | Foundational LEO SoOp navigation; Doppler tracking of Orbcomm, Starlink, Iridium | We follow the same Doppler-positioning principle; our novelty is the low-cost RTL-SDR + cognitive scheduler integration |
| A2 | Kassas, Morales, Khalife | "New-age SoOp" — carrier-phase & Doppler from Starlink | We are Doppler-only, VHF, far lower cost |
| A3 | Reid et al. (Stanford / Xona) | Broadband LEO PNT feasibility | Dedicated-signal approach; contrast to our opportunistic VHF approach |
| A4 | Various (ION GNSS+ proceedings) | Doppler-based instantaneous positioning algorithms | Basis for our least-squares range-rate solver |

> Takeaway: LEO Doppler SoOp positioning is an **active, published research
> field**. The core physics is not novel. Novelty for a student prototype
> lies in **system integration, cost, and the cognitive sensing layer**, not
> in claiming the underlying method.

---

## 3. Patent landscape (representative)

| Area | Representative filings | Notes |
|------|------------------------|-------|
| LEO broadband PNT | Assignees building dedicated LEO-PNT payloads | Cover *dedicated* navigation signals, not opportunistic reception of comms downlinks |
| Doppler positioning methods | Multiple older filings on Doppler/Transit-style positioning | Transit (1960s) is the historical ancestor; long expired, establishes prior art |
| SDR-based receivers | Broad SDR architecture patents | Architecture-level; our use is a commodity RTL-SDR, off-the-shelf |

**Observations**
- The historical **Transit / NNSS** system (1960s, US Navy) already used
  satellite Doppler for positioning — this is foundational prior art that
  predates and anticipates the basic Doppler-positioning claim, now public
  domain.
- Modern patents tend to cover **dedicated LEO-PNT signal designs** (a new
  navigation waveform), which is **different** from passively exploiting an
  existing comms downlink.

---

## 4. Our differentiators (for the innovation challenge)

1. **Ultra-low-cost commodity front end** — RTL-SDR Blog V4 (~₹3000) vs
   dedicated multi-thousand-dollar receivers.
2. **Cognitive sensing layer** — on-device ML (`signal_classifier.py`)
   that autonomously selects which opportunistic emitter to exploit.
3. **VHF Orbcomm/NOAA focus** — strong, easily-received signals suitable
   for field demonstration in India.
4. **IMU + sparse-Doppler EKF fusion** tuned for the *intermittent* nature
   of LEO passes.
5. **Reproducible open student build** documented end-to-end.

---

## 5. Conclusion

- The **method** (LEO Doppler SoOp positioning) is established prior art and
  is **not patentable by us** — and need not be; we are building a prototype,
  not claiming the method.
- Our **contribution and any potential IP** would be in the **specific
  cognitive-scheduling + low-cost integration**, which should be checked by a
  patent professional before any filing.
- No evidence found that our intended prototype infringes a specific active
  patent, given we use a commodity SDR and publicly-known TLEs to receive
  existing licensed downlinks passively. **A formal FTO review is
  recommended before any commercialisation.**

---

*Disclaimer: prepared by undergraduate students for academic purposes; not
legal advice.*
