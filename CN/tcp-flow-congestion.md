# TCP Flow & Congestion Control

Brief: TCP limits how much unacknowledged data a sender may have in flight using two windows: the receiver window (rwnd), advertised by the receiver so its buffer never overflows (flow control), and the congestion window (cwnd), computed by the sender from network signals such as loss so the network is not overloaded (congestion control). The sender uses the smaller of the two. Generic sliding-window and ARQ theory (stop-and-wait, Go-Back-N, Selective Repeat) is in [Flow Control Mechanisms](./flow-control.md); this page is the TCP-specific deep dive.

## Detailed Theory

### Flow Control vs Congestion Control

| Aspect | Flow control | Congestion control |
|--------|--------------|--------------------|
| Protects | The receiver's buffer | The network (router queues, links) |
| Variable | rwnd | cwnd (and ssthresh) |
| Set by | Receiver, sent in every segment's 16-bit Window field | Sender, never transmitted |
| Signal | Free buffer space | Loss (timeout, duplicate ACKs), ECN marks, delay |
| Fails as | Receiver drops data it has no room for | Queues overflow, loss, congestion collapse |

**Effective window = min(cwnd, rwnd)**: the sender keeps `LastByteSent - LastByteAcked <= min(cwnd, rwnd)`. Throughput is roughly `window / RTT`, so the window must cover the bandwidth-delay product to fill a link (see [Latency, Bandwidth, Throughput](./latency-bandwidth-throughput.md)).

## Flow Control

### rwnd and the Sliding Window
TCP numbers **bytes**, not segments. The receiver advertises `rwnd = RcvBuffer - (LastByteRcvd - LastByteRead)`, i.e., the free space in its buffer.

```
 byte sequence numbers  ---->
 | sent and ACKed | sent, not ACKed  | usable: may send now | not allowed yet
                  ^                  ^                      ^
               SND.UNA            SND.NXT          SND.UNA + window
                  |<------- window = min(cwnd, rwnd) ------>|
```

- An ACK moves the left edge (SND.UNA) right; the right edge (left edge + window) advances only while the window stays open, i.e., while the receiving application keeps reading and freeing buffer space.
- If the application stops reading, rwnd shrinks to zero and the sender stalls even on an idle network.
- TCP mixes ARQ styles: cumulative ACKs like Go-Back-N, but the receiver buffers out-of-order data and, with **SACK**, the sender retransmits only the missing blocks, like Selective Repeat.

### Window Scale Option
- The 16-bit Window field caps rwnd at 65,535 B. With a 100 ms RTT that limits a connection to 65,535 x 8 / 0.1 = about 5.24 Mbit/s, whatever the link speed.
- The **Window Scale** option, sent only in the SYN and SYN-ACK, gives a shift count of 0 to 14: real window = Window field x 2^shift. Max = 65,535 x 2^14 = 1,073,725,440 B (just under 1 GiB).
- Both sides must send the option, otherwise scaling is off in both directions. The window in the SYN segments themselves is never scaled.

### Zero Window, Persist Timer, Window Probes
1. Receiver buffer fills, so it advertises **rwnd = 0**; the sender stops sending data.
2. When the application reads, the receiver sends a window update (a pure ACK). Pure ACKs are not retransmitted, so if it is lost both sides would wait forever.
3. To prevent this deadlock the sender runs a **persist timer** while the window is zero; on expiry it sends a **window probe** (a tiny segment the receiver must ACK, revealing the current window), backing off exponentially between probes.
4. The connection is not dropped for a zero window as long as the receiver keeps answering probes.

### Silly Window Syndrome
Sending tiny segments wastes bandwidth: 1 B of data costs 40 B of TCP/IP headers.
- **Receiver-caused** (application reads a few bytes at a time, so tiny windows are advertised). **Clark's solution**: advertise zero until the window can open by min(MSS, half the buffer).
- **Sender-caused** (application writes a few bytes at a time). **Nagle's algorithm**: while unacknowledged data is outstanding, buffer small writes and send them when an ACK arrives or a full MSS accumulates. Disable it with **TCP_NODELAY** for latency-sensitive traffic (interactive shells, games, RPC):
  `sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)`
- **Delayed ACKs**: receivers ACK every second full-sized segment or after a short timer (must be under 500 ms; typically around 40 ms minimum on Linux, 200 ms on Windows). Nagle on the sender plus delayed ACK on the receiver can stall a write-write-read pattern until that timer fires.

## Congestion Control

### Variables and Phases
- **cwnd**: how many bytes the sender believes the network can absorb. Starts at the **initial window**, 10 MSS on modern stacks (older stacks used 1, then 2-4 MSS).
- **ssthresh**: boundary between slow start and congestion avoidance; starts very large and is set at each congestion event.

| Phase / event | ssthresh | cwnd | Next |
|---------------|----------|------|------|
| Connection start | Very large | IW = 10 MSS | Slow start |
| **Slow start** (cwnd < ssthresh) | - | +1 MSS per ACK, so doubles every RTT (less with delayed ACKs) | CA once cwnd >= ssthresh |
| **Congestion avoidance** | - | +MSS x MSS / cwnd per ACK, about +1 MSS per RTT | CA |
| **3 duplicate ACKs** (Reno) | max(FlightSize / 2, 2 MSS) | Fast retransmit, then cwnd = ssthresh (halved) | Fast recovery, then CA |
| **Timeout (RTO)** | max(FlightSize / 2, 2 MSS) | 1 MSS | Slow start |

FlightSize = data sent but not yet ACKed (about cwnd when the sender is window-limited). "Slow" start is only slow compared with what TCP did before congestion control was added in the late 1980s: blasting a full receiver window at once.

### AIMD
Congestion avoidance plus halving on loss is **Additive Increase, Multiplicative Decrease**: +1 MSS per RTT while no loss, x0.5 on loss, giving the familiar sawtooth. Two flows sharing a bottleneck converge to equal shares: additive increase raises both by the same amount, while multiplicative decrease cuts the larger flow by more. Reno-style flows with shorter RTTs grow faster and get more than their share (RTT unfairness).

Steady-state rule of thumb for Reno-style TCP (Mathis): throughput is about (MSS / RTT) x 1.22 / sqrt(p) for loss rate p. With MSS 1460 B, RTT 100 ms, p = 0.0001: 14,600 B/s x 122 = 1,781,200 B/s, about 14.2 Mbit/s, so loss-based TCP struggles on long, slightly lossy paths.

### Fast Retransmit and Fast Recovery
A receiver that gets an out-of-order segment immediately re-ACKs the next byte it expects (a duplicate ACK).

```
 Sender                                   Receiver
   |<------------------- ACK 1001 ------------|  bytes 1-1000 arrived earlier
   |---- seg [1001-2000] ----X lost           |
   |---- seg [2001-3000] -------------------->|
   |<------------------- ACK 1001 (dup #1) ---|
   |---- seg [3001-4000] -------------------->|
   |<------------------- ACK 1001 (dup #2) ---|
   |---- seg [4001-5000] -------------------->|
   |<------------------- ACK 1001 (dup #3) ---|
   |---- retransmit [1001-2000] ------------->|  no RTO wait
   |<------------------- ACK 5001 ------------|  cumulative: 2001-5000 was buffered
```

- **Why 3?** One or two duplicates are often caused by packet reordering; three is strong evidence of loss.
- **Fast recovery (Reno)**: set ssthresh = max(FlightSize / 2, 2 MSS); retransmit; set cwnd = ssthresh + 3 MSS (three segments have left the network); add 1 MSS for each further duplicate ACK so new data keeps flowing; on the ACK for new data, deflate cwnd to ssthresh and continue in congestion avoidance.
- **Why a timeout is treated more harshly**: duplicate ACKs prove later segments still get through (mild congestion). A timeout means ACKs stopped entirely (severe congestion or a broken path), so TCP drops to 1 MSS and slow-starts.

### Retransmission Timeout (RTO)
- For each RTT sample R: `RTTVAR = 3/4 RTTVAR + 1/4 |SRTT - R|` (using the old SRTT), then `SRTT = 7/8 SRTT + 1/8 R`, and `RTO = SRTT + 4 x RTTVAR`. The standard minimum is 1 s (Linux uses 200 ms); initial RTO is 1 s.
- Each successive timeout of the same segment doubles the RTO (exponential backoff).
- **Karn's algorithm**: never take an RTT sample from a retransmitted segment (it is ambiguous which copy was ACKed).
- After an idle period longer than the RTO, many stacks shrink cwnd back toward the initial window (Linux `net.ipv4.tcp_slow_start_after_idle`, on by default), which can hurt long-lived keep-alive connections.

## Worked Example: cwnd RTT by RTT

Idealized Reno: IW = 10 MSS, initial ssthresh = 80 MSS, one ACK per segment, cwnd shown at the start of each RTT, halving rounded down, fast recovery finishing within the RTT in which loss is detected. Three duplicate ACKs arrive during RTT 7 and a timeout fires during RTT 10.

| RTT | cwnd (MSS) | ssthresh | Phase | Event |
|-----|------------|----------|-------|-------|
| 1 | 10 | 80 | Slow start | 10 x 1460 = 14,600 B in flight |
| 2 | 20 | 80 | Slow start | |
| 3 | 40 | 80 | Slow start | |
| 4 | 80 | 80 | cwnd reached ssthresh | Switch to CA |
| 5 | 81 | 80 | CA | +1 per RTT |
| 6 | 82 | 80 | CA | |
| 7 | 83 | 80 | CA | 3 dup ACKs: ssthresh = 83 / 2 = 41, cwnd = 41 |
| 8 | 41 | 41 | CA | |
| 9 | 42 | 41 | CA | |
| 10 | 43 | 41 | CA | Timeout: ssthresh = 43 / 2 = 21, cwnd = 1 |
| 11 | 1 | 21 | Slow start | |
| 12 | 2 | 21 | Slow start | |
| 13 | 4 | 21 | Slow start | |
| 14 | 8 | 21 | Slow start | |
| 15 | 16 | 21 | Slow start | Doubling to 32 would overshoot |
| 16 | 21 | 21 | Capped at ssthresh | Switch to CA |
| 17 | 22 | 21 | CA | |

```
cwnd (MSS, rounded to nearest 10)
 80 |             *   *   *   *
 70 |
 60 |
 50 |
 40 |         *                   *   *   *
 30 |
 20 |     *                                                   *   *   *
 10 | *                                                   *
  0 |                                         *   *   *
    +--------------------------------------------------------------------> RTT
      1   2   3   4   5   6   7   8   9   10  11  12  13  14  15  16  17
```

Tahoe at RTT 7 would instead set cwnd = 1 and slow-start (1, 2, 4, 8, 16, 32, 41), getting back to 41 MSS only at RTT 14, six RTTs later than Reno.

## Congestion Control Algorithms

| Algorithm | Signal | Growth | On 3 dup ACKs | On timeout | Notes |
|-----------|--------|--------|---------------|------------|-------|
| **Tahoe** | Loss | Slow start + AIMD | Fast retransmit, then cwnd = 1, slow start | cwnd = 1 | Original (1988); no fast recovery |
| **Reno** | Loss | Slow start + AIMD | Fast recovery, cwnd halved | cwnd = 1 | Several losses in one window cause repeated halving or a timeout |
| **NewReno** | Loss | Slow start + AIMD | Fast recovery that continues through partial ACKs, retransmitting one hole per partial ACK | cwnd = 1 | Handles multiple losses without a timeout |
| **CUBIC** | Loss | Cubic function of time since the last loss | cwnd x 0.7 | cwnd = 1 | Default on Linux (since 2.6.19); also the default on current Windows and macOS |
| **BBR** | Model: bottleneck bandwidth + min RTT | Paces at estimated bandwidth, keeps inflight near BDP | Loss is not the main signal (v1) | - | From Google; strong on lossy or high-BDP paths; v1 can be unfair to CUBIC |

- **CUBIC**: `W(t) = C (t - K)^3 + W_max` with C = 0.4, where W_max is the window at the last loss and K is the time to climb back to it. Growth is fast when far below W_max, flattens near it (concave), then probes beyond it (convex). Because growth depends on elapsed time, not on ACK rate, it fills high-BDP links faster than Reno and is fairer between flows with different RTTs.
- **BBR**: continuously estimates bottleneck bandwidth (max recent delivery rate) and propagation RTT (min recent RTT), paces packets at that rate and caps inflight at a small multiple of their product, periodically probing for more bandwidth and re-measuring min RTT. It aims to run at the bottleneck rate with near-empty queues instead of filling buffers until loss. BBRv2/v3 add responses to loss and ECN.

## ECN (Explicit Congestion Notification)
- The 2-bit ECN field in the IP header: 00 not ECN-capable, 01/10 ECN-capable transport, **11 Congestion Experienced (CE)**.
- Negotiated in the handshake (SYN carries ECE + CWR, SYN-ACK carries ECE).
- A router running active queue management marks CE instead of dropping when its queue builds. The receiver echoes it with the TCP **ECE** flag; the sender reduces cwnd as it would for a loss (at most once per window) and replies with **CWR**.
- Benefit: the congestion signal arrives without losing or retransmitting data. Data-centre algorithms such as DCTCP scale their reaction to the fraction of marked packets.

## Bufferbloat
- Many routers and modems (especially home uplinks) have large unmanaged FIFO buffers. Loss-based TCP keeps growing cwnd until a packet drops, which happens only when the buffer is full, so the buffer stays full: a standing queue.
- Queueing delay = buffer size / link rate: a 1 MB (10^6 B) buffer on a 10 Mbit/s uplink adds 8 Mbit / 10 Mbit/s = **0.8 s** to every packet through it.
- Effects: VoIP, games, video calls, DNS and even the ACKs of your downloads wait behind a bulk upload; the loss signal arrives late, so TCP overshoots and oscillates; inflated RTTs inflate the RTO.
- Fixes: active queue management that drops or marks based on queueing delay (CoDel, fq_codel, PIE, CAKE), ECN, smart queue management on the home router (shape slightly below the link rate so the queue forms where it is managed), and delay- or model-based congestion control such as BBR.

## Practical Examples (Linux)

```bash
sysctl net.ipv4.tcp_congestion_control             # current default, e.g. cubic
sysctl net.ipv4.tcp_available_congestion_control
sudo modprobe tcp_bbr && sudo sysctl -w net.ipv4.tcp_congestion_control=bbr
ss -ti                                             # per connection: cwnd, ssthresh, rtt, rto, retrans
sysctl net.ipv4.tcp_window_scaling net.ipv4.tcp_rmem net.ipv4.tcp_ecn
sudo tc qdisc replace dev eth0 root fq_codel       # AQM against bufferbloat
```

Pitfall: setting SO_RCVBUF on a Linux socket disables receive-buffer autotuning for it, which can cap rwnd below what the path needs.

## Interview Questions

1. **Q: What is the difference between flow control and congestion control?**
   **A:** Flow control protects the receiver: it advertises rwnd, its free buffer space, in every segment. Congestion control protects the network: the sender keeps a private cwnd driven by loss, ECN or delay signals. The sender may have at most min(cwnd, rwnd) bytes unacknowledged.

2. **Q: How does AIMD work and why is it used?**
   **A:** In congestion avoidance cwnd grows by about 1 MSS per RTT (additive increase) and is halved on loss (multiplicative decrease), producing a sawtooth. It is stable and makes competing flows converge to a fair share, because cuts are proportional to size while increases are equal.

3. **Q: Explain slow start. Why is it called slow?**
   **A:** cwnd starts at the initial window (10 MSS today) and grows by 1 MSS per ACK, doubling every RTT, until it reaches ssthresh or loss occurs. It is "slow" only compared with sending a full receiver window at once, which caused congestion collapse before congestion control existed.

4. **Q: What does TCP do on 3 duplicate ACKs versus a timeout, and why 3?**
   **A:** On 3 duplicate ACKs, Reno fast-retransmits the missing segment, sets ssthresh and cwnd to half the flight size, and continues in congestion avoidance. On a timeout it sets ssthresh to half, cwnd to 1 MSS, doubles the RTO and slow-starts. Three duplicates are used because one or two are often caused by reordering.

5. **Q: What is the effective window and what limits TCP throughput?**
   **A:** min(cwnd, rwnd). Throughput is roughly that window divided by RTT, so a small receive buffer, a small cwnd after loss, or a long RTT each cap throughput regardless of link speed.

6. **Q: Why is the Window Scale option needed and what is its maximum?**
   **A:** The 16-bit window field caps rwnd at 65,535 B, about 5.24 Mbit/s at 100 ms RTT. Window Scale, negotiated in the SYNs, shifts the field left by up to 14 bits, for a maximum of about 1 GiB.

7. **Q: What happens when the receiver advertises a zero window?**
   **A:** The sender stops sending data and starts the persist timer. When it expires the sender sends a window probe, backing off exponentially, so a lost window-update ACK cannot deadlock the connection.

8. **Q: What is the difference between Reno and CUBIC?**
   **A:** Both are loss-based. Reno grows cwnd by 1 MSS per RTT and halves it on loss, so recovery on high-BDP links is slow and short-RTT flows win. CUBIC grows cwnd as a cubic function of time since the last loss (fast when far below the previous maximum, cautious near it), reduces it to 0.7x on loss, and is fairer between flows with different RTTs; it is the Linux default.

9. **Q: How is BBR different from loss-based algorithms?**
   **A:** BBR measures bottleneck bandwidth and minimum RTT and paces at that rate with roughly one BDP in flight, instead of increasing until packets drop. It keeps queues short and tolerates random loss, but v1 can take an unfair share from CUBIC flows.

10. **Q: Why does bufferbloat hurt latency?**
    **A:** Loss-based TCP fills a large buffer before any packet is dropped, so a standing queue forms and every packet waits behind it (1 MB at 10 Mbit/s is 0.8 s). Interactive traffic suffers and congestion feedback arrives late. AQM such as fq_codel, ECN and BBR address it.

11. **Q: What is ECN and how does TCP react to it?**
    **A:** Routers mark packets Congestion Experienced in the IP header instead of dropping them; the receiver echoes the mark with ECE, and the sender cuts cwnd as for a loss (once per window) and signals CWR. Congestion is signalled without retransmissions.

12. **Q: What are silly window syndrome, Nagle's algorithm and TCP_NODELAY?**
    **A:** Silly window syndrome is sending tiny segments whose headers dwarf the data. Nagle (sender side) holds small writes while data is unacknowledged; Clark's fix (receiver side) avoids advertising tiny windows. TCP_NODELAY disables Nagle for latency-sensitive apps, avoiding Nagle plus delayed-ACK stalls.

## Related Topics
- [Flow Control Mechanisms](./flow-control.md) - stop-and-wait, Go-Back-N, Selective Repeat
- [TCP vs UDP](./tcp-vs-udp.md) - where flow and congestion control fit in TCP's feature set
- [TCP Handshake & Termination](./tcp-handshake-termination.md) - where MSS, Window Scale, SACK and ECN are negotiated
- [Latency, Bandwidth, Throughput](./latency-bandwidth-throughput.md) - bandwidth-delay product and window sizing
- [Protocol Stack & Encapsulation](./protocol-stack-encapsulation.md) - MSS, MTU and the TCP header fields
