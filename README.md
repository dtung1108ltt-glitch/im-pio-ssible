# im-pio-ssible — OpenPandora CTF

![Category](https://img.shields.io/badge/Category-Reverse%20Engineering-blue)
![Difficulty](https://img.shields.io/badge/Difficulty-Hard-red)
![Points](https://img.shields.io/badge/Points-500-yellow)
![Platform](https://img.shields.io/badge/Platform-RP2040%20PIO-orange)

## Challenge Information

| Field | Details |
|---|---|
| CTF | OpenPandora CTF |
| Challenge | im-pio-ssible |
| Category | Reverse Engineering |
| Difficulty | Hard |
| Points | 500 |
| Author | Team 672 |

## Overview

The challenge requires implementing three custom RP2040 PIO receiver programs using raw PIO machine instructions encoded as JSON.

Each level provides a transmitter that sends eight secret values through GPIO signals and FIFO operations. The objective is to reverse-engineer the transmitter behavior, construct a cycle-accurate receiver, and recover all eight values in the correct order.

The challenge consists of three increasingly difficult levels, each introducing a different reverse-engineering technique.

## Solution Overview

### Level 1 — Synchronous 16-bit Serial Protocol

The first transmitter sends each 16-bit value through GPIO 10, synchronized by a clock signal on GPIO 11.

**Key observations:**
- GPIO 11 produces exactly 16 falling edges per transmitted value.
- GPIO 10 holds the corresponding data bit stable during each falling edge.
- The transmitter sends bits least-significant-bit first.

**Approach:**

Build a PIO receiver that waits for each rising edge and subsequent falling edge on GPIO 11, samples GPIO 10, and shifts the captured bits into the ISR.

After collecting 16 bits, the receiver aligns the value and pushes it into the RX FIFO.

### Level 2 — GPIO Handshake & Timing Side-Channel

The second transmitter processes eight values as four pairs.

For each pair, it:
- Pushes the complemented first input (`~a`) into the FIFO.
- Calculates and pushes the sum (`a + b`).
- Uses a loop whose execution time depends on the second input (`b`).
- Signals completion through GPIO 10 and waits for the receiver's acknowledgment.

**Key insight:**

The loop takes exactly two cycles per iteration. By synchronizing a receiver-side counter with the GPIO 10 handshake, the number of iterations can be recovered with a 1:1 timing relationship.

**Approach:**

Use `jmp pin` and `jmp x--` to measure the transmitter's execution time. Read the FIFO values, discard the intermediate `~a` value, and reconstruct each pair as:

- `a + b` — retrieved from the FIFO.
- `b` — recovered through the timing side-channel.

Finally, pull GPIO 10 low to acknowledge the transmitter and continue to the next pair.

### Level 3 — FIFO Arrival-Time Side-Channel

The final level hides the two least significant bits of each 32-bit value.

The transmitter:
- Outputs the complete value through GPIO pins.
- Uses the lowest two bits to control a variable-delay loop.
- Clears those bits before pushing the remaining value into the FIFO.

Consequently, the receiver obtains `V & ~3`, while the missing information is encoded in the FIFO arrival time.

**Key insights:**
- The hidden two-bit value determines timing intervals of 6, 12, 18, or 24 cycles.
- `pull noblock` allows the receiver to poll the FIFO without blocking.
- A counter-based sentinel distinguishes an empty FIFO from valid incoming data.
- Polling every six cycles enables recovery of the hidden two-bit value.
- Initial phase alignment and a 24-cycle interval between consecutive polling sequences help tolerate timing variations and prevent phase drift.

**Approach:**

Recover the two missing bits from the timing side-channel, then combine them with the remaining 30 bits using PIO shift operations to reconstruct the original 32-bit value.

## Technical Concepts

This challenge involves several low-level concepts:

- RP2040 Programmable I/O (PIO) instruction encoding.
- Little-endian instruction representation.
- GPIO signal analysis and edge detection.
- Cycle-accurate execution and timing synchronization.
- PIO ISR, OSR, X/Y registers, and FIFO operations.
- Non-blocking FIFO polling.
- Timing side-channel analysis.
- Custom PIO instruction encoders in Python.

## Repository Contents

- `writeup-im-pio-ssible.md` — Detailed technical analysis, PIO receiver implementations, and the complete Python solution script.
- `scratch/` — Experimental scripts and intermediate testing utilities used during reverse engineering.

## Result

<details>
<summary>Click to reveal the flag</summary>

```text
HVM{2c4f16405d3049d51387e72a}
```

</details>

All three levels were successfully solved using custom PIO receiver programs.

---

**Author:** Team 672  
**Challenge:** im-pio-ssible — OpenPandora CTF
