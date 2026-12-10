# Flow Control Mechanisms

Brief: Flow control stops a fast sender from overwhelming a slow receiver by limiting how much data can be outstanding before the receiver gives feedback. The basic mechanisms are stop-and-wait and sliding windows, combined with retransmission (ARQ: Stop-and-Wait, Go-Back-N, Selective Repeat). TCP uses a receiver-advertised window (rwnd), and Ethernet uses PAUSE frames.

## Detailed Theory

### Flow Control vs Error Control
- **Flow control**: pacing. The receiver signals how much it can accept (buffer space, processing speed).
- **Error control (ARQ)**: recovery. Detect loss or corruption through sequence numbers, ACKs and timeouts, then retransmit.
- In practice one mechanism does both: the same ACKs that confirm delivery also open the window for new data.
- Exists at multiple layers: data link (HDLC, 802.11 per-frame ACKs, Ethernet PAUSE), transport (TCP rwnd), and application (HTTP/2 and QUIC stream windows).

### Key Timing Terms
| Symbol | Meaning | Formula |
|--------|---------|---------|
| Tt | Transmission time (push bits onto the link) | frame size L / bandwidth R |
| Tp | One-way propagation delay | distance / signal speed |
| a | Ratio of propagation to transmission time | Tp / Tt |
| RTT | Round-trip time (ignoring ACK size and processing) | 2 Tp |
| BDP | Bandwidth-delay product: bits "in flight" needed to fill the pipe | R x RTT |

### Stop-and-Wait
Send one frame, then wait for its ACK before sending the next.
- Utilization: **U = Tt / (Tt + 2Tp) = 1 / (1 + 2a)**
- Fine when a is small (short LAN links). Terrible when a is large (long-haul, satellite, high-speed links), because the sender sits idle for a whole RTT after every frame.

### Stop-and-Wait ARQ
Adds a **retransmission timer** and a **1-bit sequence number** (0/1). Without sequence numbers, a lost ACK would make the receiver accept a retransmitted frame as new data.

Convention below: ACK n means "next expected frame is n".
```
Sender                              Receiver
  |--- F0 ------------------------->|  accept F0
  |<------------------------- ACK1 -|
  |--- F1 ----------X               |  F1 lost
  |  (timeout)                      |
  |--- F1 ------------------------->|  accept F1
  |              X--------- ACK0 ---|  ACK lost
  |  (timeout)                      |
  |--- F1 ------------------------->|  expected 0: duplicate, discard, re-ACK
  |<------------------------- ACK0 -|
  |--- F0 ------------------------->|  next new frame
```
With frame error probability p, each frame needs on average 1/(1 - p) attempts, so U = (1 - p) / (1 + 2a) (assuming the timeout is about one RTT).

### Sliding Window
- Sender may have up to **W** unacknowledged frames in flight. As ACKs arrive, the window slides forward.
- Utilization: **U = min(1, W / (1 + 2a))**. To keep the link 100% busy: **W >= 1 + 2a** frames, i.e. window size in bits >= BDP (plus one frame).
- Sequence numbers use n bits and wrap modulo 2^n, which caps how large W may be (see below).
- **Piggybacking**: in two-way traffic, ACKs ride inside data frames going the other way, saving separate ACK frames.

```
Sequence space (n = 3, seq 0-7), W = 4

  ... 6 7 | 0 1 2 3 | 4 5 6 7 0 ...
   ACKed  |  window |  not yet allowed
          ^ oldest unACKed

ACK for frame 0 arrives -> window slides right by one: 1 2 3 4
```

### Go-Back-N ARQ
- Sender window W <= **2^n - 1**; receiver window = 1 (accepts only the next in-order frame).
- **Cumulative ACKs**: ACK k = all frames before k received.
- One timer, for the oldest unACKed frame. On timeout, **resend every outstanding frame** from that one onward.
- Receiver discards out-of-order frames, so no reordering buffer is needed.

```
Sender (W = 4, seq 0-7)                Receiver (window = 1)
  |--F0-------------------------------->| in order: deliver, ACK1
  |--F1----------X                      | lost
  |--F2-------------------------------->| expected F1: discard, ACK1
  |--F3-------------------------------->| expected F1: discard, ACK1
  |<--------------------------------ACK1| window slides to 1-4
  |--F4-------------------------------->| expected F1: discard, ACK1
  |  (timeout for F1)                   |
  |--F1-------------------------------->| deliver, ACK2
  |--F2-------------------------------->| deliver, ACK3   F2-F4 resent even
  |--F3-------------------------------->| deliver, ACK4   though they arrived
  |--F4-------------------------------->| deliver, ACK5   intact the first time
```

### Selective Repeat ARQ
- Sender window = receiver window = W <= **2^(n-1)**.
- **Individual ACKs** (ACK k = frame k received); optional NAK to request a specific frame early.
- A timer per frame; **only the lost or corrupted frame is resent**.
- Receiver buffers out-of-order frames and delivers them to the upper layer in order.

```
Sender (W = 4)                         Receiver (W = 4, buffers out-of-order)
  |--F0-------------------------------->| deliver F0, ACK0
  |--F1----------X                      | lost
  |--F2-------------------------------->| buffer F2, ACK2
  |--F3-------------------------------->| buffer F3, ACK3
  |<--------------------------------ACK0|
  |<--------------------------------ACK2| F2 marked done
  |<--------------------------------ACK3| F3 marked done
  |  (timer for F1 expires)             |
  |--F1-------------------------------->| deliver F1, F2, F3 in order, ACK1
```

### Why the Window Size Limits?
The receiver must never confuse a **retransmitted old frame** with a **new frame carrying the same sequence number**. The worst case is that every ACK in a window is lost.

**Go-Back-N, n = 2 (seq 0-3):**
```
W = 4 (too big): send F0 F1 F2 F3 -> receiver accepts all, now expects 0 (next cycle).
                 All ACKs lost -> sender resends old F0.
                 Receiver expects a new 0 -> accepts the duplicate as new data. ERROR.
W = 3 (2^n - 1): send F0 F1 F2 -> receiver now expects 3.
                 All ACKs lost -> resent old F0 is not 3 -> discarded, re-ACKed. Correct.
```

**Selective Repeat, n = 2 (seq 0-3):**
```
W = 3 (too big): send F0 F1 F2 -> receiver accepts all, window moves to {3, 0, 1}.
                 All ACKs lost -> sender resends old F0.
                 0 is inside the receiver's window -> accepted as new. ERROR.
W = 2 (2^(n-1)): send F0 F1 -> receiver window moves to {2, 3}.
                 Resent old F0 is outside the window -> duplicate, re-ACKed. Correct.
```
General rule: **sender window + receiver window <= 2^n**. GBN has receiver window 1, so W <= 2^n - 1. SR has equal windows, so W <= 2^(n-1).

### Comparison of ARQ Protocols
| Feature | Stop-and-Wait ARQ | Go-Back-N | Selective Repeat |
|---------|-------------------|-----------|------------------|
| Sender window | 1 | <= 2^n - 1 | <= 2^(n-1) |
| Receiver window | 1 | 1 | Same as sender |
| ACK type | Per frame | Cumulative | Individual (+ optional NAK) |
| Timers | 1 | 1 (oldest frame) | 1 per frame |
| On a loss, resends | That frame | That frame and all after it | Only that frame |
| Receiver buffering | None | None | Out-of-order frames |
| Best for | Short, low-BDP links | Low error rate, simple receivers | High BDP and/or high error rate |

## Worked Examples

### Example 1: Utilization and Window Size
Link 1 Mbps, frame 1000 bits, one-way propagation 20 ms.
```
Tt = 1000 / 10^6        = 1 ms
a  = Tp / Tt = 20 / 1   = 20
1 + 2a                  = 41

Stop-and-wait:  U = 1/41  ~ 2.44%   -> throughput ~ 24.4 kbps
Window W = 7:   U = 7/41  ~ 17.1%
Full use:       W >= 41 frames

Sequence bits needed for W = 41:
  Go-Back-N:        2^n - 1 >= 41  -> n = 6 (max W 63)
  Selective Repeat: 2^(n-1) >= 41  -> n = 7 (max W 64)
```

### Example 2: Why High-BDP Links Need Big Windows
Link 1 Gbps, RTT 50 ms, 1500-byte (12,000-bit) frames.
```
BDP = 10^9 x 0.05 = 5 x 10^7 bits = 6.25 MB  (~4,167 full frames in flight)

Stop-and-wait: Tt = 12 us -> U = 12 us / (12 us + 50 ms) ~ 0.024%  (~240 kbps)
TCP without window scaling (max 65,535-byte window):
  throughput <= window / RTT = 65,535 x 8 / 0.05 ~ 10.5 Mbps  (~1% of the link)
```
This is why TCP needs the window scale option on long, fast paths.

## Flow Control vs Congestion Control
| Aspect | Flow control | Congestion control |
|--------|--------------|--------------------|
| Protects | The receiver (its buffer) | The network (router queues, links) |
| Scope | End-to-end (or one link at L2) | Network-wide, shared by all flows |
| Signal | Explicit: receiver advertises window (rwnd) | Inferred: loss, delay, ECN marks |
| TCP variable | rwnd (from the peer) | cwnd (sender's estimate) |
| Problem solved | Fast sender, slow receiver | Too many senders for the network's capacity |

TCP sends at most **min(rwnd, cwnd)** unacknowledged bytes.

## TCP Flow Control (Summary)
Details in [TCP Flow & Congestion Control](./tcp-flow-congestion.md). Key points:
- Every segment carries the receiver's free buffer space in the 16-bit **Window** field (rwnd), so the window is in bytes, not frames.
- **Window scaling**: a TCP option exchanged only in SYN/SYN-ACK. Each side announces a shift count (0-14), and the effective window = Window field x 2^shift. Maximum is 65,535 x 2^14 = 1,073,725,440 bytes (~1 GiB). If either side omits the option, scaling is off for the connection.
- **Zero window**: when the receiving app reads slowly, its buffer fills and rwnd drops to 0. The sender stops and sends periodic **window probes** (persist timer) until a window update reopens it.
- TCP's ARQ is a hybrid: cumulative ACKs like Go-Back-N, but receivers buffer out-of-order data, and with SACK the sender retransmits selectively, like Selective Repeat.

### Practical Example: A Slow Reader Throttles the Sender
```python
import socket
import time

srv = socket.create_server(("127.0.0.1", 0))
cli = socket.create_connection(srv.getsockname())
conn, _ = srv.accept()          # receiving app never calls recv() -> its buffer fills

cli.setblocking(False)
sent = 0
try:
    while True:
        sent += cli.send(b"x" * 65536)
except BlockingIOError:         # peer window is 0 and our send buffer is full
    print(f"sender stalled after {sent} bytes")

conn.recv(1 << 20)              # app reads -> buffer frees -> window update sent
time.sleep(0.2)
print("sending again:", cli.send(b"x" * 1024), "bytes accepted")
```
The stall point (a few hundred KB) is the receiver's buffer plus the sender's buffer, and it varies by OS. On Linux, `ss -ti` shows per-connection TCP state such as cwnd and RTT. Wireshark flags the receiver's segments as `[TCP ZeroWindow]`.

## Link-Layer Flow Control
- **Ethernet PAUSE (IEEE 802.3x)**: on a full-duplex link, an overwhelmed receiver sends a MAC Control frame (EtherType 0x8808, opcode 0x0001, destination 01:80:C2:00:00:01). It asks the peer to stop sending for N quanta (1 quantum = 512 bit times); N = 0 resumes.
  - Drawback: it pauses **all** traffic on the link, so one congested flow causes head-of-line blocking for everyone, and pauses can cascade upstream.
  - **PFC (Priority Flow Control, 802.1Qbb)** pauses individual priority classes (up to 8). It is used for lossless Ethernet (RoCE, FCoE) in data centers.
  - Linux: `ethtool -a eth0` shows pause settings; `ethtool -A eth0 rx on tx on` enables them.
- **Wi-Fi**: per-frame ACKs make each transmission stop-and-wait-like. **Block Ack** (introduced in 802.11e, used with frame aggregation since 802.11n) acknowledges many frames at once.
- **Serial links**: XON/XOFF (software, control characters 0x11/0x13) or RTS/CTS lines (hardware).

## Common Pitfalls
- Confusing **rwnd** (receiver capacity) with **cwnd** (network capacity). A zero window is a slow *application*, not network congestion.
- Forgetting that ACK numbering conventions differ: cumulative "next expected" (GBN, TCP) vs "this frame received" (SR).
- Assuming a bigger window always helps. Once in-flight data exceeds the BDP, the extra just queues in router buffers (higher latency, i.e. bufferbloat) instead of adding throughput.
- UDP has no flow control: a slow receiver's socket buffer overflows and datagrams are dropped silently.

## Interview Questions

1. **Q: What is the difference between flow control and congestion control?**
   **A:** Flow control protects the receiver: the receiver explicitly advertises how much buffer it has (TCP rwnd). Congestion control protects the network: the sender infers congestion from loss, delay or ECN and adjusts cwnd. TCP's sending limit is min(rwnd, cwnd).

2. **Q: How does TCP window scaling work?**
   **A:** The 16-bit Window field caps rwnd at 65,535 bytes. The window scale option, sent only in SYN and SYN-ACK, gives a shift count (0-14) that multiplies the advertised value by 2^shift, up to about 1 GiB. Both sides must send the option, otherwise scaling is disabled.

3. **Q: Why is stop-and-wait inefficient on high bandwidth-delay links?**
   **A:** Utilization is 1/(1 + 2a), where a = propagation time / transmission time. On a 1 Gbps path with a 50 ms RTT, a 1500-byte frame takes 12 us to send and then the sender idles 50 ms, giving about 0.024% utilization. Only a window of at least the BDP keeps the pipe full.

4. **Q: Go-Back-N vs Selective Repeat?**
   **A:** GBN uses cumulative ACKs and a receiver window of 1. On a loss it resends that frame and everything after it, which is simple but wasteful on lossy links. SR ACKs frames individually, buffers out-of-order frames and resends only the missing ones, at the cost of receiver buffers, per-frame timers and a smaller maximum window (2^(n-1)).

5. **Q: Why must the Go-Back-N window be at most 2^n - 1?**
   **A:** If W = 2^n and all ACKs for a full window are lost, the retransmitted first frame has the same sequence number the receiver now expects for new data, so the receiver accepts a duplicate. With W = 2^n - 1, the expected number always differs from the retransmitted one.

6. **Q: Why must the Selective Repeat window be at most 2^(n-1)?**
   **A:** After accepting a full window, the receiver's window advances. If it overlaps the sender's old window, a retransmitted old frame falls inside the new window and is accepted as new. Requiring sender window + receiver window <= 2^n (W <= 2^(n-1) each) prevents the overlap.

7. **Q: A 1 Mbps link has 1000-bit frames and 20 ms one-way delay. What is the stop-and-wait utilization, and what window fills the link?**
   **A:** Tt = 1 ms, so a = 20 and U = 1/41, about 2.4%. Full utilization needs W >= 1 + 2a = 41 frames, which means 6 sequence bits for GBN (max 63) or 7 for SR (max 64).

8. **Q: What happens when a TCP receiver advertises a zero window?**
   **A:** The sender stops sending new data and starts the persist timer, sending small window probes so a lost window update cannot deadlock the connection. Sending resumes once the receiver's application reads data and advertises a nonzero window.

9. **Q: Is TCP Go-Back-N or Selective Repeat?**
   **A:** Neither exactly. It uses cumulative ACKs (GBN-like), but receivers buffer out-of-order segments, and with SACK the sender retransmits only the missing ranges (SR-like). Fast retransmit after 3 duplicate ACKs avoids waiting for a timeout.

10. **Q: What is the bandwidth-delay product and why does it matter?**
    **A:** BDP = bandwidth x RTT, the amount of data that must be in flight to keep the link busy. If the window (TCP rwnd or cwnd) is smaller than the BDP, throughput is capped at window/RTT no matter how fast the link is.

11. **Q: Why does stop-and-wait ARQ need sequence numbers if only one frame is outstanding?**
    **A:** If an ACK is lost, the sender retransmits the same frame. Without a sequence number the receiver could not tell it from a new frame and would deliver a duplicate. A 1-bit alternating number is enough.

12. **Q: What are Ethernet PAUSE frames and what is their drawback?**
    **A:** An 802.3x MAC Control frame that tells the link partner to stop transmitting for a given number of 512-bit-time quanta. It halts all traffic on the link, causing head-of-line blocking and pause propagation. PFC refines it to pause individual priority classes.

## Related Topics
- [TCP Flow & Congestion Control](./tcp-flow-congestion.md) - rwnd, window scaling, zero window and cwnd in depth
- [Error Detection Methods](./error-detection.md) - how corrupted frames are detected before ARQ retransmits them
- [TCP vs UDP](./tcp-vs-udp.md) - which transport provides flow control
- [Latency, Bandwidth, Throughput](./latency-bandwidth-throughput.md) - RTT, BDP and throughput limits
- [MAC Protocols](./mac-protocols.md) - Wi-Fi per-frame ACKs and link-layer retries
