# Protocol Stack & Encapsulation

Brief: As data moves down the stack, each layer wraps the unit from the layer above with its own header (and, at the link layer, a trailer); the receiver strips them in reverse order, using a field in each header to decide which protocol gets the payload next. Header sizes fix the per-packet overhead, and the link MTU caps how big a packet can be, which leads to MSS, IPv4 fragmentation and Path MTU Discovery. For the layer models themselves see [OSI Model](./osi-model.md) and [TCP/IP Model](./tcp-ip-model.md).

## Detailed Theory

### PDU Names per Layer

| Layer (TCP/IP) | PDU name | Header adds | Addressing |
|----------------|----------|-------------|------------|
| Application | Data / message | App protocol fields (e.g., HTTP headers) | URLs, hostnames |
| Transport | **Segment** (TCP) / **datagram** (UDP) | Ports, sequence numbers, checksum | Port numbers |
| Network | **Packet** (IP datagram) | Source/destination IP, TTL, protocol | IP addresses |
| Link | **Frame** | MAC addresses, EtherType, FCS trailer | MAC addresses |
| Physical | **Bits** / symbols | Preamble, line coding | None |

### Encapsulation and Decapsulation

```
 SENDER (down the stack)                       RECEIVER (up the stack)

 App        [ HTTP data ]                       [ HTTP data ]  -> socket
 Transport  [TCP| HTTP data ]                   strip TCP, pick socket by dst port
 Network    [IP|TCP| HTTP data ]                strip IP, Protocol=6 -> TCP
 Link       [Eth|IP|TCP| HTTP data |FCS]        check FCS, strip, EtherType=0x0800 -> IPv4
 Physical   1011000101...  ===== wire =====>    bits -> frame
```

Each header carries a **demultiplexing key** naming the next protocol up:

| Header | Field | Common values |
|--------|-------|---------------|
| Ethernet | EtherType (2 B) | 0x0800 IPv4, 0x86DD IPv6, 0x0806 ARP |
| IPv4 / IPv6 | Protocol / Next Header (1 B) | 1 ICMP, 6 TCP, 17 UDP, 58 ICMPv6 |
| TCP / UDP | Destination port (2 B) | 443 HTTPS, 53 DNS (see [Port Numbers](./port-numbers.md)) |

### Ethernet II Frame (14 B header + 4 B trailer)

```
+----------+-----+---------+---------+-----------+-------------+-----+
| Preamble | SFD | Dst MAC | Src MAC | EtherType |   Payload   | FCS |  + 12 B idle gap (IFG)
|   7 B    | 1 B |   6 B   |   6 B   |    2 B    |  46-1500 B  | 4 B |
+----------+-----+---------+---------+-----------+-------------+-----+
 \___ L1 only __/ \______________ frame: 64 to 1518 B _______________/
```

- **FCS**: CRC-32 over the frame; a bad frame is silently dropped (no retransmission at L2 on Ethernet). See [Error Detection](./error-detection.md).
- Minimum frame 64 B (legacy of CSMA/CD collision detection), so payloads under 46 B are padded. Maximum 1518 B untagged; an 802.1Q VLAN tag adds 4 B (1522 B).
- Preamble, SFD and the 12-byte inter-frame gap occupy the wire but are not counted as frame bytes.

### IPv4 Header (20 B, up to 60 B with options)

```
 0               8               16              24            31
+-------+-------+-----------+---+-------------------------------+
|Version|  IHL  |   DSCP    |ECN|         Total Length          |
+-------+-------+-----------+---+-----+-------------------------+
|        Identification         |Flags|     Fragment Offset     |
+---------------+---------------+-----+-------------------------+
|      TTL      |   Protocol    |        Header Checksum        |
+---------------+---------------+-------------------------------+
|                    Source IP Address (32 bits)                |
+---------------------------------------------------------------+
|                 Destination IP Address (32 bits)              |
+---------------------------------------------------------------+
|              Options (0-40 B, present if IHL > 5)             |
+---------------------------------------------------------------+
```

- **IHL**: header length in 32-bit words (5 to 15, i.e., 20 to 60 B). **Total Length**: header + data, max 65,535 B.
- **Identification, Flags (reserved, DF, MF), Fragment Offset**: used for fragmentation (below).
- **TTL**: decremented by each router; at 0 the packet is dropped and an ICMP Time Exceeded is returned (how traceroute works).
- **Header Checksum**: covers the header only, so routers recompute it after changing TTL.
- **DSCP/ECN**: QoS marking and congestion signalling (see [TCP Flow & Congestion Control](./tcp-flow-congestion.md)).

**IPv6** uses a fixed 40-byte header (Version, Traffic Class, Flow Label, Payload Length, Next Header, Hop Limit, 128-bit source and destination), no header checksum and no fragmentation fields; options live in extension headers.

### TCP Header (20 B, up to 60 B with options)

| Field | Size | Purpose |
|-------|------|---------|
| Source / Destination port | 16 b each | Identify the sockets |
| Sequence number | 32 b | Byte offset of the first data byte in this segment |
| Acknowledgment number | 32 b | Next byte expected from the peer (cumulative ACK) |
| Data offset | 4 b | Header length in 32-bit words (5 to 15) |
| Flags | 8 b + reserved | CWR, ECE, URG, ACK, PSH, RST, SYN, FIN |
| Window | 16 b | Receive window for flow control |
| Checksum | 16 b | Header + data + IP pseudo-header |
| Urgent pointer | 16 b | Rarely used |
| Options | 0-40 B | MSS, Window Scale, SACK, Timestamps (12 B on the wire, common on Linux) |

### UDP Header (8 B)

Source port (16 b), Destination port (16 b), Length (16 b, header + data), Checksum (16 b). The checksum is optional over IPv4 (0 = not computed) and generally mandatory over IPv6. Both TCP and UDP checksums include a **pseudo-header** (source/destination IP, protocol, length), which is why NAT must update them.

## Worked Example: Overhead of a 1 KB HTTP Payload

Assume 1 KB = 1024 B of HTTP (request line + headers + body all count as TCP payload), IPv4, Ethernet II, no TCP options. 1024 B < 1460 B MSS, so it fits in one segment.

```
TCP header       20 B
IPv4 header      20 B
Ethernet header  14 B
FCS               4 B
-------------------------
Overhead         58 B    Frame = 1024 + 58 = 1082 B
```

| What is counted | Bytes on link | Efficiency (payload / total) |
|-----------------|---------------|------------------------------|
| Frame only (Dst MAC to FCS) | 1082 | 1024 / 1082 = **94.64%** |
| Frame + preamble/SFD (8) + IFG (12) | 1102 | 1024 / 1102 = **92.92%** |
| Frame only, with TCP Timestamps (+12 B) | 1094 | 1024 / 1094 = 93.60% |
| Full-size segment, 1460 B payload, frame only | 1518 | 1460 / 1518 = 96.18% |
| Full-size segment, 1460 B, + preamble/SFD + IFG | 1538 | 1460 / 1538 = 94.93% |

Not included: the handshake, ACKs flowing back, and TLS record overhead for HTTPS. HTTP headers are inside the 1024 B (TCP sees them as payload), so the useful body is smaller still. Small packets are much worse: a pure ACK (14 + 20 + 20 + 4 = 58 B) is padded to the 64-byte minimum frame.

## MTU, MSS and Fragmentation

### MTU vs MSS
- **MTU**: largest IP packet a link can carry (header included, Ethernet header/FCS excluded). Ethernet: 1500 B. PPPoE: 1492 B. Jumbo frames: commonly 9000 B (non-standard, LAN only).
- **MSS**: largest TCP payload per segment. MSS = MTU - IP header - TCP header = 1500 - 20 - 20 = **1460** (IPv4) or 1500 - 40 - 20 = 1440 (IPv6). Each side announces its MSS in the SYN; if absent, IPv4 assumes 536 B.
- TCP options eat into the MSS: with Timestamps, each full segment carries 1460 - 12 = 1448 B of data.
- Tunnels add headers and shrink the inner MTU (e.g., GRE over IPv4 adds 24 B, so 1476; VXLAN adds 50 B).

### IPv4 Fragmentation
A router whose outgoing link MTU is smaller than the packet (and DF = 0) splits it. Every fragment gets its own IP header; the destination host (never an intermediate router) reassembles.

| Field | Role |
|-------|------|
| Identification (16 b) | Same value in all fragments of one datagram |
| DF (Don't Fragment) | 1 = drop instead of fragmenting, send ICMP "Fragmentation Needed" |
| MF (More Fragments) | 1 on every fragment except the last |
| Fragment Offset (13 b) | Position of this fragment's data in **8-byte units** |

Because offsets count 8-byte units, every fragment except the last must carry a data length that is a multiple of 8.

**Worked example**: a 4000 B datagram (20 B header + 3980 B data, ID = 777) must cross a link with MTU 1500. Max data per fragment = 1500 - 20 = 1480 (1480 / 8 = 185, already a multiple of 8).

| Fragment | Data bytes | Data length | Total Length | Offset field | MF |
|----------|-----------|-------------|--------------|--------------|----|
| 1 | 0-1479 | 1480 | 1500 | 0 | 1 |
| 2 | 1480-2959 | 1480 | 1500 | 1480 / 8 = 185 | 1 |
| 3 | 2960-3979 | 1020 | 1040 | 2960 / 8 = 370 | 0 |

Check: 1480 + 1480 + 1020 = 3980. Cost: two extra 20 B IP headers. If MTU - 20 is not a multiple of 8, round down (MTU 1006: 986 -> 984 B per non-last fragment).

**Why fragmentation is avoided**
- Losing any fragment loses the whole datagram (IP never retransmits fragments), so effective loss rises.
- Only the first fragment carries the TCP/UDP header, so firewalls, NAT and load balancers cannot classify the rest.
- Reassembly needs buffers and timeouts at the receiver and has been a source of attacks (overlapping or tiny fragments).
- TCP avoids it with MSS + PMTUD; UDP protocols keep datagrams small (QUIC requires a path that carries at least 1200-byte UDP payloads).

### Path MTU Discovery (PMTUD)
1. The sender sets **DF = 1** on its packets.
2. A router that cannot forward one returns ICMP Destination Unreachable, **type 3 code 4** ("Fragmentation Needed and DF set"), including the next-hop MTU.
3. The sender lowers its path MTU estimate for that destination (TCP lowers its segment size) and resends.

**PMTUD black hole**: a firewall drops those ICMP messages, so the sender never learns the smaller MTU and large DF packets vanish. Symptom: the TCP handshake and small requests work, but large responses or uploads hang (common with VPNs, PPPoE and other tunnels). Fixes: permit ICMP type 3 code 4 (ICMPv6 type 2), **MSS clamping** on the tunnel router, a lower interface MTU, or packetization-layer probing (Linux `net.ipv4.tcp_mtu_probing`).

```bash
# Find the path MTU: 1472 data + 8 ICMP + 20 IP = 1500. Lower -s/-l until it passes.
ping -M do -s 1472 example.com      # Linux (-M do = set DF)
ping -D -s 1472 example.com         # macOS (-D = set DF)
ping -f -l 1472 example.com         # Windows (-f = set DF, -l = size)
tracepath example.com               # Linux: reports PMTU per hop

# MSS clamping on a Linux router (rewrite MSS in forwarded SYNs to fit the path MTU)
iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
```

### IPv6 Differences
- **Routers never fragment.** Too-big packets are dropped and ICMPv6 **Packet Too Big** (type 2) is returned, so PMTUD is mandatory and blocking ICMPv6 breaks IPv6.
- Only the source may fragment, using a Fragment extension header (8 B).
- Every IPv6 link must support an MTU of at least **1280 B**.

## What Changes Hop by Hop

```
 Host A                R1                       R2                 Server B
 192.0.2.10   192.0.2.1 | 203.0.113.1   203.0.113.2 | 198.51.100.1   198.51.100.7
 MAC A        MAC R1a   | MAC R1b       MAC R2a     | MAC R2b        MAC B
    |------ hop 1 ------|--------- hop 2 -----------|------ hop 3 -------|
```

| Hop | Src MAC | Dst MAC | Src IP | Dst IP | TTL |
|-----|---------|---------|--------|--------|-----|
| A -> R1 | A | R1a | 192.0.2.10 | 198.51.100.7 | 64 |
| R1 -> R2 | R1b | R2a | 192.0.2.10 | 198.51.100.7 | 63 |
| R2 -> B | R2b | B | 192.0.2.10 | 198.51.100.7 | 62 |

Each router decapsulates to L3, looks up the destination IP in its routing table, decrements TTL, recomputes the IPv4 header checksum, then builds a **new** L2 header (source = its outgoing interface MAC, destination = next hop's MAC found via [ARP](./arp.md)) and a new FCS. IP addresses and ports stay the same end to end unless a [NAT](./nat.md) device rewrites them. Switches forward frames without rewriting MACs.

## Common Pitfalls
- Treating MTU (IP packet size, 1500) and frame size (1518) as the same thing.
- Writing fragment offsets in bytes instead of 8-byte units.
- Assuming a router reassembles fragments: only the destination does.
- Blocking all ICMP "for security", which creates PMTUD black holes.
- Leaving "1 KB" ambiguous: say whether you mean 1000 or 1024 B before calculating.

## Interview Questions

1. **Q: What are encapsulation and decapsulation, and what is the PDU at each layer?**
   **A:** Going down, each layer prepends its header (Ethernet also appends the FCS) to the unit from above; going up, each layer checks and strips its header and hands the payload up. PDUs: data (application), segment/datagram (transport), packet (network), frame (link), bits (physical).

2. **Q: What information is in the Ethernet, IP and TCP headers?**
   **A:** Ethernet: destination and source MAC, EtherType, plus a CRC-32 FCS trailer. IPv4: version, header length, total length, ID/flags/fragment offset, TTL, protocol, header checksum, source and destination IP. TCP: ports, sequence and ack numbers, header length, flags, window, checksum, urgent pointer, options.

3. **Q: How does the receiving stack know where to send each payload?**
   **A:** Demultiplexing keys: EtherType (0x0800 = IPv4) selects the network protocol, the IP Protocol field (6 = TCP, 17 = UDP) selects the transport, and the destination port (together with the rest of the 5-tuple for TCP) selects the socket.

4. **Q: How does MTU affect fragmentation?**
   **A:** If an IPv4 packet is larger than the next link's MTU and DF is clear, the router fragments it; if DF is set, it drops it and returns ICMP Fragmentation Needed. In IPv6 routers always drop and send Packet Too Big; only the source can fragment.

5. **Q: Why is the typical TCP MSS 1460?**
   **A:** Ethernet MTU 1500 minus a 20 B IPv4 header minus a 20 B TCP header. With IPv6 it is 1440, and TCP options such as Timestamps reduce the data per segment further (1448).

6. **Q: Which fields make fragmentation and reassembly work?**
   **A:** Identification groups the fragments, MF marks all but the last, and Fragment Offset (in 8-byte units) places each fragment's data. The destination reassembles once it has the MF = 0 fragment and every gap is filled, or discards everything on timeout.

7. **Q: Why is IP fragmentation considered harmful?**
   **A:** One lost fragment loses the whole datagram, non-first fragments lack port numbers so middleboxes cannot filter or NAT them properly, and reassembly costs receiver memory and has been exploited in attacks.

8. **Q: What is Path MTU Discovery and what is a PMTUD black hole?**
   **A:** The sender sets DF and shrinks its packets when routers return ICMP Fragmentation Needed / Packet Too Big. If a firewall drops that ICMP, big packets disappear silently: connections open and small requests work, but large transfers hang. Fix by allowing the ICMP, clamping MSS, or probing.

9. **Q: What changes in a packet at each router hop, and what stays the same?**
   **A:** The L2 header and FCS are rebuilt (new source and destination MAC each hop), TTL is decremented and the IPv4 checksum recomputed. Source/destination IP and ports stay the same unless NAT is involved.

10. **Q: Compute the efficiency of sending 1 KB of HTTP data in one Ethernet frame.**
    **A:** Overhead = 20 (TCP) + 20 (IP) + 14 (Ethernet) + 4 (FCS) = 58 B, so the frame is 1082 B and efficiency 1024 / 1082 = 94.6%. Counting preamble/SFD and the inter-frame gap (20 B more) it is 1024 / 1102 = 92.9%.

11. **Q: Fragment a 4000 B IPv4 datagram (20 B header) for MTU 1500.**
    **A:** Three fragments carrying 1480, 1480 and 1020 data bytes, with total lengths 1500, 1500, 1040, offsets 0, 185, 370, and MF = 1, 1, 0.

12. **Q: Why is a TCP ACK frame padded on Ethernet?**
    **A:** A pure ACK is 14 + 20 + 20 + 4 = 58 B, below the 64-byte minimum Ethernet frame, so the payload is padded to reach 64 B.

## Related Topics
- [OSI Model](./osi-model.md) - the layers these headers belong to
- [TCP/IP Model](./tcp-ip-model.md) - practical 4-layer stack used on the Internet
- [TCP vs UDP](./tcp-vs-udp.md) - transport protocols whose headers are shown here
- [NAT Working](./nat.md) - the case where IP addresses and ports do change in transit
- [ARP](./arp.md) - how routers learn the next-hop MAC when rewriting L2 headers
