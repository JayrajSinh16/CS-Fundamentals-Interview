# ARP

Brief: Address Resolution Protocol (ARP) maps an IPv4 address to a MAC address within a single broadcast domain (LAN/VLAN), so an IP packet can be wrapped in an Ethernet frame. A host broadcasts "who has IP X?", the owner unicasts back its MAC, and the answer is cached. ARP has no authentication, which makes spoofing easy. IPv6 replaces ARP with Neighbor Discovery over ICMPv6.

## Detailed Theory

### Why ARP Exists
- IP routes packets by IP address, but Ethernet and Wi-Fi deliver frames by **MAC address**. Before sending a frame, a host needs the MAC of the **next hop** on the local link.
- ARP messages ride directly inside Ethernet frames (**EtherType 0x0806**), not inside IP. It sits between L2 and L3 and is called "Layer 2.5" in many texts; some models (TCP/IP) list it at the Internet layer, others at the link layer.
- Defined in RFC 826. Works for any L3/L2 pair, but in practice it means IPv4 over Ethernet/Wi-Fi.

### ARP Packet Format (28 bytes for IPv4 over Ethernet)
| Field | Size | Value / meaning |
|-------|------|-----------------|
| Hardware type (HTYPE) | 2 B | 1 = Ethernet |
| Protocol type (PTYPE) | 2 B | 0x0800 = IPv4 |
| Hardware addr length (HLEN) | 1 B | 6 (MAC) |
| Protocol addr length (PLEN) | 1 B | 4 (IPv4) |
| Operation (OPER) | 2 B | 1 = request, 2 = reply (3/4 = RARP request/reply) |
| Sender hardware address (SHA) | 6 B | Sender's MAC |
| Sender protocol address (SPA) | 4 B | Sender's IPv4 |
| Target hardware address (THA) | 6 B | Unknown in a request (all zeros); requester's MAC in a reply |
| Target protocol address (TPA) | 4 B | IPv4 being resolved |

The 14-byte Ethernet header plus 28 bytes of ARP is 42 bytes, which is padded to the 60-byte minimum (64 with FCS) on the wire.

### Resolution Process

#### Step 1: Pick the Next Hop (the Key Point)
```
Packet for destination D
  |
  +-- Is D on my subnet?  (D AND mask) == (my IP AND mask)
  |     yes -> next hop = D itself
  |     no  -> next hop = gateway from the routing table (usually the default gateway)
  |
  +-- Look up the NEXT-HOP IP in the ARP cache (never a remote D)
        hit  -> frame it: dst MAC = next-hop MAC
        miss -> queue the packet, broadcast an ARP request, wait for the reply
```
A host ARPs only for **on-link next hops**, never for a destination it reaches through a gateway (ARP broadcasts do not cross routers). For a remote server it ARPs for the default gateway and sends the frame to the gateway's MAC, while the IP header still carries the remote server's IP.

#### Step 2: Request and Reply
A wants to send a packet to 8.8.8.8 (off-subnet), so it resolves its gateway 192.168.1.1:
```
A: 192.168.1.10              B: 192.168.1.20              GW: 192.168.1.1
   aa:bb:cc:00:00:10            aa:bb:cc:00:00:20            11:22:33:44:55:66
   |                            |                            |
   | ARP Request  (Ethernet dst ff:ff:ff:ff:ff:ff, OPER=1)   |
   | "Who has 192.168.1.1? Tell 192.168.1.10"                |
   |--------------------------->|--------------------------->|
   |                     not my IP: ignore            my IP: cache A's
   |                     (refresh A's entry only      IP->MAC, then reply
   |                      if already cached)
   |                            |                            |
   | ARP Reply  (Ethernet dst aa:bb:cc:00:00:10, OPER=2)     |
   | "192.168.1.1 is at 11:22:33:44:55:66"                   |
   |<--------------------------------------------------------|
   |                                                         |
   | cache 192.168.1.1 -> 11:22:33:44:55:66, send queued packet:
   | Ethernet dst = 11:22:33:44:55:66 | IP dst = 8.8.8.8     |
   |========================================================>|
```
- **Request is broadcast** because the requester does not know the target's MAC. **Reply is unicast** because the target learned the requester's MAC from the request.
- The target also caches the requester's mapping, since it will almost certainly reply to it at L3 too.
- At each router hop, the L2 header (MACs) is rewritten and a new ARP lookup happens on the next link. The IP addresses stay the same end to end (unless NAT is involved).

### ARP Cache
- Avoids a broadcast plus a round trip before every packet. Broadcasts also interrupt every host in the domain, so caching keeps the LAN quiet.
- **Dynamic** entries expire so that changes (replaced NIC, moved IP, failover) are picked up. **Static** entries never expire.
- Linux neighbor states: `INCOMPLETE` (request sent, no reply yet), `REACHABLE` (recently confirmed), `STALE` (still used, but re-verified on next use), `DELAY`/`PROBE` (verifying with unicast ARP), `FAILED` (no answer), `PERMANENT` (static).
- Typical lifetimes (they differ widely):
  - Linux: REACHABLE for a randomized ~15-45 s (base_reachable_time 30 s), then STALE until reused or garbage-collected.
  - macOS: entries age out after 20 minutes (sysctl `net.link.ether.inet.max_age` = 1200 s).
  - Cisco IOS routers: 4 hours by default.
- If no reply arrives after a few retries, the entry goes FAILED and queued packets are dropped. Ping from a Linux host then prints "Destination Host Unreachable" from its own IP.

### Gratuitous ARP
An ARP packet (request or reply, usually broadcast) in which the sender announces its **own** mapping: **SPA = TPA = its own IP**. No reply is expected.
- **Cache update / failover**: when a virtual IP moves to another node (VRRP, HSRP, keepalived, cluster failover) or a NIC is replaced, a gratuitous ARP makes neighbors update their caches immediately, and switches relearn the MAC's port.
- **Duplicate address detection**: if anyone answers for that IP, there is a conflict. Modern address conflict detection first sends an **ARP Probe** with sender IP 0.0.0.0, then announces with gratuitous ARP.

### Proxy ARP
A router answers ARP requests for IPs on **another** network with **its own MAC**, then forwards the traffic.
- Uses: hosts with a missing gateway or too-broad subnet mask (they think a remote IP is local), transparent subnetting, some VPN and mobile-IP setups.
- Downsides: hides misconfiguration, bloats ARP caches (many IPs map to one MAC), and makes "someone else answers for this IP" look normal.
- Linux: `sysctl -w net.ipv4.conf.eth0.proxy_arp=1`.

### RARP (Historic)
- Reverse ARP: a diskless machine broadcasts its MAC and asks "what is my IP?" (OPER 3/4).
- Limitations: it returned only an IP (no mask, gateway or boot file) and needed a RARP server on every segment, because L2 broadcasts do not cross routers.
- Replaced by **BOOTP**, then **DHCP** (which uses UDP and works across routers via relay agents).

### ARP Spoofing / Poisoning
ARP is **stateless and unauthenticated**. Hosts accept replies they never asked for, and the last reply wins. Any host on the same L2 segment can lie.
```
Attacker M (de:ad:be:ef:00:01) sends forged replies, repeated every few seconds:
  to victim 192.168.1.10:   "192.168.1.1  is at de:ad:be:ef:00:01"
  to gateway 192.168.1.1:   "192.168.1.10 is at de:ad:be:ef:00:01"

Result:  victim <-> M <-> gateway
  - M forwards the traffic -> invisible man-in-the-middle (sniff, modify, hijack)
  - M drops it             -> denial of service
```

**Mitigations**
| Control | How it helps |
|---------|--------------|
| DHCP snooping (switch) | Trusted/untrusted ports; blocks rogue DHCP servers; builds a binding table of MAC, IP, VLAN and port from DHCP leases |
| Dynamic ARP Inspection (DAI) | On untrusted ports, drops ARP packets whose sender MAC/IP do not match the DHCP snooping bindings (or static ARP ACLs); rate-limits ARP |
| Static ARP entries | Pin critical mappings (e.g., the gateway); effective but does not scale |
| Port security / 802.1X | Limits who can plug in and which MACs a port accepts |
| Segmentation | Small VLANs, private VLANs, Wi-Fi client isolation shrink the attack surface |
| Monitoring | arpwatch or an IDS alerts on IP-to-MAC changes |
| Encryption (TLS, SSH, IPsec/VPN) | A MITM cannot read or silently modify protected traffic (it can still drop it) |

Example (Cisco IOS) enabling DHCP snooping and DAI on VLAN 10:
```
ip dhcp snooping
ip dhcp snooping vlan 10
ip arp inspection vlan 10
!
interface GigabitEthernet0/1
 description uplink toward router / DHCP server
 ip dhcp snooping trust
 ip arp inspection trust
```

### IPv6: Neighbor Discovery Protocol (NDP)
IPv6 has no ARP and no broadcast. Neighbor Discovery uses **ICMPv6** messages: Router Solicitation (133), Router Advertisement (134), **Neighbor Solicitation (135)**, **Neighbor Advertisement (136)**, Redirect (137).
- **Address resolution**: send an NS to the target's **solicited-node multicast** address, `ff02::1:ff` + the low 24 bits of the target address. The target replies with a unicast NA carrying its MAC.
  ```
  Target:              2001:db8::aabb:ccdd
  Solicited-node:      ff02::1:ffbb:ccdd
  Ethernet multicast:  33:33:ff:bb:cc:dd
  ```
  Only hosts whose addresses end in those 24 bits join that group, so other hosts' NICs normally filter the NS out in hardware. A broadcast, by contrast, interrupts every host.
- **DAD**: before using an address, a host sends an NS for it with source `::`. Any NA means the address is a duplicate.
- **NUD** (Neighbor Unreachability Detection) is built in: reachability is confirmed by upper-layer progress or by unicast NS probes.
- RAs also carry prefixes and the default router, used by SLAAC.
- NDP messages must arrive with hop limit 255, which proves they came from the local link.
- Still spoofable (forged NA, rogue RA). Mitigations: RA Guard, ND inspection / IPv6 snooping on switches. SEND (Secure ND) exists but is rarely deployed.

| | ARP (IPv4) | NDP (IPv6) |
|--|-----------|------------|
| Carried in | Ethernet frame, EtherType 0x0806 | ICMPv6 inside IPv6 |
| Request sent to | Broadcast ff:ff:ff:ff:ff:ff | Solicited-node multicast (33:33:ff:xx:xx:xx) |
| Duplicate detection | Gratuitous ARP / ARP Probe (optional) | DAD (standard) |
| Reachability checks | OS-specific | NUD built into the protocol |
| Router discovery | Not included (DHCP or manual) | RS/RA built in |
| Security add-ons | DAI + DHCP snooping | RA Guard, ND inspection, SEND |

## Practical Examples

### First Ping Triggers ARP
Linux host 192.168.1.10/24 pings its gateway; illustrative output:
```
$ ip neigh show 192.168.1.1
                                   # empty: nothing cached yet
$ ping -c 3 192.168.1.1
64 bytes from 192.168.1.1: icmp_seq=1 ttl=64 time=2.91 ms   # includes ARP resolution
64 bytes from 192.168.1.1: icmp_seq=2 ttl=64 time=0.47 ms   # cached MAC used
64 bytes from 192.168.1.1: icmp_seq=3 ttl=64 time=0.45 ms

$ ip neigh show 192.168.1.1
192.168.1.1 dev eth0 lladdr 11:22:33:44:55:66 REACHABLE
```
Captured on the wire (timestamps trimmed):
```
$ sudo tcpdump -n -e -i eth0 arp
aa:bb:cc:00:00:10 > ff:ff:ff:ff:ff:ff, ethertype ARP (0x0806), length 42: Request who-has 192.168.1.1 tell 192.168.1.10, length 28
11:22:33:44:55:66 > aa:bb:cc:00:00:10, ethertype ARP (0x0806), length 60: Reply 192.168.1.1 is-at 11:22:33:44:55:66, length 28
```
- Pinging a remote IP such as 8.8.8.8 produces the same ARP exchange, but for **192.168.1.1** (the gateway), not for 8.8.8.8.
- Linux queues the packet while resolving. Cisco IOS drops the packet that triggered ARP, which is why the first router ping often shows `.!!!!`.

### Commands
| Task | Linux | macOS | Windows |
|------|-------|-------|---------|
| Show IPv4 cache | `ip neigh show` (legacy `arp -n`) | `arp -an` | `arp -a` |
| Show IPv6 neighbors | `ip -6 neigh show` | `ndp -an` | `netsh interface ipv6 show neighbors` |
| Delete one entry | `sudo ip neigh del 192.168.1.1 dev eth0` | `sudo arp -d 192.168.1.1` | `arp -d 192.168.1.1` (admin) |
| Flush cache | `sudo ip neigh flush dev eth0` | `sudo arp -d -a` | `arp -d *` (admin) |
| Add static entry | `sudo ip neigh replace 192.168.1.1 lladdr 11:22:33:44:55:66 dev eth0 nud permanent` | `sudo arp -s 192.168.1.1 11:22:33:44:55:66` | `arp -s 192.168.1.1 11-22-33-44-55-66` (admin) |
| Watch ARP traffic | `sudo tcpdump -n -e -i eth0 arp` | `sudo tcpdump -n -e -i en0 arp` | Wireshark filter `arp` |

Linux `arping` (iputils) for testing: `sudo arping -D -I eth0 -c 2 192.168.1.50` checks whether an IP is already in use (duplicate address detection mode). `sudo arping -U -I eth0 -c 2 192.168.1.10` sends gratuitous ARP for your own IP.

## Common Pitfalls
- Expecting to see the remote server's MAC in your ARP cache. You will only ever see on-link neighbors and the gateway.
- Stale caches after failover or IP reassignment: traffic goes to the old MAC until the entry expires or a gratuitous ARP arrives. Flush the cache or send gratuitous ARP.
- Duplicate IPs cause intermittent connectivity, because the caches flip between two MACs depending on who replied last.

## Interview Questions

1. **Q: How does ARP work?**
   **A:** When the cache has no entry for the next-hop IP, the host broadcasts an ARP request (EtherType 0x0806) asking who has that IP. Only the owner replies, by unicast, with its MAC. Both sides cache the mapping, and the queued packet is sent in a frame addressed to that MAC.

2. **Q: When you ping 8.8.8.8 from your laptop, which IP does ARP resolve and whose MAC is in the frame?**
   **A:** The destination is off-subnet, so the laptop ARPs for its default gateway and puts the gateway's MAC in the Ethernet header, while the IP header still says 8.8.8.8. Every router repeats this for its next hop, rewriting the MACs but keeping the IPs.

3. **Q: What are the risks of ARP spoofing/poisoning?**
   **A:** Because ARP is unauthenticated and hosts accept unsolicited replies, an attacker on the LAN can map the gateway's IP to its own MAC. It then becomes a man-in-the-middle that can sniff, modify or hijack traffic, or simply drop it (DoS).

4. **Q: How do you defend against ARP spoofing?**
   **A:** On switches: DHCP snooping to build trusted IP-MAC-port bindings, plus Dynamic ARP Inspection to drop ARP packets that contradict them. Also useful: static entries for critical hosts, port security/802.1X, VLAN segmentation, arpwatch monitoring, and end-to-end encryption (TLS, SSH, VPN) so a MITM gains little.

5. **Q: How does the ARP cache help performance, and why do entries expire?**
   **A:** It avoids a broadcast plus a round trip before every packet and keeps broadcast load off every host in the LAN. Entries expire so that changed mappings (replaced NIC, moved IP, failover) are eventually relearned. Static entries trade that flexibility for stability.

6. **Q: What is gratuitous ARP and when is it used?**
   **A:** An unsolicited ARP announcing the sender's own IP-to-MAC mapping (SPA = TPA = own IP). It is used to update neighbors' caches and switch tables after failover or a NIC change (VRRP/HSRP/keepalived), and to detect duplicate IPs, since any answer means a conflict.

7. **Q: What is proxy ARP?**
   **A:** A router replies to ARP requests for addresses on another network with its own MAC, then forwards the traffic. It helps hosts with a missing gateway or wrong mask, but it hides misconfiguration and inflates ARP caches, so it is usually disabled when not needed.

8. **Q: Why is an ARP request broadcast but the reply unicast?**
   **A:** The requester does not know the target's MAC, so it must ask everyone. The target learns the requester's MAC from the request's sender fields, so it can answer directly without disturbing other hosts.

9. **Q: How does IPv6 resolve addresses without ARP?**
   **A:** Neighbor Discovery sends an ICMPv6 Neighbor Solicitation to the target's solicited-node multicast address (ff02::1:ff plus the last 24 bits). The target answers with a Neighbor Advertisement. Using multicast instead of broadcast means only hosts with a matching suffix process the request, and DAD and reachability detection are built in.

10. **Q: What happens if an ARP request gets no reply?**
    **A:** The host retries a few times, then marks the entry failed and drops the queued packets. The sending stack reports "Destination Host Unreachable" locally. Typical causes: the host is down, it is on a different VLAN, or the subnet mask is wrong.

11. **Q: At which layer does ARP operate? Is it carried in IP?**
    **A:** It is not carried in IP. ARP messages go directly in Ethernet frames with EtherType 0x0806. It serves the network layer but works only within a link, so it is often described as Layer 2 or "Layer 2.5"; the TCP/IP model usually lists it at the Internet layer.

12. **Q: What was RARP and why was it replaced?**
    **A:** RARP let a diskless host learn its IP from its MAC. It provided only the IP (no mask, gateway or boot info) and, as an L2 broadcast, needed a server on every segment. BOOTP and then DHCP replaced it: they run over UDP, cross routers via relay agents and deliver full configuration.

## Related Topics
- [IP Addressing](./ip-addressing.md) - subnet masks decide on-link vs off-link next hops
- [DHCP Process](./dhcp.md) - DHCP snooping bindings underpin Dynamic ARP Inspection
- [Hub vs Switch vs Router](./hub-switch-router.md) - broadcast domains and MAC learning
- [Network Commands](./network-commands.md) - ip, arp, tcpdump and friends
- [TCP/IP Model](./tcp-ip-model.md) - where ARP sits relative to IP and Ethernet
