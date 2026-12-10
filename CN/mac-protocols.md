# MAC Protocols (CSMA/CD, CSMA/CA)

Brief: Medium Access Control (MAC) protocols decide who may transmit when several stations share one channel. They fall into three families: random access (ALOHA, CSMA, CSMA/CD for classic Ethernet, CSMA/CA for Wi-Fi), controlled access (polling, token passing) and channelization (FDMA, TDMA, CDMA). Switched full-duplex Ethernet has made CSMA/CD obsolete, but Wi-Fi still contends for the air with CSMA/CA.

## Detailed Theory

### Where MAC Fits
- The data link layer is split into **LLC** (logical link control: multiplexing, optional flow/error control) and **MAC** (framing, addressing, and channel access).
- Needed only on **shared (broadcast) media**: a coax bus, a hub, or radio. A point-to-point full-duplex link has no contention.

| Family | How it works | Examples |
|--------|--------------|----------|
| Random access | Stations contend; collisions are possible and resolved by retrying | ALOHA, CSMA, CSMA/CD, CSMA/CA |
| Controlled access | Stations take turns; no collisions | Reservation, polling, token passing |
| Channelization | Channel divided by frequency, time or code | FDMA, TDMA, CDMA, OFDMA |

### Pure ALOHA
- Transmit whenever there is a frame. If no ACK arrives, wait a random time and resend.
- **Vulnerable period = 2T** (T = frame time): a frame started at t0 collides with any frame started in (t0 - T, t0 + T).
- With offered load G (attempts per frame time, Poisson arrivals), P(no other attempt in 2T) = e^(-2G), so throughput **S = G e^(-2G)**.
- dS/dG = e^(-2G)(1 - 2G) = 0 gives G = 0.5, so **S_max = 1/(2e) = 18.4%**.

### Slotted ALOHA
- Time is divided into slots of length T; frames may start only at a slot boundary.
- **Vulnerable period = T**, so **S = G e^(-G)**, maximum at G = 1: **S_max = 1/e = 36.8%**, double pure ALOHA.
- Example: 200-bit frames on a 200 kbps channel give T = 1 ms (1000 frames/s capacity). Pure ALOHA peaks at about 184 frames/s; slotted ALOHA at about 368 frames/s.
- Still used where stations cannot sense each other well: cellular random-access channels (for example, GSM RACH) and RFID tag anti-collision (framed slotted ALOHA variants).

### CSMA (Carrier Sense Multiple Access)
"Listen before talk": sense the medium and transmit only if it seems idle. Collisions still happen because a signal needs propagation time Tp to reach other stations (**vulnerable period = Tp**).

| Variant | Medium idle | Medium busy | Trade-off |
|---------|-------------|-------------|-----------|
| 1-persistent | Send immediately | Keep sensing; send the instant it goes idle | Low delay, but all waiting stations fire together and collide |
| Non-persistent | Send immediately | Wait a random time, then sense again | Fewer collisions, more idle time and delay |
| p-persistent (slotted) | Send with probability p; otherwise defer one slot and repeat | Wait until idle, then apply the same rule | Tunable balance between the two |

Classic Ethernet is 1-persistent CSMA/CD.

### CSMA/CD (Collision Detection): Classic Ethernet
Used on shared half-duplex Ethernet (coax bus, hubs).
1. Sense carrier; wait while busy (1-persistent), then also wait the interframe gap (96 bit times).
2. Transmit **while listening**. Wired transceivers can compare what is on the wire with what they sent.
3. On a collision: stop, send a **32-bit jam signal** so every station notices, then back off.
4. **Binary exponential backoff**: after the n-th collision of a frame, pick K uniformly from {0, 1, ..., 2^min(n,10) - 1} and wait K slot times (1 slot = 512 bit times = 51.2 us at 10 Mbps). Give up after **16 attempts**.

```
Collision #   K chosen from       Chance two colliding stations pick the same K
1             {0,1}               1/2
2             {0..3}              1/4
3             {0..7}              1/8
10-15         {0..1023}           (range stops growing at 10)
16            -> abort, report error to upper layer
```
Exponential growth adapts to load: with few stations, waits are short; under heavy contention, the range quickly spreads stations out.

#### Minimum Frame Size
The sender must still be transmitting when news of a collision at the far end returns, otherwise it would believe the frame succeeded.
```
Requirement: Tt >= 2 x Tp(max)  ->  L_min = 2 x Tp x R

Worst case: A starts; just before A's first bit reaches B (time Tp), B starts.
B's signal needs another ~Tp to travel back to A -> A must still be sending at 2Tp.

Classic 10 Mbps Ethernet: slot time = 512 bit times = 51.2 us
  -> minimum frame = 512 bits = 64 bytes (14 header + 46 payload + 4 FCS;
     shorter payloads are padded; preamble/SFD not counted)
  -> this bounds the collision-domain diameter (about 2.5 km for 10BASE5,
     including repeater delays)

Example: 100 Mbps, 1 km cable, signal speed 2 x 10^8 m/s
  Tp = 1000 / (2 x 10^8) = 5 us -> L_min = 2 x 5 us x 10^8 b/s = 1000 bits = 125 bytes
```
- Fast Ethernet kept the 64-byte minimum by shrinking the collision domain (about 10x smaller, to roughly 200 m).
- Half-duplex Gigabit Ethernet stretched the slot to 512 bytes using **carrier extension**. It was rarely deployed.
- A **late collision** (detected after the first 64 bytes) signals a cable that is too long or a **duplex mismatch**. The NIC typically does not retry it.

### Why CSMA/CD Is Obsolete
- **Switches** give every port its own collision domain (microsegmentation), so stations no longer share a wire.
- **Full duplex**: separate transmit and receive pairs (or fibers), so sending and receiving never collide. Carrier sense and collision detection are switched off.
- 10 Gigabit Ethernet and faster are **full-duplex only**. CSMA/CD remains in the standard only for legacy half-duplex modes.
- The 64-byte minimum frame survives for backward compatibility.
- Common failure today: **duplex mismatch** (one side full, the other half), which shows up as late collisions and FCS errors and very poor throughput.

### CSMA/CA (Collision Avoidance): Wi-Fi (802.11 DCF)
**Why not CD on wireless?** A radio cannot hear a weak incoming signal while its own transmission overwhelms its receiver, and most radios are half-duplex. Collisions also happen at the *receiver*, which the sender may not be able to hear (hidden nodes). So Wi-Fi tries to **avoid** collisions and confirms success with **ACKs**.

**Carrier sensing is two-fold**:
- **Physical**: Clear Channel Assessment (CCA) detects energy or Wi-Fi preambles.
- **Virtual**: the **NAV** (Network Allocation Vector) timer. Most 802.11 frames carry a Duration field. Stations that overhear it set their NAV and treat the medium as busy until it expires, even if they sense silence.

**Interframe spaces** (shorter = higher priority):
| IFS | Used for | Relation |
|-----|----------|----------|
| SIFS | ACK, CTS, next fragment: replies that must not be interrupted | Shortest |
| PIFS | Point coordination (PCF, rarely implemented) | SIFS + 1 slot |
| DIFS | Starting a new transmission under DCF | SIFS + 2 slots |
| EIFS | After receiving a corrupted frame | Longest |

Examples: 802.11b SIFS 10 us, slot 20 us, DIFS 50 us. 802.11a (5 GHz OFDM) SIFS 16 us, slot 9 us, DIFS 34 us. Because SIFS < DIFS, a receiver's ACK always wins the medium before any new sender can start.

**DCF procedure**:
```
Frame ready
  -> medium idle for DIFS?  yes -> transmit
                            no  -> wait until idle for DIFS, then pick
                                   backoff = random(0..CW) slots
  -> count backoff down only while idle (freeze when busy, resume after DIFS)
  -> at 0: transmit
  -> wait for ACK (receiver replies after SIFS)
       ACK received -> success, CW reset to CWmin
       no ACK       -> assume collision/loss, CW roughly doubles (up to CWmax),
                       retry; after the retry limit, drop the frame
```
Broadcast and multicast frames are **not ACKed**, so they are never retransmitted at L2.

**RTS/CTS** (optional, typically used for frames above an "RTS threshold"):
```
A (sender)              B (AP / receiver)          C (hidden from A, hears B)
  | DIFS + backoff        |                           |
  |---- RTS (duration) -->|                           |  C cannot hear RTS
  |                       | SIFS                      |
  |<--- CTS (duration) ---|---- CTS (duration) ------>|  C sets NAV, stays silent
  | SIFS                  |                           |
  |---- DATA ------------>|                           |  NAV counting down
  |                       | SIFS                      |
  |<--- ACK --------------|                           |
  |                       |                           |  NAV expires -> C may contend
```
RTS/CTS frames are short, so a collision between RTSs wastes little airtime. The cost is extra overhead per frame, which is why it is used only for large frames or when hidden nodes are a problem.

Modern Wi-Fi adds QoS (802.11e/WMM: per-traffic-class AIFS and CW values instead of one DIFS). Wi-Fi 6 (802.11ax) adds AP-scheduled **OFDMA**, which moves part of the access from contention toward controlled access.

### Hidden and Exposed Node Problems
```
Hidden node:                             Exposed node:

  A ))))  B  ((((  C                     A <---- B     C ----> D
  A and C both reach B,                  B and C hear each other;
  but not each other                     A is out of C's range, D out of B's

  A and C both sense idle, both send     B is sending to A. C senses B and defers,
  -> frames collide at B                 although C -> D would not disturb A
                                         -> capacity wasted
Fix: RTS/CTS (C hears B's CTS)           RTS/CTS does not really fix it: C could
                                         not hear D's CTS/ACK over B's signal
```

### Controlled Access
- **Reservation**: stations claim slots in a reservation phase before data slots.
- **Polling**: a primary station asks each secondary in turn whether it has data. No collisions and bounded delay, but polling overhead and a single point of failure. Classic Bluetooth works this way (the central polls peripherals).
- **Token passing**: a special token frame circulates, and only the holder may transmit (Token Ring, FDDI, Token Bus). Access delay is **deterministic and bounded** and the link stays efficient at high load. The costs are token management (lost or duplicated tokens need a monitor station) and latency even at light load.

### Channelization
| Method | Divides by | Examples |
|--------|-----------|----------|
| FDMA | Frequency bands, one per user | FM radio, 1G analog cellular |
| TDMA | Time slots on a shared frequency | GSM (TDMA within FDMA carriers) |
| CDMA | Orthogonal codes; all users share time and frequency | 3G (CDMA2000, W-CDMA) |
| OFDMA | Groups of subcarriers per user | LTE downlink, Wi-Fi 6 |

CDMA example with orthogonal chip codes A = [+1 +1 +1 +1] and B = [+1 -1 +1 -1]:
```
A sends bit 1 (+1 x A) = [+1 +1 +1 +1]
B sends bit 0 (-1 x B) = [-1 +1 -1 +1]
Channel sum            = [ 0 +2  0 +2]
Decode A: (sum . A)/4 = (0+2+0+2)/4 = +1 -> bit 1
Decode B: (sum . B)/4 = (0-2+0-2)/4 = -1 -> bit 0
```

## Comparison of Random Access Protocols
| Protocol | Senses first? | Collision handling | Max throughput | Used in |
|----------|---------------|--------------------|----------------|---------|
| Pure ALOHA | No | Missing ACK, random retry | 18.4% | ALOHAnet (historic) |
| Slotted ALOHA | No (slot-synchronized) | Missing ACK, random retry | 36.8% | Cellular random access, RFID |
| CSMA | Yes | Wasted until frame ends | Higher; depends on Tp/Tt | Basis for the next two |
| CSMA/CD | Yes | Detect while sending, jam, back off | High on short, wired segments | Legacy half-duplex Ethernet |
| CSMA/CA | Yes (physical + NAV) | Avoid with backoff; detect via missing ACK | Lower (IFS, ACK, backoff overhead) | Wi-Fi |

## Practical Examples
- **Wi-Fi retries**: each unicast frame gets an ACK. A missing ACK is treated as a collision or loss, so the station doubles its contention window and retries. High retry counts point to interference, hidden nodes or weak signal.
- **Ethernet duplex check**: verify both ends negotiated full duplex. A nonzero collision counter on a modern switched link indicates a misconfiguration.

```bash
ethtool eth0                    # Linux: Speed and Duplex (expect "Duplex: Full")
ip -s link show dev eth0        # Linux: TX line includes "collsns"
netstat -i                      # macOS: per-interface Coll column
iw dev wlan0 station dump       # Linux Wi-Fi: "tx retries" and "tx failed" per station
```

## Interview Questions

1. **Q: Why is CSMA/CD obsolete?**
   **A:** Modern Ethernet is switched and full duplex. Each port is its own collision domain, and separate transmit/receive paths mean collisions cannot occur, so collision detection is disabled. 10 GbE and faster do not support half duplex at all.

2. **Q: Why does Wi-Fi use CSMA/CA instead of CSMA/CD?**
   **A:** A radio cannot detect a collision while transmitting because its own signal drowns out the incoming one. The collision may also happen at the receiver, out of the sender's hearing (hidden node). So Wi-Fi avoids collisions with DIFS/backoff/NAV and infers failures from missing ACKs.

3. **Q: What is the hidden node problem and how does RTS/CTS help?**
   **A:** Two stations can each reach the AP but not each other, so both sense an idle channel and their frames collide at the AP. With RTS/CTS the AP's CTS, which every station near the AP hears, carries a duration that makes hidden stations set their NAV and stay silent.

4. **Q: What is the exposed node problem?**
   **A:** A station needlessly defers because it hears a nearby transmitter, even though its own transmission to a different receiver would not interfere. The result is wasted capacity. RTS/CTS does not solve it in 802.11, because the exposed station could not hear its receiver's replies over the ongoing transmission.

5. **Q: What is the NAV?**
   **A:** The Network Allocation Vector is a virtual carrier-sense timer. 802.11 frames (including RTS and CTS) carry a Duration field, and stations overhearing it treat the medium as busy until that time expires, even if they sense no energy.

6. **Q: Why is the minimum Ethernet frame 64 bytes?**
   **A:** In CSMA/CD the sender must still be transmitting when a collision at the farthest point propagates back, so transmission time must be at least the round-trip propagation time. On 10 Mbps Ethernet that slot time is 512 bit times = 64 bytes, which bounds the network diameter. Shorter frames are padded.

7. **Q: How does binary exponential backoff work, and why exponential?**
   **A:** After the n-th collision a station waits K slot times, with K random in [0, 2^min(n,10) - 1], and gives up after 16 attempts. Doubling the range halves the chance of colliding again each time, so it adapts quickly to an unknown number of contenders without wasting time when there are few.

8. **Q: What are the maximum throughputs of Pure and Slotted ALOHA, and why does slotting double it?**
   **A:** Pure ALOHA: S = G e^(-2G), maximum 1/(2e), about 18.4% at G = 0.5. Slotted ALOHA: S = G e^(-G), maximum 1/e, about 36.8% at G = 1. Slots shrink the vulnerable period from 2T to T, because frames can only overlap completely, never partially.

9. **Q: Compare 1-persistent, non-persistent and p-persistent CSMA.**
   **A:** 1-persistent transmits as soon as the channel goes idle: lowest delay, but waiting stations collide. Non-persistent waits a random time before re-sensing: fewer collisions, more idle time. p-persistent transmits with probability p in each idle slot, trading between the two.

10. **Q: Why does an ACK wait only SIFS while a new transmission waits DIFS?**
    **A:** SIFS is shorter than DIFS, so the receiver's ACK (or CTS) always seizes the medium before any other station's DIFS expires. That keeps the frame exchange atomic and gives replies priority over new frames.

11. **Q: When would token passing be preferred over CSMA?**
    **A:** When bounded, predictable access delay matters (industrial and real-time networks) or under sustained heavy load, where token passing stays efficient while contention protocols waste capacity on collisions. The costs are token-management complexity and latency even when the network is idle.

12. **Q: What is a late collision and what usually causes it?**
    **A:** A collision detected after the first 64 bytes of a frame have been sent, which should be impossible on a correctly built half-duplex segment. It usually indicates a duplex mismatch or a cable/collision domain exceeding the length limits.

## Related Topics
- [Hub vs Switch vs Router](./hub-switch-router.md) - collision domains vs broadcast domains
- [Network Topologies](./network-topologies.md) - bus, ring and star layouts behind these protocols
- [Error Detection Methods](./error-detection.md) - FCS checks that decide whether an ACK is sent
- [Flow Control Mechanisms](./flow-control.md) - ARQ ideas that Wi-Fi retries build on
- [Transmission Media](./transmission-media.md) - shared radio vs dedicated full-duplex cables
