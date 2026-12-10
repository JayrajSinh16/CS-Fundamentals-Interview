# LAN vs WAN

Brief: Networks are classified by geographic scope: a LAN covers a home, floor or building and is owned by one organization, while a WAN spans cities or continents over links leased from carriers or the public Internet. LANs are fast, cheap per bit and low-latency; WAN bandwidth is expensive, latency is dominated by distance, and QoS is only as good as the provider's SLA. Branch LANs are typically joined by MPLS, Internet VPNs or SD-WAN.

## Detailed Theory

### Network Types by Scope

| Type | Full name | Typical scope (approximate) | Ownership | Example technologies |
|------|-----------|-----------------------------|-----------|----------------------|
| **PAN** | Personal Area Network | Around one person, ~10 m | Individual | Bluetooth, USB, NFC |
| **LAN** | Local Area Network | Room, floor, building | One organization/household | Ethernet (IEEE 802.3), Wi-Fi |
| **WLAN** | Wireless LAN | Same as LAN, over radio | Same as LAN | Wi-Fi (IEEE 802.11) |
| **CAN** | Campus Area Network | Several buildings on one site (university, corporate campus) | One organization | Ethernet over fiber between buildings |
| **MAN** | Metropolitan Area Network | A city, tens of km | Carrier, city or large organization | Metro Ethernet, fiber rings, cable TV networks |
| **WAN** | Wide Area Network | Countries, continents | Carriers/ISPs (leased by customers) | Leased lines, MPLS, Internet + VPN, SD-WAN, 4G/5G |

- The **Internet** is the largest WAN: a network of networks run by many independent providers.
- "SAN" usually means **Storage** Area Network (Fibre Channel, iSCSI), not a scope category; do not confuse it with CAN.

### LAN Technologies
- **Ethernet (IEEE 802.3)**: switched, full duplex. Twisted-pair copper runs are limited to 100 m (10/100/1000BASE-T); fiber for longer runs and higher speeds (10, 25, 40, 100 Gbps and beyond in data centers).
- **Wi-Fi (IEEE 802.11)**: shared half-duplex radio medium using CSMA/CA; generations Wi-Fi 4 (802.11n), Wi-Fi 5 (802.11ac), Wi-Fi 6/6E (802.11ax), Wi-Fi 7 (802.11be); bands 2.4, 5 and 6 GHz. Real throughput is well below the advertised PHY rate because airtime is shared and there is protocol overhead.
- **VLANs (IEEE 802.1Q)**: split one physical LAN into separate broadcast domains (e.g. staff, guest, VoIP), routed between at an L3 switch or router. See [Hub vs Switch vs Router](./hub-switch-router.md).
- Typical LAN plumbing: private IPv4 addresses (RFC 1918: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16) handed out by [DHCP](./dhcp.md), [ARP](./arp.md) inside the broadcast domain, [NAT](./nat.md) at the edge to reach the Internet.

### WAN Technologies

| Technology | What it is | Strengths | Weaknesses |
|------------|-----------|-----------|------------|
| **Leased line** | Dedicated point-to-point circuit rented from a carrier (classic T1 = 1.544 Mbps, E1 = 2.048 Mbps; today Ethernet private lines) | Guaranteed bandwidth, private, predictable latency | Expensive, point-to-point only (full mesh of sites gets costly), long lead times |
| **MPLS** | Carrier network that forwards packets by short labels instead of IP lookups; sold as a private L3 VPN connecting all sites | Any-to-any private connectivity, QoS classes, SLA on latency/jitter/loss/uptime, traffic engineering | Expensive per Mbps, slow to provision, single-carrier lock-in, not encrypted, cloud traffic usually backhauled through a data center |
| **Broadband Internet + VPN** | Cheap DSL/cable/fiber Internet at each site with IPsec tunnels between them | Low cost, quick to deploy, encrypted | Best effort: no end-to-end SLA, variable latency and loss |
| **SD-WAN** | Software overlay that bonds several transports (MPLS, broadband, LTE/5G) with central control and application-aware path selection | Uses cheap links actively, steers traffic by measured latency/jitter/loss, local Internet breakout, zero-touch branch setup | Overlay over best-effort links still lacks a hard end-to-end guarantee; vendor-specific |
| **4G/5G cellular** | Mobile network as a site's primary or backup WAN link | Fast to deploy, no cabling, good failover | Variable latency and throughput, data caps/cost |
| **Satellite** | GEO (~35,786 km altitude) or LEO constellations | Reaches remote sites | GEO adds roughly 0.5 s RTT from distance alone; LEO is much lower |

Legacy WANs you may hear about: dial-up and ISDN (circuit switched), X.25, Frame Relay and ATM (packet/cell switched, replaced by MPLS and Ethernet).

**MPLS in one paragraph**: the provider edge router classifies an incoming packet and pushes a 4-byte MPLS header (20-bit label, 3 traffic-class bits, bottom-of-stack bit, 8-bit TTL). Core routers swap labels along a pre-established label-switched path, and the label is popped at (or just before) the egress edge. Customer routes are kept in separate VRFs so customers can even use overlapping private addresses (BGP/MPLS IP VPN, RFC 4364). Separation is logical, not cryptographic.

### LAN vs WAN Differences

| Aspect | LAN | WAN |
|--------|-----|-----|
| Scope | Building/campus | Cities to continents |
| Ownership | Owned and operated by the organization | Leased from carriers/ISPs or the public Internet |
| Bandwidth | 1-100 Gbps per port is cheap | Costly; per-site links commonly Mbps to a few Gbps |
| Latency | Typically well under 1 ms | Milliseconds to hundreds of ms; light in fiber travels ~200 km per ms, so 1,000 km adds ~5 ms one way |
| Error rates | Very low (short links, controlled environment) | Higher end-to-end loss from more hops, congestion and long or wireless links |
| Cost model | Mostly one-time equipment cost (capex) | Recurring monthly charges (opex) |
| QoS control | Full: you mark and queue traffic end to end (DSCP, 802.1p) | Only what the provider sells (MPLS classes); the public Internet is best effort and generally ignores your DSCP markings |
| Congestion | Rare; links are oversized | Common at access links and peering points |
| Typical devices | Switches, access points | Routers, modems/ONTs, CPE, VPN gateways |
| Security | Inside the trust boundary (still segment it) | Crosses third-party networks: encrypt (IPsec/TLS) |

## Practical Example: Site-to-Site VPN Between Branch LANs

```
   Branch LAN 10.2.0.0/24                                       HQ LAN 10.1.0.0/16
 [PC 10.2.0.5]--[switch]--[Branch VPN gw]                [HQ VPN gw]--[switch]--[Server 10.1.0.10]
                          public 203.0.113.10            public 198.51.100.20
                                 \                              /
                                  \========= IPsec tunnel =====/
                                         over the Internet

 Packet on the Internet (IPsec ESP, tunnel mode):
 +---------------------------------+-----+---------------------------------------------+
 | Outer IP: 203.0.113.10 ->       | ESP | Encrypted: inner IP 10.2.0.5 -> 10.1.0.10   |
 |           198.51.100.20         | hdr | + TCP/UDP + payload                         |
 +---------------------------------+-----+---------------------------------------------+
```
1. PC sends to 10.1.0.10; its default gateway (branch router/VPN gateway) has a route saying 10.1.0.0/16 goes into the tunnel.
2. The gateway encrypts the whole original packet and wraps it in a new IP header between the two public addresses.
3. Internet routers see only public-to-public ESP traffic; the HQ gateway decrypts and forwards the inner packet onto the HQ LAN.
4. To hosts it looks like ordinary routing between two private subnets.

Design notes: the two sites' subnets must not overlap (or NAT is needed); encapsulation adds tens of bytes per packet, so MTU/MSS adjustments (MSS clamping) are common; the tunnel is only as reliable as each site's Internet link. Details in [VPN Basics](./vpn.md).

## SD-WAN vs MPLS

| Aspect | MPLS | SD-WAN |
|--------|------|--------|
| Transport | One carrier's private network | Any mix: broadband, MPLS, LTE/5G |
| Cost | High per Mbps | Lower; uses commodity Internet links |
| Performance guarantee | Contractual SLA (latency, jitter, loss, uptime) | Best effort per link; quality managed by steering traffic across links |
| Path selection | Fixed by provider routing | Per application, based on live measurements |
| Security | Private but unencrypted | Encrypted tunnels (typically IPsec) |
| Cloud/SaaS access | Usually backhauled to HQ/DC, adding latency | Direct local Internet breakout |
| Provisioning | Often weeks to months per new circuit | Fast once Internet links exist; zero-touch device setup |
| Management | Per-device / provider-managed | Central controller and policies |
| Resilience | Depends on one carrier | Multiple active links from different providers |

Common real-world answer: **hybrid** - keep a small MPLS link for latency-sensitive traffic (voice, transactions) and use SD-WAN to add cheaper Internet links for bulk and SaaS traffic, with automatic failover.

## Worked Example: Why LAN Apps Feel Slow Over a WAN

An application makes 100 sequential request/response round trips (common for chatty file-sharing or database protocols).

| | Branch on the same LAN | Branch 3,000 km away |
|--|------------------------|----------------------|
| One-way propagation | Negligible | 3,000 km / 200,000 km/s = 15 ms |
| RTT | ~0.5 ms (typical, mostly host stack and switching) | 2 x 15 = 30 ms from propagation alone (real paths are longer) |
| 100 sequential round trips | 100 x 0.5 ms = 50 ms | 100 x 30 ms = **3 s** |

Upgrading the WAN link from 100 Mbps to 1 Gbps barely changes the 3 s because the time is spent waiting on round trips, not transmitting bits. Fixes reduce round trips or distance: batch/pipeline requests, cache or replicate data at the branch, use WAN optimization (compression, deduplication, protocol acceleration), or move the service closer (regional servers, [CDN](./cdn.md)).

## Common Pitfalls
- Assuming more WAN bandwidth fixes slowness: latency-bound workloads need fewer round trips or shorter paths.
- Assuming MPLS is secure because it is "private": it is unencrypted.
- Marking traffic with DSCP and expecting the Internet to honor it.
- Overlapping RFC 1918 subnets at different sites (e.g. every branch using 192.168.1.0/24) breaks site-to-site routing.
- Treating Wi-Fi like switched Ethernet: it is a shared, half-duplex medium.

## Interview Questions

1. **Q: What are the main differences between a LAN and a WAN?**
   **A:** A LAN covers a small area, is owned by one organization, and offers high bandwidth with sub-millisecond latency at low cost. A WAN spans large distances over carrier or Internet links, so bandwidth is expensive and recurring, latency is higher (dominated by distance), and control over QoS depends on the provider.

2. **Q: How do QoS and reliability differ between LAN and WAN?**
   **A:** In a LAN you control every switch, so you can mark and prioritize traffic end to end, and links are rarely congested. Across a WAN you only get the QoS your provider guarantees (MPLS classes with SLAs); the public Internet is best effort, generally ignores DSCP, and has more variable loss and latency.

3. **Q: What are the cost/performance trade-offs between leased lines, MPLS, Internet VPN and SD-WAN?**
   **A:** Leased lines and MPLS cost more but give predictable performance with SLAs; Internet VPN is cheap and encrypted but best effort; SD-WAN uses multiple cheap links, steers each application to the best one and fails over automatically, which is usually good enough for most traffic at lower cost.

4. **Q: What is MPLS and why do enterprises use it?**
   **A:** MPLS forwards packets along pre-established paths using short labels pushed by the provider edge. Enterprises buy MPLS L3 VPNs for private any-to-any site connectivity with QoS classes and contractual latency, jitter and uptime guarantees.

5. **Q: How does a site-to-site VPN connect two branch LANs?**
   **A:** Each site's gateway has a route sending the other site's subnet into an IPsec tunnel. The original private packet is encrypted and encapsulated in a new IP header between the gateways' public IPs, carried over the Internet, then decrypted and forwarded at the far end.

6. **Q: Is MPLS encrypted?**
   **A:** No. MPLS VPNs separate customers with labels and VRFs, which is logical isolation; traffic is readable inside the carrier network. Organizations that need confidentiality run IPsec or TLS over MPLS.

7. **Q: Why is WAN latency higher than LAN latency even with high-bandwidth links?**
   **A:** Latency over long distances is dominated by propagation delay (~5 microseconds per km in fiber), plus more router hops and queuing. Bandwidth does not shorten the path: 1,000 km of fiber adds about 5 ms one way regardless of link speed.

8. **Q: What is SD-WAN and how does it differ from MPLS?**
   **A:** SD-WAN is a centrally managed overlay that builds encrypted tunnels over any mix of transports and picks a path per application based on measured latency, jitter and loss. MPLS is a single provider's private network with SLAs but higher cost, slower provisioning and typically backhauled cloud traffic.

9. **Q: Give examples of PAN, CAN and MAN.**
   **A:** PAN: a phone connected to earbuds over Bluetooth. CAN: a university's buildings linked by fiber. MAN: a city-wide metro Ethernet or fiber ring connecting offices across a city.

10. **Q: Is the Internet a WAN?**
    **A:** Yes, the largest one, but no single organization owns it: it is a network of independently operated networks (autonomous systems) interconnected by BGP.

11. **Q: Why is Wi-Fi throughput lower than the advertised speed?**
    **A:** The advertised figure is the PHY rate. Wi-Fi is half duplex and all clients on a channel share airtime with CSMA/CA, and there is protocol overhead, interference and rate adaptation for distant clients.

## Related Topics
- [VPN Basics](./vpn.md) - IPsec and site-to-site tunnels in depth
- [Network Topologies](./network-topologies.md) - hub-and-spoke vs mesh WAN designs
- [Latency, Bandwidth, Throughput](./latency-bandwidth-throughput.md) - why distance dominates WAN latency
- [Routing Algorithms & Protocols](./routing-algorithms-protocols.md) - BGP and OSPF across WANs
- [NAT](./nat.md) - how LANs with private addresses reach the Internet
