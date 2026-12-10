# NAT Working

Brief: Network Address Translation rewrites IP addresses (and, in PAT, ports) in packet headers as they pass a router, so many hosts with private addresses can share one or a few public IPv4 addresses. The router keeps a translation table so replies can be mapped back to the right inside host. NAT conserves IPv4 space but breaks end-to-end addressability, complicates peer-to-peer traffic, and is not a security boundary by itself.

## Detailed Theory

### Why NAT Exists
- IPv4 has about 4.3 billion addresses, far fewer than devices. NAT lets a whole LAN use **private addresses** (RFC 1918: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16) that are not routed on the Internet, behind one public IP. See [IP Addressing](./ip-addressing.md).
- Side benefits: internal renumbering does not affect the outside, and internal topology is hidden.

### Terminology (Cisco-style, often asked)
| Term | Meaning | Example |
|------|---------|---------|
| Inside local | Private address of the inside host | 192.168.1.10 |
| Inside global | Public address that represents the inside host | 203.0.113.5 |
| Outside global | Real address of the remote host | 198.51.100.7 |
| Outside local | How the remote host appears to inside hosts (usually = outside global) | 198.51.100.7 |

### Types of NAT
| Type | Mapping | Public IPs needed | Inbound connections | Typical use |
|------|---------|-------------------|---------------------|-------------|
| **Static NAT** | Fixed 1:1 private <-> public | One per inside host | Yes, always | Servers that must be reachable |
| **Dynamic NAT** | 1:1 from a pool, assigned on demand | Pool size = max concurrent hosts | Only while mapped | Rare today |
| **PAT / NAPT / NAT overload** | Many:1, distinguished by port | One (or a few) | No, unless forwarded | Home routers, enterprises, cloud NAT gateways |

- Static: 192.168.1.20 <-> 203.0.113.20 permanently.
- Dynamic: pool 203.0.113.20-203.0.113.29 gives at most 10 inside hosts Internet access at once; the 11th fails until a mapping times out.
- PAT: the 16-bit port field gives roughly 64K concurrent mappings per public IP per protocol (more if the NAT reuses a port toward different destinations).

### SNAT vs DNAT
- **SNAT (source NAT)**: rewrites the source of outbound packets (private -> public). PAT and Linux **MASQUERADE** are forms of SNAT.
- **DNAT (destination NAT)**: rewrites the destination of inbound packets (public -> private). **Port forwarding** is a static DNAT rule, e.g., 203.0.113.5:8080 -> 192.168.1.20:80. Load balancers and Kubernetes Services also use DNAT.
- Replies are translated back automatically by connection tracking: replies to an SNAT'd flow get their destination rewritten back, and replies to a DNAT'd flow get their source rewritten back.

## Worked Example: Home Router PAT

```
 LAN 192.168.1.0/24                 Home router                        Internet
 PC1 192.168.1.10  ---  inside 192.168.1.1 | outside 203.0.113.5  ---  Server 198.51.100.7:443
 PC2 192.168.1.11

 1. PC1 -> router: src 192.168.1.10:51512  dst 198.51.100.7:443
 2. router -> srv: src 203.0.113.5:51512   dst 198.51.100.7:443   port kept, entry created
 3. PC2 -> router: src 192.168.1.11:51512  dst 198.51.100.7:443   same source port as PC1
 4. router -> srv: src 203.0.113.5:62001   dst 198.51.100.7:443   clash, so new port chosen
 5. srv -> router: src 198.51.100.7:443    dst 203.0.113.5:62001
 6. router -> PC2: src 198.51.100.7:443    dst 192.168.1.11:51512  reverse lookup
```

Translation table after step 4:

| Proto | Inside local | Inside global | Outside (remote) | State |
|-------|--------------|---------------|------------------|-------|
| TCP | 192.168.1.10:51512 | 203.0.113.5:51512 | 198.51.100.7:443 | ESTABLISHED |
| TCP | 192.168.1.11:51512 | 203.0.113.5:62001 | 198.51.100.7:443 | ESTABLISHED |

PC2 could not also get 203.0.113.5:51512: the server's replies to both PCs would then carry the identical 5-tuple and be indistinguishable.

### How Return Traffic Is Matched
- Each flow is tracked by its 5-tuple (protocol, src IP, src port, dst IP, dst port), stored for both the original and translated direction.
- An inbound packet is looked up by protocol + destination (public IP, port), and, depending on NAT type, also by its source. Match: rewrite the destination back to the inside local address, fix checksums, forward. No match: drop, unless a port-forward or DMZ rule exists.
- NAT must update the IP header checksum and the TCP/UDP checksum (the pseudo-header includes the IPs). ICMP queries use the ICMP identifier in place of a port; ICMP errors are matched via the original header they embed.
- Entry lifetime: TCP entries are removed after FIN/RST (plus a short delay) or a long idle timeout. UDP has no teardown, so entries expire after an idle timeout (device-dependent, often tens of seconds to a few minutes); long-lived UDP apps send keepalives.

### NAT Behaviour Types (classic "cone" terminology)
Two properties matter: **mapping** (does the same inside IP:port get the same public port for every destination?) and **filtering** (who may send packets in to that public port?).

| Type | Mapping | Inbound allowed from | P2P hole punching |
|------|---------|----------------------|-------------------|
| Full cone | Same public port for all destinations | Anyone | Easy |
| Restricted cone | Same public port for all destinations | Any port of an IP the inside host has sent to | Works |
| Port-restricted cone | Same public port for all destinations | Only the exact IP:port the inside host has sent to | Works if both sides send |
| Symmetric | New public port per destination IP:port | Only that destination IP:port | Usually fails, needs a relay |

Modern terms: mapping and filtering are each *endpoint-independent*, *address-dependent* or *address-and-port-dependent*. Full cone = independent mapping + independent filtering; symmetric = address-and-port-dependent mapping.

**Why symmetric NAT breaks P2P**: the public port a STUN server observes is used only toward the STUN server; traffic to the peer gets a different, unpredictable port, so the address the peer was told is wrong.

## NAT Traversal

| Technique | What it does | Cost |
|-----------|--------------|------|
| **STUN** | Client asks a public server "what IP:port do you see me as?" (server-reflexive address); also helps classify the NAT. Default port 3478 (5349 over TLS) | Tiny; no media relayed |
| **UDP hole punching** | Both peers learn each other's public endpoint via a rendezvous server, then send to each other at the same time; each outbound packet opens its own NAT's filter for the peer | Free; fails with symmetric NATs |
| **TURN** | Public relay: both peers send media to the relay, which forwards it | Always works; costs server bandwidth and adds latency |
| **ICE** | Gathers candidates (host, server-reflexive via STUN, relayed via TURN), exchanges them over signalling, runs connectivity checks on candidate pairs, picks the best working one | Framework used by WebRTC |
| UPnP IGD / NAT-PMP / PCP | App asks the home router to open a port mapping | Often disabled for security |

```
 Peer A (NAT-A 203.0.113.5)       Rendezvous/STUN          Peer B (NAT-B 198.51.100.9)
   | -- what is my address? --->  |                           |
   | <-- 203.0.113.5:40001 -----  | <-- what is my address? - |
   |                              | --- 198.51.100.9:50002 -->|
   | <====== exchange endpoints via signalling server =====>  |
   | -- UDP to 198.51.100.9:50002 ----> may be dropped by NAT-B, but NAT-A now has an entry
   | <------------- UDP to 203.0.113.5:40001 ---------------- | allowed: matches A's entry
   | <================ direct UDP flow both ways ===========> |
```

**Application Layer Gateways (ALGs)**: protocols that carry IP addresses inside the payload (FTP active mode's PORT command, SIP/SDP) break under NAT unless the router rewrites the payload; encryption defeats ALGs. FTP passive mode avoids the inbound connection (see [FTP Modes](./ftp.md)).

## CGNAT (Carrier-Grade NAT)
- ISPs short of IPv4 put a NAT in their own network: customer router NATs the LAN to an address in **100.64.0.0/10** (shared address space, 100.64.0.0-100.127.255.255), and the ISP NATs that to a public IP. Two NAT layers spanning three IPv4 address realms (home private, ISP shared, public) is called **NAT444**.
- 100.64.0.0/10 is used instead of RFC 1918 space so it cannot collide with the customer's own LAN range.
- Problems: no inbound port forwarding (hosting, some games and P2P break), many subscribers share one public IP (one abuser gets everyone blocklisted or CAPTCHA'd), per-subscriber port limits, and abuse tracing needs logs of public IP + port + timestamp.

## Pros and Cons

| Pros | Cons |
|------|------|
| Conserves public IPv4 addresses | Breaks end-to-end reachability; inbound needs forwarding |
| Hides internal addressing and topology | Per-flow state in the router: memory, single point of failure |
| Renumber the LAN or change ISP without touching hosts | Breaks protocols that embed addresses (FTP active, SIP) without ALGs |
| Unsolicited inbound packets have no mapping and are dropped | Complicates P2P, VoIP, gaming (needs STUN/TURN/ICE) |
| | Breaks IPsec AH; ESP needs NAT-T (UDP 4500) |
| | Logging and attribution harder (many users per IP) |

### The End-to-End Principle
The Internet was designed with intelligence at the endpoints and a simple, stateless network that just forwards packets between globally addressable hosts. NAT violates this: hosts behind it are not addressable, a middlebox rewrites headers and holds per-flow state, and new transport protocols that a NAT does not understand fail to cross it (one reason QUIC runs over UDP instead of being a new IP protocol).

### NAT Is Not a Firewall
- Dropping unsolicited inbound traffic is a side effect of having no mapping, not a policy. Port forwarding, UPnP, DMZ hosts and full-cone behaviour all let traffic in.
- NAT does nothing about outbound traffic (malware calling home), attacks from inside the LAN, or malicious content in allowed flows.
- Use a stateful [firewall](./firewalls.md) for security; it gives the same "allow replies, block unsolicited" behaviour deliberately and also works for IPv6.

### IPv6 and NAT
- IPv6's address space removes the need for NAT; every device can have a global address, restoring end-to-end connectivity. Home routers instead run a stateful firewall that denies unsolicited inbound by default.
- **NPTv6** (stateless 1:1 prefix translation) exists for multihoming/renumbering; stateful NAT66 is discouraged.
- **NAT64 + DNS64** let IPv6-only clients (common on mobile networks) reach IPv4-only servers, using the well-known prefix 64:ff9b::/96.
- Impact on adoption: NAT and CGNAT stretched IPv4 for decades and reduced the urgency to deploy IPv6; CGNAT's cost and breakage is now one of the drivers pushing ISPs toward IPv6.

## Linux iptables Examples

```bash
# Allow the box to route between interfaces
sysctl -w net.ipv4.ip_forward=1

# PAT: LAN 192.168.1.0/24 leaves via eth0. MASQUERADE uses eth0's current address
# (good for a DHCP-assigned public IP)
iptables -t nat -A POSTROUTING -s 192.168.1.0/24 -o eth0 -j MASQUERADE

# Same with a fixed public IP
iptables -t nat -A POSTROUTING -s 192.168.1.0/24 -o eth0 -j SNAT --to-source 203.0.113.5

# Port forwarding (DNAT): public port 8080 -> internal web server 192.168.1.20:80
iptables -t nat -A PREROUTING -i eth0 -p tcp --dport 8080 -j DNAT --to-destination 192.168.1.20:80
# FORWARD sees the packet after DNAT, so match the internal address and port
iptables -A FORWARD -i eth0 -p tcp -d 192.168.1.20 --dport 80 -m conntrack --ctstate NEW -j ACCEPT
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Inspect rules and the live translation table
iptables -t nat -L -n -v
conntrack -L        # from conntrack-tools
```

**Hairpin NAT (NAT loopback)**: an inside client connecting to the router's own public IP:8080 needs extra rules (DNAT plus SNAT back through the router); without them the forward works from outside but not from inside the LAN.

## Interview Questions

1. **Q: What is NAT and why was it introduced?**
   **A:** NAT rewrites addresses (and ports, for PAT) in packet headers at a router so hosts with private addresses can share public IPs. It was introduced to slow IPv4 address exhaustion.

2. **Q: Compare static NAT, dynamic NAT and PAT.**
   **A:** Static is a permanent 1:1 private-to-public mapping, suitable for reachable servers. Dynamic assigns a public IP from a pool 1:1 on demand. PAT maps many private hosts to one public IP, telling flows apart by the translated source port; it is what home routers do.

3. **Q: How does a PAT router know which inside host a reply belongs to?**
   **A:** It records each outbound flow in a translation table (inside IP:port, public IP:port, remote IP:port, protocol). Replies arrive addressed to the public IP:port; the router looks that up, rewrites the destination back to the inside host, fixes checksums and forwards.

4. **Q: Two inside hosts use the same source port to the same server. What happens?**
   **A:** The router keeps the port for the first and assigns a different public port to the second (e.g., 51512 and 62001), because otherwise both reply streams would have the same 5-tuple.

5. **Q: What is the difference between SNAT and DNAT? What is port forwarding?**
   **A:** SNAT rewrites the source address of outgoing traffic (masquerading a LAN). DNAT rewrites the destination of incoming traffic. Port forwarding is a static DNAT rule mapping a public port to an inside host and port.

6. **Q: What are the pros and cons of NAT?**
   **A:** Pros: saves public IPv4 addresses, hides internal addressing, and allows renumbering without touching hosts. Cons: breaks end-to-end reachability and inbound connections, needs per-flow state, breaks address-embedding protocols and IPsec AH, complicates P2P/VoIP, and makes attribution harder.

7. **Q: How does NAT affect the end-to-end principle and IPv6 adoption?**
   **A:** It turns the network into a stateful middlebox that rewrites headers and makes inside hosts unreachable, contrary to the design of smart endpoints and a dumb network. By stretching IPv4 it delayed IPv6, though CGNAT's cost and problems now push ISPs toward IPv6.

8. **Q: Is NAT a firewall?**
   **A:** No. Blocking unsolicited inbound traffic is a side effect of missing mappings, easily bypassed by port forwarding, UPnP or full-cone behaviour, and it does nothing about outbound or internal threats. A stateful firewall provides that protection deliberately.

9. **Q: What is the difference between cone and symmetric NAT, and why does symmetric NAT break P2P?**
   **A:** Cone NATs reuse the same public port for an inside socket regardless of destination; symmetric NAT allocates a new port per destination. The port learned via STUN is then not the port used toward the peer, so hole punching fails and a TURN relay is needed.

10. **Q: How do STUN, TURN and ICE work together?**
    **A:** STUN tells a client its public IP:port, TURN provides a relay when direct paths fail, and ICE gathers host, STUN and TURN candidates, exchanges them via signalling, tests pairs and picks the best one that works. WebRTC uses all three.

11. **Q: What is CGNAT and what problems does it cause?**
    **A:** ISP-level NAT where customers get addresses from 100.64.0.0/10 and the ISP translates to shared public IPs. Customers cannot port-forward, IP reputation is shared among many subscribers, ports per user are limited, and tracing abuse needs port-level logs.

12. **Q: Does IPv6 need NAT?**
    **A:** No; there are enough addresses for every device to be globally addressable, and security comes from a stateful firewall. NPTv6 and NAT64/DNS64 exist for niche cases (multihoming, IPv6-only clients reaching IPv4 servers).

## Related Topics
- [IP Addressing](./ip-addressing.md) - private, public and special IPv4 ranges
- [Port Numbers](./port-numbers.md) - the ports PAT rewrites and the 5-tuple it tracks
- [Firewalls](./firewalls.md) - stateful filtering, the real security control
- [Protocol Stack & Encapsulation](./protocol-stack-encapsulation.md) - which header fields change at each hop
- [VPN Basics](./vpn.md) - IPsec NAT-T and tunnelling through NAT
