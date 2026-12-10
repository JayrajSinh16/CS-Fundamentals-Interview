# Latency, Bandwidth, Throughput

Brief: Bandwidth is a link's capacity, latency is how long data takes to cross the path, and throughput is the rate actually achieved. They are linked by the bandwidth-delay product (BDP): to keep a path full, a sender must have BDP worth of data in flight, so TCP throughput can never exceed window / RTT. This is why a high-bandwidth, high-latency, or lossy path can still deliver low throughput.

## Detailed Theory

### Definitions

| Metric | Meaning | Unit | Analogy (water pipe) |
|--------|---------|------|----------------------|
| **Bandwidth** | Maximum data rate a link or path can carry | bits/s (bps) | Width of the pipe |
| **Latency** | Time for data to travel from source to destination (one-way), or there and back (RTT) | ms, µs | Length of the pipe |
| **Throughput** | Data rate actually achieved over an interval; at most the bottleneck link's bandwidth | bits/s | Water actually flowing |
| **Goodput** | Useful application data per second, excluding headers, retransmissions and protocol overhead | bits/s | Water you can drink |
| **Jitter** | Variation in packet delay | ms | Uneven flow |
| **Packet loss** | Fraction of packets that never arrive | % | Leaks |

Units: network rates are decimal (1 Mbps = 10^6 bit/s) and in bits; file sizes are usually in bytes. 100 Mbps moves at most 12.5 MB/s.

### The Four Components of Latency
Per hop, the nodal delay is:

```
d_nodal = d_proc + d_queue + d_trans + d_prop
```

| Component | Formula / driver | Typical size | Reduced by |
|-----------|------------------|--------------|------------|
| **Processing** (d_proc) | Header check, checksum, route lookup | Microseconds in hardware | Faster hardware |
| **Queuing** (d_queue) | Waiting in the output buffer behind other packets; depends on load | 0 to hundreds of ms; highly variable | Less congestion, AQM, QoS |
| **Transmission** (d_trans) | L / R (packet bits / link rate): time to push all bits onto the wire | 1500 B at 1 Gbps = 12 µs | More bandwidth |
| **Propagation** (d_prop) | d / s (distance / signal speed, about 2 x 10^8 m/s in fiber or copper) | ~5 µs per km | Shorter path only |

- **Queuing and traffic intensity**: with average arrival rate a (packets/s) of L-bit packets on a link of rate R, traffic intensity = L*a/R. Queuing delay grows sharply as it approaches 1; above 1 the queue grows without bound and packets are dropped.
- End-to-end latency is the sum over all hops. Routers are store-and-forward, so each of N links adds its own transmission delay.
- **Transmission vs propagation**: transmission depends on packet size and link rate, not distance; propagation depends on distance, not packet size or rate.

### Worked Example: One Packet
1500-byte packet, 100 Mbps link, 1,000 km of fiber, idle network, assume 10 µs processing:
- L = 1500 x 8 = 12,000 bits
- d_trans = 12,000 / (100 x 10^6) = 0.00012 s = **0.12 ms**
- d_prop = 1,000,000 m / (2 x 10^8 m/s) = 0.005 s = **5 ms**
- d_queue = 0 (idle), d_proc = 0.01 ms
- Total ~ **5.13 ms**, dominated by propagation.

Upgrading to 1 Gbps cuts d_trans to 0.012 ms, but total latency stays ~5.02 ms: **more bandwidth does not fix distance**.

For a 1 MB file (8 x 10^6 bits) on the same 100 Mbps link: transmission = 8 x 10^6 / 10^8 = 80 ms vs 5 ms propagation. Large transfers are bandwidth-bound; small requests are latency-bound.

### RTT (Round-Trip Time)
- Time for a packet to reach the destination and the reply to come back: roughly 2 x one-way latency (if the path is symmetric) + remote processing time.
- Physics sets a floor: two cities ~5,600 km apart have a minimum fiber RTT of about 2 x 5,600 / 200,000 s = 56 ms; real RTTs are higher because cables do not follow great circles and there is queuing/processing.
- RTT multiplies with protocol round trips: the TCP handshake costs 1 RTT before data, TLS 1.3 adds 1 more (TLS 1.2: 2), and the request/response itself takes another. So the first byte of a new HTTPS response arrives after at least 3 RTTs with TLS 1.3 or 4 with TLS 1.2 (excluding DNS and server time). See [TCP Handshake](./tcp-handshake-termination.md) and [SSL/TLS](./ssl-tls.md).

### Bandwidth vs Throughput vs Goodput
Throughput is always below bandwidth, and goodput below throughput, because of overhead.

Worked example, max TCP goodput on 1 Gbps Ethernet (1500-byte MTU, IPv4, no TCP options):
- Payload per segment: 1500 - 20 (IP) - 20 (TCP) = 1460 bytes
- Bytes on the wire per frame: 1500 + 14 (Ethernet header) + 4 (FCS) + 8 (preamble + SFD) + 12 (inter-frame gap) = 1538
- Efficiency = 1460 / 1538 = 94.9%, so goodput <= ~949 Mbps even on a perfect link (with TCP timestamps, 1448 / 1538 = 94.1%)

Retransmissions, ACK traffic in the other direction, TLS records and application headers reduce goodput further.

### Bandwidth-Delay Product (BDP)

```
BDP (bits) = bandwidth (bits/s) x RTT (s)
```
BDP is the amount of data "in flight" needed to fill the pipe: what the sender must be allowed to send before the first ACK returns.

| Path | Bandwidth | RTT | BDP |
|------|-----------|-----|-----|
| LAN | 1 Gbps | 0.5 ms | 10^9 x 0.0005 = 500,000 bits = 62.5 KB |
| Cross-country | 100 Mbps | 100 ms | 10^8 x 0.1 = 10^7 bits = 1.25 MB |
| Intercontinental | 1 Gbps | 100 ms | 10^9 x 0.1 = 10^8 bits = 12.5 MB |
| Intercontinental | 10 Gbps | 150 ms | 10^10 x 0.15 = 1.5 x 10^9 bits = 187.5 MB |

### Why the TCP Window Must Be >= BDP
TCP may have at most one window (min of receiver window rwnd and congestion window cwnd) unacknowledged per RTT:

```
max throughput <= window / RTT
```

Worked example: classic 64 KB window (65,535 bytes, the largest value the 16-bit TCP window field can hold without scaling) over 100 ms RTT:
- 65,535 x 8 = 524,280 bits per RTT
- 524,280 / 0.1 s = 5,242,800 bit/s = **~5.24 Mbps**
- On a 1 Gbps link that is ~0.5% utilization, no matter how fast the link is.

To fill 1 Gbps at 100 ms RTT the window must be >= 12.5 MB. That needs the **window scale** option (RFC 7323): the 16-bit window is left-shifted by up to 14 bits (max ~1 GiB). 12.5 MB / 65,535 = ~191, so a shift of at least 8 (x256, ~16.8 MB) is required. Socket buffers must also be that large (Linux autotunes within `net.ipv4.tcp_rmem` / `tcp_wmem` limits).

```
Window < BDP:  sender stalls each RTT waiting for ACKs
  |=====data=====|.......idle.......|=====data=====|.......idle.......|
Window >= BDP: ACKs return before the window is used up; link stays busy
  |==================================================================|
```

### Long Fat Networks (LFN)
- A path with a large BDP (high bandwidth and/or long RTT), pronounced "elephant". RFC 1072 described TCP problems arising when BDP significantly exceeds 10^5 bits.
- Examples: transcontinental 10 Gbps links, satellite links, high-speed data-center interconnects.
- Problems and fixes:
  - Window too small: window scaling + larger socket buffers.
  - Sequence numbers wrap quickly at high speed: TCP timestamps + PAWS (Protection Against Wrapped Sequences).
  - Recovery from one loss is slow because cwnd regrows over many long RTTs: SACK, modern congestion control (CUBIC, BBR), parallel streams.
  - Slow start takes many RTTs to reach a large window (see below).

### Packet Loss and Throughput
For loss-based (Reno-style) TCP, the Mathis et al. approximation gives a throughput ceiling:

```
throughput <= (MSS / RTT) x (1.22 / sqrt(p))      p = packet loss probability
```
- MSS 1460 B, RTT 100 ms, p = 0.01%: (11,680 bits / 0.1 s) x 1.22 / 0.01 = ~14.3 Mbps
- Same path with p = 1%: ~1.43 Mbps
- Loss and RTT matter more than link speed. CUBIC and BBR behave differently but loss and long RTT still hurt. Details in [TCP Flow & Congestion Control](./tcp-flow-congestion.md).

### Slow Start and Short Flows
- cwnd starts small (commonly 10 segments, ~14.6 KB, per RFC 6928) and roughly doubles every RTT.
- Reaching a 12.5 MB window from 14.6 KB takes about log2(12.5 MB / 14.6 KB) = log2(856) = ~10 RTTs, i.e. ~1 s at 100 ms RTT.
- A 100 KB object is sent in ~3 RTTs (14.6 + 29.2 + 58.4 = 102.2 KB, ignoring delayed ACKs and losses), so short web transfers are bound by RTT, not bandwidth. This is why CDNs and connection reuse help.

### Jitter and Packet Loss in Real-Time Media
- **Jitter** (packet delay variation) arises mainly from variable queuing. RTP receivers estimate it per RFC 3550 as a smoothed average: `J = J + (|D| - J) / 16`, where D is the change in transit time between consecutive packets.
- Receivers use a **jitter buffer** that holds packets briefly to play them at an even pace. A bigger buffer absorbs more jitter but adds delay; packets arriving after their playout time are discarded, so high jitter becomes effective loss.
- **Loss** in VoIP causes clipped or robotic audio; codecs hide small gaps with packet loss concealment. In video it causes artifacts or freezes; adaptive bitrate streaming lowers quality to cope.
- Real-time media uses UDP/RTP because a retransmitted packet would arrive too late to be played.
- Targets: ITU-T G.114 recommends keeping one-way mouth-to-ear delay at or below 150 ms for most interactive voice; common rules of thumb add jitter under ~30 ms and loss under ~1%.
- Fixes: QoS priority queuing for voice (DSCP EF), avoid congested/bufferbloated links, wired instead of Wi-Fi, FEC.

### Why High Bandwidth Can Still Give Low Throughput
1. **Window limits**: rwnd, cwnd or socket buffers smaller than BDP cap throughput at window / RTT.
2. **Packet loss**: TCP treats loss as congestion and cuts its window (Mathis formula).
3. **High RTT**: slow start takes longer, window limits bite harder, and each protocol round trip costs more.
4. **Bottleneck elsewhere**: throughput is limited by the slowest link on the path and shared with other flows (congestion at peering points, Wi-Fi, the server's uplink).
5. **Bufferbloat**: oversized buffers fill under load, adding hundreds of ms of queuing delay; fixed with AQM such as CoDel/fq_codel.
6. **Endpoint limits**: CPU, disk I/O, TLS cost, single-threaded application, small writes.
7. **Chatty protocols**: 50 sequential requests x 100 ms RTT = 5 s no matter the bandwidth.

Fixes: tune buffers/window scaling, fix loss, reduce RTT (CDN, regional servers), use parallel streams or BBR, reuse connections (HTTP/2, HTTP/3), batch requests.

## Measuring

| Tool | Measures | Example |
|------|----------|---------|
| `ping` | RTT, its variation (stddev/mdev), loss | `ping -c 20 host` (Windows: `ping -n 20 host`) |
| `mtr` | Per-hop loss and latency over time | `mtr -rwc 100 host` |
| `iperf3` | Achievable TCP/UDP throughput between two hosts you control | Server `iperf3 -s`; client `iperf3 -c server -t 10`, `-P 4` parallel streams, `-R` reverse direction |
| `iperf3 -u` | UDP throughput, jitter and loss at a target rate | `iperf3 -c server -u -b 20M` |
| `curl -w` | DNS, connect, TLS, time-to-first-byte, total time, download speed | `curl -s -o /dev/null -w '%{time_connect} %{time_starttransfer} %{speed_download}\n' URL` |
| `ss -ti` (Linux) | Per-connection RTT, cwnd, retransmits | `ss -ti dst 192.0.2.10` |

Command details and output reading: [Network Commands](./network-commands.md).

### Calculator (Python 3, standard library)
```python
def transmission_delay(packet_bytes, bandwidth_bps):
    return packet_bytes * 8 / bandwidth_bps                 # seconds

def propagation_delay(distance_m, speed_mps=2e8):           # ~2/3 c in fiber
    return distance_m / speed_mps                           # seconds

def bdp_bytes(bandwidth_bps, rtt_s):
    return bandwidth_bps * rtt_s / 8

def window_limited_bps(window_bytes, rtt_s):
    return window_bytes * 8 / rtt_s

def mathis_bps(mss_bytes, rtt_s, loss_rate):
    # Approximate ceiling for Reno-style TCP (Mathis et al., 1997)
    return (mss_bytes * 8 / rtt_s) * (1.5 ** 0.5) / loss_rate ** 0.5

print(f"Transmission, 1500 B @ 100 Mbps : {transmission_delay(1500, 100e6) * 1e3:.3f} ms")  # 0.120
print(f"Propagation, 1000 km fiber      : {propagation_delay(1_000_000) * 1e3:.3f} ms")    # 5.000
print(f"BDP, 1 Gbps x 100 ms            : {bdp_bytes(1e9, 0.100) / 1e6:.2f} MB")           # 12.50
print(f"Max rate, 64 KB window, 100 ms  : {window_limited_bps(65535, 0.100) / 1e6:.2f} Mbps")  # 5.24
print(f"Mathis, MSS 1460, 100 ms, 0.01% : {mathis_bps(1460, 0.100, 1e-4) / 1e6:.2f} Mbps")    # 14.31
```

## Interview Questions

1. **Q: What is the difference between latency, bandwidth and throughput?**
   **A:** Bandwidth is the maximum rate a link can carry, latency is the time for data to cross the path, and throughput is the rate actually achieved end to end. Throughput is bounded by the bottleneck bandwidth and, for TCP, by window / RTT and loss.

2. **Q: What are the components of network latency?**
   **A:** Processing (header handling), queuing (waiting in buffers, load-dependent), transmission (L/R, pushing bits onto the link) and propagation (distance / signal speed, ~5 µs per km in fiber). Only transmission delay shrinks with more bandwidth.

3. **Q: What is the bandwidth-delay product and why does it matter?**
   **A:** BDP = bandwidth x RTT, the data that must be in flight to keep the link busy. The TCP window and socket buffers must be at least the BDP or the sender idles waiting for ACKs; e.g. 1 Gbps x 100 ms needs 12.5 MB.

4. **Q: What is the maximum throughput of a TCP connection with a 64 KB window and 100 ms RTT?**
   **A:** Window / RTT = 65,535 x 8 bits / 0.1 s = about 5.24 Mbps, regardless of link speed. Window scaling is needed to go faster.

5. **Q: Why might a link with high bandwidth give low throughput?**
   **A:** The TCP window or buffers may be smaller than the BDP, packet loss makes TCP back off, high RTT slows window growth, a bottleneck or congestion may exist elsewhere on the path, or the endpoints (CPU, disk, application) may be the limit.

6. **Q: What is a long fat network and how does TCP cope with it?**
   **A:** A path with a large BDP, such as a 10 Gbps intercontinental link. TCP needs window scaling for windows above 64 KB, timestamps/PAWS against sequence wraparound, SACK for efficient loss recovery, and congestion control suited to high BDP (CUBIC, BBR).

7. **Q: Does increasing bandwidth reduce latency?**
   **A:** Only the transmission component. Propagation delay depends on distance and is unchanged, so small requests over long paths gain almost nothing; reducing distance (CDN, edge servers) or round trips helps instead.

8. **Q: What is jitter and why does it hurt VoIP?**
   **A:** Jitter is variation in packet delay. Voice must be played at a steady rate, so the receiver's jitter buffer adds delay to smooth it, and packets arriving after their playout time are dropped, causing gaps; packet loss is concealed only partially by the codec.

9. **Q: Throughput vs goodput?**
   **A:** Throughput counts all bits delivered, including headers and retransmissions; goodput counts only useful application data. On 1 Gbps Ethernet, TCP goodput tops out around 949 Mbps because of Ethernet, IP and TCP overhead.

10. **Q: Transmission delay vs propagation delay?**
    **A:** Transmission delay is packet size / link rate (time to put the bits on the wire); propagation delay is distance / signal speed (time for a bit to travel). A 1500-byte packet on 100 Mbps takes 0.12 ms to transmit, while 1,000 km of fiber adds 5 ms of propagation.

11. **Q: How would you measure throughput between two servers?**
    **A:** Run `iperf3 -s` on one and `iperf3 -c <server>` on the other, testing both directions (`-R`) and with parallel streams (`-P`); use `-u -b <rate>` for UDP jitter and loss. Compare with ping RTT to compute the BDP and check whether windows are the limit.

12. **Q: What is bufferbloat?**
    **A:** Excessively large buffers in routers or modems that fill up under load, adding large queuing delay (hundreds of ms) while still showing high throughput. It hurts interactive traffic; AQM algorithms such as CoDel/fq_codel keep queues short.

## Related Topics
- [TCP Flow & Congestion Control](./tcp-flow-congestion.md) - windows, slow start, CUBIC/BBR in depth
- [Network Commands](./network-commands.md) - ping, mtr, iperf3, curl timing usage
- [TCP 3-way Handshake](./tcp-handshake-termination.md) - window scale, SACK and timestamp options
- [CDN](./cdn.md) - cutting RTT by serving content closer to users
- [Performance Metrics (System Design)](../System_Design/performance-metrics.md) - latency percentiles and throughput at the service level
