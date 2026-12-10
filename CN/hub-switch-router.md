# Hub vs Switch vs Router

Brief: Network devices are classified by the OSI layer at which they make forwarding decisions. A hub (L1) blindly repeats bits, a switch (L2) forwards frames using a learned MAC table, and a router (L3) forwards IP packets between networks using longest prefix match. Modern LANs use switches and routers (often combined in one box); hubs are obsolete.

## Detailed Theory

### Devices at a Glance

| Device | Layer | Decides using | What it does | Collision domains | Broadcast domains |
|--------|-------|---------------|--------------|-------------------|-------------------|
| **Repeater** | L1 | Nothing (raw signal) | Regenerates a signal to extend cable distance; 2 ports | Does not split | Does not split |
| **Hub** | L1 | Nothing | Multiport repeater: bits in on one port go out all other ports | 1 for all ports | 1 |
| **Bridge** | L2 | MAC address | Connects two (or a few) segments, filters frames by MAC; historically software-based | 1 per port | 1 |
| **Switch** | L2 | MAC address | Multiport bridge in hardware (ASICs); forwards a frame only to the port of the destination | 1 per port | 1 per VLAN |
| **Wireless AP** | L2 | MAC address | Bridges 802.11 wireless clients onto wired Ethernet; clients share the radio channel (CSMA/CA) | Radio channel is shared | Same as wired VLAN |
| **Router** | L3 | IP address | Forwards packets between different networks; also NAT, ACLs, DHCP relay, routing protocols | 1 per interface | 1 per interface |
| **L3 switch** | L2 + L3 | MAC and IP | Switch that also routes between VLANs in hardware | 1 per port | 1 per VLAN |
| **Modem** | L1 | Nothing | MOdulator-DEModulator: converts digital data to a signal for the access line (DSL, cable/DOCSIS) and back | N/A | N/A |
| **Gateway** | L3 to L7 | Depends | (a) "Default gateway" = the router a host sends off-subnet traffic to; (b) a device translating between different protocols | N/A | N/A |

A home "Wi-Fi router" is several devices in one box: router + NAT + DHCP server + small switch + access point + firewall, and sometimes a modem.

### Collision Domain vs Broadcast Domain
- **Collision domain**: set of devices sharing a half-duplex medium, where two simultaneous transmissions collide (handled by CSMA/CD, see [MAC Protocols](./mac-protocols.md)). Hubs and repeaters extend it; bridges, switches and routers split it (every port is its own).
- **Broadcast domain**: set of devices that receive an L2 broadcast (destination `FF:FF:FF:FF:FF:FF`), e.g. ARP requests and DHCP Discover. Switches forward broadcasts (within a VLAN); routers do not, so each router interface is a separate broadcast domain.

### Worked Example: Counting Domains

```
                  [Router R1]
                 /           \
             Gi0/0           Gi0/1
               |               |
          [Switch S1]      [Switch S2]
          /  |   |   \       |   |   |
       PC1 PC2  PC3  [Hub]  PC6 PC7 PC8
                     /   \
                   PC4   PC5
```

- **Collision domains = 9**: S1 has 4 device ports (PC1, PC2, PC3, Hub+PC4+PC5 as one) = 4; S1-R1 link = 1; S2 has 3 device ports = 3; S2-R1 link = 1. Total 4 + 1 + 3 + 1 = 9. The hub does not split, so PC4, PC5 and the S1 port connecting the hub share one domain.
- **Broadcast domains = 2**: one per router interface (no VLANs configured).
- If S1 were split into two VLANs, broadcast domains would increase (each VLAN is its own broadcast domain); collision domain count would not change.

### How a Hub Works
- Receives an electrical signal on one port, regenerates it and repeats it out every other port. No addressing, no buffering.
- All ports share one collision domain and must run half duplex with CSMA/CD.
- Bandwidth is shared: a 10 Mbps hub with 10 busy hosts gives each roughly a tenth of 10 Mbps, minus collision losses.
- Every host sees every frame, which is also a security problem (easy sniffing).

### How a Switch Works: Learn, Flood, Forward, Filter
For every frame arriving on port P:
1. **Learn**: record `source MAC -> port P` in the MAC table (also called CAM table) and reset that entry's age timer.
2. **Look up the destination MAC**:
   - Broadcast (or multicast without IGMP snooping): **flood** out all ports in the VLAN except P.
   - Unknown unicast (not in the table): **flood** out all ports in the VLAN except P.
   - Known, on a different port: **forward** out only that port.
   - Known, on port P itself: **filter** (drop); the destination is on the same segment.

Walkthrough (MAC table starts empty; A on port 1, B on port 2, C on port 3):

| Step | Frame | Learned | Action | MAC table after |
|------|-------|---------|--------|-----------------|
| 1 | A -> B | A = port 1 | B unknown: flood to ports 2, 3 | A:1 |
| 2 | B -> A | B = port 2 | A known: forward to port 1 only | A:1, B:2 |
| 3 | C -> FF:FF:FF:FF:FF:FF (ARP request) | C = port 3 | Broadcast: flood to ports 1, 2 | A:1, B:2, C:3 |
| 4 | A -> C | (refresh A) | C known: forward to port 3 only | A:1, B:2, C:3 |

- **Aging**: entries not refreshed within the aging time are removed (IEEE 802.1D and Cisco default: 300 seconds). This handles hosts that move or go away; a moved host is relearned as soon as it sends a frame.
- **MAC table full**: new addresses cannot be learned, so frames to them are flooded like a hub. Attackers exploit this (**MAC flooding / CAM overflow**) to sniff traffic; mitigated with port security (limit MACs per port).
- **Switching methods**: store-and-forward (receive the whole frame, check FCS, then forward; drops corrupt frames), cut-through (start forwarding after reading the destination MAC; lowest latency, forwards corrupt frames), fragment-free (wait for the first 64 bytes, the minimum frame size, to filter collision fragments).
- **Loops**: Ethernet frames have no TTL, so a loop between switches makes broadcasts circulate forever (**broadcast storm**) and MAC tables flap. **Spanning Tree Protocol (STP, IEEE 802.1D)** blocks redundant links to make the topology loop-free.

### Why Switches Eliminated Collisions
- **Microsegmentation**: each host gets its own switch port, so each collision domain contains only the host and the switch port.
- **Full duplex**: with a dedicated link, transmit and receive use separate paths at the same time, so CSMA/CD is disabled and collisions cannot happen.
- **Buffering**: if two hosts send to the same output port at once, the switch queues one frame instead of letting them collide (excess load causes queuing or drops, not collisions).
- **Dedicated bandwidth**: every port gets full link speed instead of sharing one medium.

### VLANs (Brief)
- A **VLAN** splits one physical switch into multiple logical L2 networks; each VLAN is a separate broadcast domain (usually one IP subnet per VLAN).
- **IEEE 802.1Q** inserts a 4-byte tag into the Ethernet frame containing a 12-bit VLAN ID (4096 values; 0 and 4095 reserved, so 1-4094 usable).
- **Access port**: belongs to one VLAN, frames untagged (end hosts). **Trunk port**: carries many VLANs with tags (switch-to-switch, switch-to-router).
- Traffic between VLANs must be routed: by a router (router-on-a-stick with subinterfaces on a trunk) or an L3 switch.

### How a Router Forwards a Packet
1. Accept the frame only if the destination MAC is its own interface MAC (or broadcast/multicast it listens to); strip the L2 header.
2. Validate the IP header; decrement **TTL** (IPv6: Hop Limit). If it reaches 0, drop and send ICMP Time Exceeded (this is what traceroute relies on). IPv4 header checksum is recomputed because TTL changed.
3. Look up the destination IP in the routing table using **longest prefix match** to find the next hop and egress interface.
4. Resolve the next hop's MAC via ARP (cached), build a **new L2 header**: source MAC = egress interface, destination MAC = next hop.
5. Transmit. Source and destination IP stay the same end to end (unless NAT rewrites them).

**Longest prefix match example**:
```
Routing table                     Destination    Matches               Chosen
0.0.0.0/0     via 203.0.113.1     10.1.2.7       /0, /8, /16, /24      10.1.2.0/24
10.0.0.0/8    via 10.255.0.1      10.1.9.9       /0, /8, /16           10.1.0.0/16
10.1.0.0/16   via 10.1.255.1      10.200.0.1     /0, /8                10.0.0.0/8
10.1.2.0/24   directly connected  8.8.8.8        /0 only               default route
```
The most specific (longest) matching prefix wins, regardless of table order. Details in [Routing Algorithms & Protocols](./routing-algorithms-protocols.md).

**L2 header rewritten each hop, L3 header unchanged**:
```
Host A ------- R1 ------- R2 ------- Host B
      link 1        link 2      link 3

link 1: src MAC = A          dst MAC = R1(left)  | src IP = A, dst IP = B, TTL 64
link 2: src MAC = R1(right)  dst MAC = R2(left)  | src IP = A, dst IP = B, TTL 63
link 3: src MAC = R2(right)  dst MAC = B         | src IP = A, dst IP = B, TTL 62
```

### Router vs Layer 3 Switch

| Aspect | Router | L3 switch |
|--------|--------|-----------|
| Main job | Connect different networks, especially LAN to WAN/Internet | Fast inter-VLAN routing inside a campus or data center |
| Forwarding | Traditionally CPU/software; high-end routers use hardware | Hardware (ASIC/TCAM) at line rate |
| Interfaces | Few; varied types (Ethernet plus WAN interfaces such as DSL, LTE, and historically serial) | Many Ethernet ports (high port density) |
| Features | Usually richer: NAT, IPsec VPN, firewalling, WAN QoS/shaping, full Internet BGP tables | Typically basic routing (static, OSPF); NAT/VPN limited or absent; smaller route tables |
| Cost per port | Higher | Lower |
| Typical placement | Internet/WAN edge, branch office | Distribution/core layer, data-center leaf/spine |

The line is blurry on modern hardware; the practical rule is L3 switch inside the LAN, router at the edge.

### Where Each Device Sits
```
Internet
   |
[Modem/ONT] -- converts the access-line signal
   |
[Router + NAT + firewall] -- default gateway, separates LAN from WAN
   |
[L3/core switch] -- inter-VLAN routing
   |            \
[Access switch] [Access switch]
  |   |   |          |      \
 PCs  printer      PCs     [Wireless AP] ... laptops, phones
```

## Comparison: Hub vs Switch vs Router

| Feature | Hub | Switch | Router |
|---------|-----|--------|--------|
| OSI layer | 1 (Physical) | 2 (Data Link) | 3 (Network) |
| Unit handled | Bits | Frames | Packets |
| Address used | None | MAC | IP |
| Forwarding | Out every port | Out the destination port (flood if unknown) | Out the best-route interface |
| Duplex | Half | Full | Full |
| Collision domains | One shared | One per port | One per interface |
| Broadcast domains | One | One per VLAN | One per interface (stops broadcasts) |
| Table kept | None | MAC table | Routing table + ARP cache |
| Connects | Hosts in one segment | Hosts in one LAN | Different networks |
| Status today | Obsolete | Standard in every LAN | Standard at every network boundary |

## Common Pitfalls
- Saying a switch "stops broadcasts": it forwards them within a VLAN; only routers (or VLAN separation) stop them.
- Thinking IP addresses change at each hop: MAC addresses change per hop; IPs change only with NAT.
- Counting the hub's ports as separate collision domains: everything on a hub is one collision domain.
- Forgetting that wireless is a shared medium: an AP behaves more like a hub than a switch for airtime.

## Interview Questions

1. **Q: What is the difference between a hub, a switch and a router?**
   **A:** A hub (L1) repeats incoming bits out every port with no addressing. A switch (L2) learns which MAC address lives on which port and forwards each frame only where it needs to go. A router (L3) forwards IP packets between different networks using a routing table and separates broadcast domains.

2. **Q: Why do switches reduce (in fact eliminate) collisions?**
   **A:** Each port is its own collision domain (microsegmentation), and with one host per port the link runs full duplex, so transmit and receive never share the medium and CSMA/CD is turned off. Frames contending for the same output port are buffered rather than colliding.

3. **Q: How does a switch build its MAC table, and what does it do with an unknown destination?**
   **A:** It learns the source MAC of every incoming frame against the arrival port and ages out idle entries (300 s default). Frames to an unknown unicast MAC, and broadcasts, are flooded to all other ports in the VLAN; the reply teaches the switch the missing entry.

4. **Q: Router vs Layer 3 switch?**
   **A:** Both route at L3. An L3 switch routes between VLANs in hardware at line rate with many Ethernet ports, but usually has limited NAT, VPN and WAN features. A router has fewer, more varied interfaces and richer edge features (NAT, IPsec, firewalling, full BGP tables), so it sits at the WAN/Internet edge.

5. **Q: What changes in a packet as it passes through a router?**
   **A:** The L2 header is replaced (new source MAC = router's egress interface, new destination MAC = next hop), TTL is decremented and the IPv4 header checksum recomputed. Source and destination IP addresses are unchanged unless NAT is applied.

6. **Q: What is longest prefix match?**
   **A:** When several routes match a destination, the router picks the one with the longest subnet mask (most specific). For 10.1.2.7 with routes /0, /8, /16 and /24 covering it, the /24 wins; the default route /0 is used only when nothing else matches.

7. **Q: Collision domain vs broadcast domain?**
   **A:** A collision domain is where simultaneous transmissions collide on a shared half-duplex medium; every switch or router port splits it. A broadcast domain is everyone reached by an L2 broadcast; only routers (or VLANs) split it.

8. **Q: What is a VLAN and why use it?**
   **A:** A VLAN logically divides one switch infrastructure into separate L2 networks using 802.1Q tags (12-bit VLAN ID). It limits broadcast domains, isolates groups (e.g. guests vs finance) and allows flexible grouping regardless of physical location; inter-VLAN traffic must go through an L3 device.

9. **Q: What happens when a switch's MAC table overflows?**
   **A:** It cannot learn new addresses, so traffic to unlearned MACs is flooded out all ports, effectively turning the switch into a hub. MAC flooding attacks use this to sniff traffic; port security limits the number of MACs per port.

10. **Q: Why are switching loops dangerous and how are they prevented?**
    **A:** Ethernet frames carry no TTL, so broadcasts in a loop circulate and multiply forever (broadcast storm), saturating links and corrupting MAC tables. STP blocks redundant links to keep one loop-free path and unblocks them if the active path fails.

11. **Q: Bridge vs switch?**
    **A:** Functionally the same (L2 forwarding by MAC). A bridge historically had few ports and forwarded in software; a switch is a high-port-count bridge with hardware forwarding and features like VLANs.

12. **Q: What is a default gateway?**
    **A:** The IP address of the router interface on the local subnet that a host sends all traffic for off-subnet destinations to. The host ARPs for the gateway's MAC and puts it as the frame's destination MAC while keeping the final destination IP in the packet.

## Related Topics
- [OSI Model](./osi-model.md) - layers each device operates at
- [ARP](./arp.md) - how routers and hosts find next-hop MAC addresses
- [MAC Protocols](./mac-protocols.md) - CSMA/CD on hubs, CSMA/CA on Wi-Fi
- [Routing Algorithms & Protocols](./routing-algorithms-protocols.md) - how routing tables are built
- [Network Topologies](./network-topologies.md) - how these devices are arranged
