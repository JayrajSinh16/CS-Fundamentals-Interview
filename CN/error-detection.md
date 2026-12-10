# Error Detection Methods

Brief: Noise, interference and faulty hardware flip bits in transit, so senders add redundant bits that let the receiver detect (and sometimes correct) corruption. The main schemes are parity, the Internet checksum, CRC and Hamming codes. Ethernet uses CRC-32 per hop, while IPv4, TCP and UDP use the 16-bit one's-complement Internet checksum.

## Detailed Theory

### Error Types and Core Ideas
- **Single-bit error**: one bit flipped. **Burst error**: a run of length L counted from the first to the last corrupted bit (bits in between may or may not be wrong). Bursts dominate on real links (impulse noise, fading).
- **Redundancy**: send k data bits plus r check bits computed from the data. Receiver recomputes and compares.
- **Hamming distance** d(x, y): number of bit positions where two codewords differ. The minimum distance d_min of a code sets its power:
  - Detect up to s errors: d_min >= s + 1
  - Correct up to t errors: d_min >= 2t + 1
- **Detection vs correction**: detection plus retransmission is **ARQ** (Automatic Repeat reQuest). Correcting at the receiver with no retransmission is **FEC** (Forward Error Correction), which needs more redundancy.

### Single Parity Bit
- Append 1 bit so the count of 1s is even (even parity) or odd (odd parity). d_min = 2.
- Example (even parity): data `1011001` has four 1s, so parity bit = 0 and the sent word is `10110010`.
- Detects **all odd numbers** of flipped bits; misses **every even number** (2, 4, ...). Cannot locate the error.
- Used in: UART serial links (optional), legacy parity memory.

### Two-Dimensional Parity
- Arrange data as a grid; add a parity bit per row, per column, and a corner bit.

```
Data bits         With row/column parity (even)
1 0 1             1 0 1 | 0
0 1 1             0 1 1 | 0
1 1 0             1 1 0 | 0
                  ------+--
                  0 0 0 | 0

Flip the middle bit -> row 2 and column 2 parity both fail
-> intersection locates the bit -> flip it back (corrects 1-bit errors)
```

- Detects all 1-, 2- and 3-bit errors; **corrects** any single-bit error.
- Misses 4-bit errors that form the corners of a rectangle (each affected row and column still has even parity).

### Internet Checksum (16-bit One's Complement)
- **Sender**: split data into 16-bit words, add with **end-around carry** (any carry out of bit 15 is added back to the low bits), then take the one's complement (invert all bits). Put the result in the checksum field.
- **Receiver**: add all words *including* the checksum the same way. Result `0xFFFF` means no error detected (equivalently, its complement is 0).

#### Worked Example: IPv4 Header Checksum
Header (20 bytes) with the checksum field set to `0000` while computing:
```
4500 0073 0000 4000 4011 0000 c0a8 0001 c0a8 00c7
                         ^^^^ checksum field

Sum of the 10 words      = 0x2479C   (overflows 16 bits: carry = 0x2)
Fold carry: 0x479C + 0x2 = 0x479E
One's complement         = ~0x479E = 0xB861   -> checksum

Receiver: same 10 words with 0xB861 in place of 0000
Sum = 0x2FFFD -> fold: 0xFFFD + 0x2 = 0xFFFF  -> valid
```

#### Properties
- Detects all single-bit errors and most multi-bit errors.
- Misses: reordered 16-bit words (addition is commutative), inserted or removed all-zero words, and compensating errors (for example, the same bit position flipping 0->1 in one word and 1->0 in another).
- Why used: cheap in software, byte-order independent, and easy to update incrementally when one field changes (routers patch it after decrementing TTL).
- Weaker than CRC, so it is a last-resort end-to-end check, not the main defense against line noise.

### CRC (Cyclic Redundancy Check)
Treat the bit string as a polynomial over GF(2) (coefficients 0/1, addition = subtraction = XOR, no carries). Both sides agree on a **generator** G(x) of degree r.

**Sender**:
1. Append r zero bits to the message M (multiply M(x) by x^r).
2. Divide by G using modulo-2 long division (XOR, no borrows).
3. The r-bit remainder R is the CRC. Send M followed by R; the result is exactly divisible by G.

**Receiver**: divide the whole received frame by G. Remainder 0 = accept; nonzero = error.

#### Worked Example: M = 110101, G = 1011 (x^3 + x + 1), r = 3
```
Dividend = 110101 000   (M followed by 3 zeros)

  110101000
  1011                  XOR under the leading 1
  ---------
  011001000
   1011
  ---------
  001111000
    1011
  ---------
  000100000
     1011
  ---------
  000001100
       1011
  ---------
  000000111             remainder R = 111

Transmit: 110101 111
Receiver: 110101111 / 1011 -> remainder 000 (accept)
Bit 3 flipped: 111101111 / 1011 -> remainder 101 (reject)
```

#### Why CRC Catches Burst Errors
Model corruption as an error polynomial E(x) added (XORed) to the frame. The receiver computes (T + E) mod G = E mod G, so an error goes **undetected only if G(x) divides E(x)**.
- **Bursts of length <= r**: E(x) = x^i * B(x), where B has degree <= r - 1 and a nonzero constant term. If G has a nonzero x^0 term, G shares no factor with x^i, so G would have to divide B. That is impossible because B is nonzero and has lower degree than G. So **every** burst of length <= r is caught.
- Burst of length exactly r + 1: undetected with probability 1/2^(r-1). Longer bursts: 1/2^r.
- All single-bit errors are caught if G has at least two terms. All odd-count errors are caught if (x + 1) is a factor of G.
- CRC-32 (Ethernet) therefore catches every burst up to 32 bits and lets through only about 1 in 2^31 to 2^32 of longer random bursts.
- Cheap in hardware: a shift register plus a few XOR gates, computed at line rate as bits stream through the NIC.

#### Checksum vs CRC
| Aspect | Internet checksum | CRC-32 |
|--------|-------------------|--------|
| Math | One's-complement addition | Polynomial division mod 2 |
| Check size | 16 bits | 32 bits |
| Burst detection | Weak; misses reordering and compensating errors | Guaranteed for bursts <= 32 bits |
| Best computed in | Software (a few adds per word) | Hardware (shift register) |
| Where | IPv4 header, ICMP, TCP, UDP | Ethernet and Wi-Fi FCS, storage, compression formats |

### Hamming Code (Single-Error Correction)
- Place parity bits at positions that are powers of 2 (1, 2, 4, 8, ...). Parity bit p covers every position whose binary index has bit p set.
- Number of parity bits r for m data bits: smallest r with 2^r >= m + r + 1 (the syndrome must name every position plus "no error"). m = 4 needs r = 3; m = 64 needs r = 7.
- Hamming(7,4): d_min = 3, so it corrects 1 error **or** detects 2, not both. A 2-bit error gives a nonzero syndrome that points at the wrong bit.
- **SECDED** (single-error correct, double-error detect): add one overall parity bit (d_min = 4). ECC DRAM uses 72 bits = 64 data + 8 check.

#### Worked Example: Hamming(7,4), Data 1011, Even Parity
```
Position:   1   2   3   4   5   6   7
Role:      p1  p2  d1  p4  d2  d3  d4
Data:               1       0   1   1

p1 covers 1,3,5,7: d1^d2^d4 = 1^0^1 = 0
p2 covers 2,3,6,7: d1^d3^d4 = 1^1^1 = 1
p4 covers 4,5,6,7: d2^d3^d4 = 0^1^1 = 0

Position:   1   2   3   4   5   6   7
Sent:       0   1   1   0   0   1   1     (0110011)
Received:   0   1   1   0   0   0   1     (bit 6 flipped)

Recheck at receiver (XOR over each group, including its parity bit):
c1 = b1^b3^b5^b7 = 0^1^0^1 = 0
c2 = b2^b3^b6^b7 = 1^1^0^1 = 1
c4 = b4^b5^b6^b7 = 0^0^0^1 = 1

Syndrome c4 c2 c1 = 110 = 6 -> flip bit 6 -> 0110011 (corrected), data = 1011
```

### Where Each Method Is Used
| Layer | Protocol | Mechanism | Covers / notes |
|-------|----------|-----------|----------------|
| L2 | Ethernet | CRC-32 FCS (4 bytes) | Destination MAC through payload/pad; bad frames dropped by NIC |
| L2 | Wi-Fi (802.11) | CRC-32 FCS | MAC header + body; unicast frames ACKed, retransmitted at L2 if no ACK |
| L3 | IPv4 | Internet checksum | **Header only**; recomputed at every hop because TTL changes |
| L3 | IPv6 | **None** | Removed to speed forwarding; relies on L2 CRC and L4 checksum |
| L3 | ICMPv4 / ICMPv6 | Internet checksum | ICMPv6 also covers an IPv6 pseudo-header |
| L4 | TCP | Internet checksum | Pseudo-header (IPs, protocol, length) + header + data; mandatory |
| L4 | UDP | Internet checksum | Same coverage; optional over IPv4 (0 = not computed), mandatory over IPv6 apart from narrow tunnel exceptions |
| L4 | SCTP | CRC-32c | Stronger than the 16-bit checksum |
| Memory | ECC DRAM | SECDED Hamming | Corrects 1-bit, detects 2-bit errors per word |

The **pseudo-header** pulls IP addresses into the TCP/UDP checksum so a segment delivered to the wrong host is also rejected.

### Detection vs Correction: ARQ vs FEC
| | ARQ (detect + retransmit) | FEC (correct at receiver) |
|--|---------------------------|---------------------------|
| Redundancy | Low (CRC/checksum) | Higher (Hamming, Reed-Solomon, LDPC, turbo codes) |
| Needs return channel | Yes (ACK/NAK, timers) | No |
| Latency on error | +1 RTT or more per retransmission | None |
| Best when | Errors rare, RTT small | Errors frequent, RTT large, real-time, or one-way links |
| Examples | TCP, Wi-Fi L2 retries | Satellite and deep-space links, cellular and Wi-Fi PHYs, QR codes and CDs (Reed-Solomon) |

**Hybrid ARQ** (HARQ, used in LTE/5G) combines both: FEC fixes most errors, and retransmission handles the rest.

## Practical Examples

### Ethernet FCS in Action
- The NIC computes CRC-32 over each incoming frame. On a mismatch it silently discards the frame and bumps a counter. No NAK is sent; Ethernet has no retransmission. TCP notices the gap and retransmits end to end.
- A store-and-forward switch drops bad frames. A cut-through switch has already started forwarding before the FCS arrives, so the corrupt frame is dropped further downstream.
- Rising CRC errors usually mean a bad cable, connector, transceiver, or a duplex mismatch.

```bash
ip -s link show dev eth0          # Linux: RX errors column
ethtool -S eth0 | grep -i crc     # Linux: per-driver counters (names vary by driver)
```

### Python: Reproduce the Worked Examples
```python
import zlib

def internet_checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"                        # pad odd length with a zero byte
    total = sum(int.from_bytes(data[i:i + 2], "big") for i in range(0, len(data), 2))
    while total >> 16:                         # end-around carry
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF

def crc_remainder(message: str, generator: str) -> str:
    r = len(generator) - 1
    bits = list(message + "0" * r)             # append r zeros
    for i in range(len(message)):
        if bits[i] == "1":                     # XOR generator under the leading 1
            for j, g in enumerate(generator):
                bits[i + j] = str(int(bits[i + j]) ^ int(g))
    return "".join(bits[-r:])

def hamming74_syndrome(codeword: str) -> int:
    c = [0] + [int(b) for b in codeword]       # 1-indexed positions 1..7
    return sum(p for p in (1, 2, 4)
               if sum(c[i] for i in range(1, 8) if i & p) % 2)

hdr = bytes.fromhex("450000730000400040110000c0a80001c0a800c7")
print(hex(internet_checksum(hdr)))             # 0xb861
print(crc_remainder("110101", "1011"))         # 111
print(hamming74_syndrome("0110001"))           # 6 -> flip bit 6
print(hex(zlib.crc32(b"hello")))               # CRC-32, same polynomial as Ethernet FCS
```

## Common Pitfalls
- **Checksum offload**: modern NICs compute TCP/UDP/IPv4 checksums in hardware. Wireshark capturing outgoing packets on the sending host sees them *before* the NIC fills the checksum and flags "incorrect checksum". This is not a real error.
- **CRC is not security**: CRC and checksums are linear and public. An attacker can modify data and recompute them. Use a MAC/HMAC or AEAD (as TLS does) for integrity against tampering.
- Passing a link-layer CRC does not guarantee end-to-end integrity: frames are checked and re-generated per hop, so corruption inside a router's memory goes unnoticed at L2. This is why TCP/UDP keep their own checksum (the end-to-end argument).

## Interview Questions

1. **Q: Checksum vs CRC: what is the difference?**
   **A:** A checksum adds data words (one's-complement sum in the Internet checksum). A CRC is the remainder of polynomial division mod 2. CRC is far stronger, especially against bursts, and is cheap in hardware. The checksum is cheaper in software and is used by IPv4, TCP and UDP as an end-to-end backup.

2. **Q: Why is CRC better at detecting burst errors?**
   **A:** An error goes undetected only if the generator G(x) divides the error polynomial E(x). A burst of length <= r is x^i times a polynomial of degree < r with a nonzero constant term. A degree-r G with a nonzero constant term cannot divide it, so all such bursts are detected. Longer bursts slip through with probability only about 2^-r.

3. **Q: What can a single parity bit detect, and what does it miss?**
   **A:** It detects any odd number of flipped bits. It misses any even number, and it cannot tell which bit is wrong. Two-dimensional parity improves this: it detects all 1-3 bit errors and corrects single-bit errors.

4. **Q: How does the receiver verify an Internet checksum?**
   **A:** It adds all 16-bit words, including the transmitted checksum, using one's-complement addition with end-around carry. A result of 0xFFFF (complement 0) means no error was detected; anything else and the packet is discarded.

5. **Q: Why does an IPv4 router recompute the header checksum, and why did IPv6 remove it?**
   **A:** The IPv4 checksum covers the header, and the TTL changes at every hop, so each router must update it. IPv6 dropped the header checksum to speed up forwarding, relying on the link-layer CRC and on L4 checksums (UDP's became mandatory).

6. **Q: Ethernet already has CRC-32. Why do TCP and UDP need a checksum?**
   **A:** The CRC protects only one link and is stripped and recomputed at each hop. Corruption inside a router, switch or host memory/bus is invisible to it. The end-to-end checksum, which includes a pseudo-header with IP addresses, catches such errors and misdelivered segments.

7. **Q: How does a Hamming code locate and correct an error?**
   **A:** Parity bits at power-of-2 positions each cover the positions whose index has that bit set. On receipt, recomputing them gives a syndrome whose binary value is the position of the flipped bit (0 = no error). It needs r check bits with 2^r >= m + r + 1, for example 3 bits for 4 data bits.

8. **Q: What is Hamming distance and how does it relate to detection and correction?**
   **A:** It is the number of differing bits between two codewords. A code with minimum distance d detects up to d - 1 errors and corrects up to floor((d - 1)/2). Parity (d = 2) detects 1, Hamming(7,4) (d = 3) corrects 1, and SECDED (d = 4) corrects 1 and detects 2.

9. **Q: When would you choose FEC over ARQ?**
   **A:** When retransmission is expensive or impossible: high-latency links (satellite, deep space), real-time media, one-way broadcast, or noisy channels where most frames would otherwise be resent. ARQ is better when errors are rare and RTT is small, because it needs less redundancy.

10. **Q: What happens to an Ethernet frame that fails the FCS check?**
    **A:** The NIC or switch drops it silently and increments an error counter. No NAK is sent and Ethernet does not retransmit, so recovery is left to higher layers such as TCP. Wi-Fi differs: missing ACKs trigger L2 retransmission.

11. **Q: Can CRC protect against malicious tampering?**
    **A:** No. CRC is a linear, unkeyed function, so an attacker can change the data and recompute a valid CRC. Integrity against attackers needs a keyed MAC (HMAC) or authenticated encryption (AES-GCM in TLS).

## Related Topics
- [OSI Model](./osi-model.md) - which layer performs which check
- [Flow Control Mechanisms](./flow-control.md) - ARQ protocols that retransmit after detection
- [TCP vs UDP](./tcp-vs-udp.md) - transport checksums and reliability
- [MAC Protocols](./mac-protocols.md) - Wi-Fi uses missing ACKs (after FCS failure) to trigger retries
- [Cryptography Basics](./cryptography-basics.md) - MACs/HMAC for tamper-proof integrity
