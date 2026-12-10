# DHCP Process

Brief: DHCP (Dynamic Host Configuration Protocol) automatically gives a host its IP address, subnet mask, default gateway, DNS servers and other settings for a limited time, called a **lease**. It runs over UDP (server port 67, client port 68) with a four-message exchange called DORA, and it crosses routers through relay agents.

## Detailed Theory

### Why DHCP
- Configuring static IPs by hand does not scale and leads to duplicate-address conflicts.
- A DHCP server manages **scopes/pools** (an address range per subnet), **exclusions**, **reservations** (a fixed IP for a given MAC or client ID), lease durations and options.
- DHCP extends the older **BOOTP** protocol. It uses the same ports and packet format, and carries the DHCP-specific information in options.
- It uses UDP, not TCP, because a client with no IP address cannot open a TCP connection, and TCP cannot broadcast.
- Typical lease lengths: hours on guest Wi-Fi, about 24 h on home routers, and 8 days by default on Windows Server.

### DORA Exchange
```
Client (no IP yet)                                       DHCP server 192.168.1.1
MAC aa:bb:cc:dd:ee:ff                                                |
  |  1. DHCPDISCOVER   0.0.0.0:68 -> 255.255.255.255:67              |
  |     xid=0x3903f326  chaddr=aa:bb:cc:dd:ee:ff  opt 55=[1,3,6,15]  |
  |--------------------------------------------------------------->  |
  |  2. DHCPOFFER      192.168.1.1:67 -> 255.255.255.255:68 (*)      |
  |     yiaddr=192.168.1.50  opt 54=192.168.1.1  opt 51=86400        |
  |  <---------------------------------------------------------------|
  |  3. DHCPREQUEST    0.0.0.0:68 -> 255.255.255.255:67              |
  |     opt 50=192.168.1.50 (requested IP)  opt 54=192.168.1.1       |
  |--------------------------------------------------------------->  |
  |  4. DHCPACK        192.168.1.1:67 -> 255.255.255.255:68 (*)      |
  |     yiaddr=192.168.1.50  opt 1, 3, 6, 15, 51, 54                 |
  |  <---------------------------------------------------------------|
  |  ARP probe for 192.168.1.50: no reply, so the address is free -> BOUND
(*) broadcast if the client set the broadcast flag, else unicast to yiaddr/chaddr
```

| Step | Message (opt 53 value) | Broadcast or unicast | Why |
|------|------------------------|----------------------|-----|
| 1 | DISCOVER (1) | Broadcast | Client has no IP (source 0.0.0.0) and does not know any server's address |
| 2 | OFFER (2) | Broadcast or unicast | Broadcast if the client set the broadcast flag, because some IP stacks drop unicast to an address they have not configured yet |
| 3 | REQUEST (3) | Broadcast | Every server that sent an offer learns which one was accepted (opt 54); the others withdraw their offers |
| 4 | ACK (5) | Same rule as OFFER | Commits the lease and delivers the final configuration |

- All four messages share the same **xid** (transaction ID), so the client can match replies to its request.
- After the ACK the client should check that the address is unused, usually with an ARP probe. If another host answers, it sends **DHCPDECLINE** and starts over. Some servers also ping an address before offering it.
- If nothing answers, the client retransmits with randomised exponential backoff (about 4 s, 8 s, 16 s and so on, up to 64 s).

### Message Format and Key Fields
```
op (1 = request, 2 = reply) | htype (1 = Ethernet) | hlen (6) | hops
xid (transaction ID, 4 bytes)
secs (2 bytes)              | flags (2 bytes; top bit = BROADCAST)
ciaddr  client IP address    - filled only if the client already has an IP
yiaddr  "your" IP address    - the address the server is assigning
siaddr  next-server IP       - e.g. the TFTP server for PXE boot
giaddr  relay agent IP       - 0.0.0.0 unless a relay forwarded the message
chaddr  client hardware addr - the client's MAC (16-byte field)
sname (64 bytes) | file (128 bytes, boot file name)
magic cookie 99.130.83.99 | options as code-length-value ... | 255 (end)
```
- **ciaddr** is non-zero only in the BOUND, RENEWING and REBINDING states and in INFORM. During DORA it is 0.0.0.0.
- **yiaddr** is filled by the server in OFFER and ACK. It is the address being assigned.
- **giaddr** is set by a relay agent. The server uses it to choose the right pool and sends its reply back to that address.
- **chaddr** identifies the client. Reservations and the lease database are keyed on it, or on option 61 if the client sends one.

### Common Options
| Code | Option | Notes |
|------|--------|-------|
| 1 | Subnet mask | e.g. 255.255.255.0 |
| 3 | Router | Default gateway(s) |
| 6 | Domain name server | DNS resolver list |
| 12 | Host name | Client's name |
| 15 | Domain name | DNS suffix, e.g. corp.example.com |
| 42 | NTP servers | Time sync |
| 50 | Requested IP address | Client asks for a specific (e.g. previous) address |
| 51 | IP address lease time | In seconds |
| 53 | DHCP message type | 1 DISCOVER, 2 OFFER, 3 REQUEST, 4 DECLINE, 5 ACK, 6 NAK, 7 RELEASE, 8 INFORM |
| 54 | Server identifier | Server's IP; in REQUEST it marks the chosen offer |
| 55 | Parameter request list | Options the client wants |
| 58 / 59 | Renewal (T1) / rebinding (T2) time | Override the 50% / 87.5% defaults |
| 61 | Client identifier | Used instead of chaddr when present |
| 66 / 67 | TFTP server name / boot file name | PXE network boot |
| 82 | Relay agent information | Added by relay or switch: circuit ID, remote ID |
| 121 | Classless static routes | Extra routes beyond the default gateway |

### Lease Lifecycle (T1 / T2)
```
INIT --DISCOVER--> SELECTING --REQUEST--> REQUESTING --ACK--> BOUND
                                              |
                                              +--NAK--> INIT
BOUND      --T1 (50%)-->    RENEWING:  unicast REQUEST (ciaddr set) to the leasing server
RENEWING   --T2 (87.5%)-->  REBINDING: broadcast REQUEST to any server
RENEWING / REBINDING --ACK-->  BOUND (lease timer restarts)
RENEWING / REBINDING --NAK-->  INIT  (stop using the address immediately)
REBINDING  --lease expires-->  INIT  (stop using the address, start DORA again)
```
- **RENEWING** talks only to the original server (unicast, 2 messages). **REBINDING** assumes that server is dead and asks any server.
- The client keeps using its address while it renews or rebinds. It has to give the address up only when the lease expires or it receives a NAK.
- **INIT-REBOOT**: a client that remembers a lease, for example after a reboot or on rejoining Wi-Fi, broadcasts a REQUEST with option 50 and no option 54. The server answers ACK if the lease is still valid, or NAK if the address is wrong for this subnet or no longer belongs to the client. A server with no record of the client stays silent. After a NAK, or no answer, the client runs full DORA.

### Worked Example: 24-hour Lease
```
Lease (opt 51) = 86400 s
t =  0 h   ACK received, BOUND
t = 12 h   T1 = 0.5   x 24 h -> RENEWING: unicast REQUEST to 192.168.1.1
           server ACKs -> new 24 h lease starting now (next T1 at t = 24 h)
           server down -> keep the address and retry until T2
t = 21 h   T2 = 0.875 x 24 h -> REBINDING: broadcast REQUEST to any server
t = 24 h   still no ACK -> lease expired: drop the IP, back to INIT (DISCOVER)
```
The same ratios apply to any lease: a 1 h lease gives T1 = 1800 s and T2 = 3150 s.

### The Other Messages
| Message | Direction | Purpose |
|---------|-----------|---------|
| DHCPDECLINE | Client -> server (broadcast) | Offered address is already in use (ARP conflict); server marks it bad |
| DHCPNAK | Server -> client | Requested address is invalid (wrong subnet, lease expired or reassigned); client restarts at INIT |
| DHCPRELEASE | Client -> server (unicast) | Client gives the lease back early, e.g. `ipconfig /release`; not retransmitted |
| DHCPINFORM | Client -> server | Client already has a static IP and wants only options (DNS, domain); server ACKs with no lease and no yiaddr |

### Relay Agents (DHCP Across Routers)
Routers do not forward broadcasts, so a DISCOVER never leaves its subnet. A **relay agent**, usually the router or Layer 3 switch interface that acts as the subnet's gateway, forwards it.
```
Client (VLAN 10)            Router, Vlan10 = 10.1.10.1             DHCP server 10.0.0.5
     | DISCOVER (broadcast)           |                                    |
     |------------------------------> | set giaddr = 10.1.10.1, hops + 1   |
     |                                | unicast 10.1.10.1:67 -> 10.0.0.5:67|
     |                                |----------------------------------> | pick pool for 10.1.10.0/24
     |                                | OFFER unicast to giaddr:67         |
     |                                | <----------------------------------|
     | OFFER (to client port 68)      |                                    |
     | <------------------------------|                                    |
```
- The relay writes the IP address of the interface that received the broadcast into **giaddr**. The server uses giaddr to choose the pool for that subnet and replies to the relay, which delivers the reply on the client's subnet.
- Relays and DHCP-snooping switches may add **option 82** (circuit ID, remote ID) so the server can apply policy per port.
- Cisco IOS configures a relay with `ip helper-address` on the client-facing interface:
```
interface Vlan10
 ip address 10.1.10.1 255.255.255.0
 ip helper-address 10.0.0.5
```
- One central server, or a redundant pair, can serve many subnets this way. For redundancy, use DHCP failover or split scopes so that two servers never hand out the same address.

### No DHCP Server Reachable: APIPA
- The client keeps retrying. Windows and macOS then self-assign an **IPv4 link-local (APIPA)** address in **169.254.0.0/16**. The address is chosen at random, ARP-probed for conflicts, and has no default gateway.
- With APIPA the host can talk only to other link-local hosts on the same segment, with no internet access. It keeps trying DHCP in the background and switches as soon as a server answers.
- A `169.254.x.x` address is the classic sign of a DHCP failure: an unplugged cable, the wrong VLAN, a missing helper-address, an exhausted pool, or a firewall blocking UDP 67/68. Linux does this only if configured to (for example avahi-autoipd).

### Security
- **Rogue DHCP server**: a malicious host, or an accidentally plugged-in home router, answers first and hands out its own gateway or DNS. The result is a man-in-the-middle position or an outage.
- **DHCP starvation**: an attacker floods DISCOVERs with spoofed chaddr values until the pool is exhausted. This is a DoS on its own, and often the first step before running a rogue server.
- DHCP has no authentication in practice. Defences are applied on switches:
  - **DHCP snooping**: ports are marked trusted (uplinks toward real servers) or untrusted (access ports). Server messages (OFFER, ACK, NAK) arriving on untrusted ports are dropped. DHCP traffic on untrusted ports can be rate-limited. The switch builds a **binding table** (MAC, IP, VLAN, port, lease).
  - The binding table feeds **Dynamic ARP Inspection** (blocks ARP spoofing) and **IP Source Guard** (blocks spoofed source IPs).
  - **Port security** limits MAC addresses per port, which blunts starvation.
```
ip dhcp snooping
ip dhcp snooping vlan 10
interface GigabitEthernet0/24
 ip dhcp snooping trust              ! uplink toward the real server
interface GigabitEthernet0/1
 ip dhcp snooping limit rate 15      ! packets/sec on an access port
```

### IPv6: DHCPv6 vs SLAAC
| | SLAAC | Stateless DHCPv6 | Stateful DHCPv6 |
|--|-------|------------------|-----------------|
| Address from | Host builds it from the RA's /64 prefix + interface ID | SLAAC | DHCPv6 server |
| DNS from | RA (RDNSS option) | DHCPv6 | DHCPv6 |
| RA flags | M=0, O=0 | O=1 | M=1 |
| Server keeps state | No | No | Yes (leases) |

- The default gateway **always** comes from the router's Router Advertisement (ICMPv6). DHCPv6 has no gateway option.
- DHCPv6 uses UDP 546 (client) and 547 (server/relay), multicast to ff02::1:2 instead of broadcast, and a four-message exchange: Solicit, Advertise, Request, Reply. Clients are identified by a **DUID** rather than a MAC address.

### Client Commands
```
# Windows
ipconfig /all                 # shows "DHCP Enabled", DHCP server, lease obtained/expires
ipconfig /release             # send DHCPRELEASE, drop the IPv4 address
ipconfig /renew               # obtain/renew a lease (/release6, /renew6 for DHCPv6)

# Linux - ISC dhclient (no longer maintained by ISC; still present on many systems)
sudo dhclient -r eth0         # release
sudo dhclient -v eth0         # obtain a lease, printing DISCOVER/OFFER/REQUEST/ACK
# Linux - modern network managers
sudo nmcli device disconnect eth0 && sudo nmcli device connect eth0   # NetworkManager
sudo networkctl renew eth0    # systemd-networkd

# macOS
ipconfig getpacket en0        # dump the last DHCP reply (yiaddr, lease_time, router...)
ipconfig getoption en0 lease_time
sudo ipconfig set en0 DHCP    # restart DHCP on the interface

# Watch the exchange (Wireshark display filter: dhcp; older versions: bootp)
sudo tcpdump -ni en0 -v 'udp port 67 or udp port 68'
```
Sample `ipconfig getpacket en0` output (abridged). Note T1 = 0x708 = 1800 s and T2 = 0xc4e = 3150 s for a 3600 s lease:
```
op = BOOTREPLY
ciaddr = 192.168.1.50
yiaddr = 192.168.1.50
giaddr = 0.0.0.0
chaddr = aa:bb:cc:dd:ee:ff
dhcp_message_type (uint8): ACK 0x5
server_identifier (ip): 192.168.1.1
lease_time (uint32): 0xe10
renewal_t1_time_value (uint32): 0x708
rebinding_t2_time_value (uint32): 0xc4e
subnet_mask (ip): 255.255.255.0
router (ip_mult): {192.168.1.1}
domain_name_server (ip_mult): {192.168.1.1}
```

## Common Pitfalls
- **New VLAN, no addresses**: the helper-address is missing on the new SVI, or a firewall between the relay and the server blocks UDP 67.
- **Two DHCP servers on one LAN** with overlapping pools cause duplicate addresses. This is a typical rogue-router symptom.
- **Pool exhaustion** on busy guest Wi-Fi with long leases. Shorten leases or enlarge the pool.
- **Snooping switch adds option 82** (Cisco Catalyst does this by default once snooping is on), and some servers then drop the request. Either configure the server to accept it or disable insertion with `no ip dhcp snooping information option`.
- A reservation is still DHCP: the host stays on DHCP but always receives the same IP. A static IP is configured on the host itself, and its address should be excluded from the pool.

## Interview Questions

1. **Q: Walk through how a host gets an IP address with DHCP.**
   **A:** DORA: the client broadcasts DISCOVER from 0.0.0.0:68 to 255.255.255.255:67, servers reply with an OFFER (yiaddr plus options), the client broadcasts a REQUEST naming the chosen server (option 54), and that server confirms with an ACK containing the lease time and configuration. The client then ARP-checks the address and moves to BOUND.

2. **Q: Which ports and transport does DHCP use, and why?**
   **A:** UDP, with port 67 on the server and port 68 on the client. A host with no IP address cannot complete a TCP handshake, and DHCP depends on broadcast, which TCP cannot do. The client port is fixed rather than random because replies may be broadcast: a random port could hit unrelated applications listening on that port on other hosts.

3. **Q: Why is the DHCPREQUEST broadcast when the client already knows the server?**
   **A:** Several servers may have sent offers. Broadcasting the REQUEST with option 54 tells all of them which offer was accepted, so the others can return their reserved addresses to the pool.

4. **Q: How does DHCP work across routers?**
   **A:** Through a relay agent, configured on the router with `ip helper-address` in Cisco IOS. The relay receives the client's broadcast, writes its own interface IP into giaddr, and unicasts the message to the server. The server uses giaddr to choose the pool for that subnet and replies to the relay, which delivers the reply on the client's segment.

5. **Q: What happens if no DHCP server responds?**
   **A:** The client retransmits with exponential backoff. Windows and macOS then self-assign an APIPA/link-local address from 169.254.0.0/16 with no gateway, so the host reaches only the local segment while it keeps retrying DHCP in the background.

6. **Q: Explain T1 and T2.**
   **A:** At T1 (50% of the lease by default) the client unicasts a REQUEST to its original server to renew (RENEWING). If that fails, at T2 (87.5%) it broadcasts a REQUEST to any server (REBINDING). If the lease expires with no ACK, it must stop using the address and restart DORA.

7. **Q: What are DHCPDECLINE, DHCPNAK, DHCPRELEASE and DHCPINFORM?**
   **A:** DECLINE: the client found the offered address already in use. NAK: the server rejects the requested address, for example because the client moved subnets, and the client restarts. RELEASE: the client returns its lease early. INFORM: a statically addressed client asks for options only.

8. **Q: What do ciaddr, yiaddr, giaddr and chaddr hold?**
   **A:** ciaddr is the client's current IP, filled only when it already has one (renew, rebind, inform). yiaddr is the address the server is assigning. giaddr is the relay agent's IP, or 0 if no relay. chaddr is the client's MAC address.

9. **Q: What is a rogue DHCP server and how do you defend against it?**
   **A:** An unauthorised server that hands out its own gateway or DNS, giving a man-in-the-middle position or an outage. Defend with DHCP snooping on switches: only trusted ports may send OFFER and ACK, untrusted ports are rate-limited, and the resulting binding table also drives Dynamic ARP Inspection and IP Source Guard. Port security helps against starvation attacks.

10. **Q: A laptop moves to another office and keeps its old IP. What happens?**
    **A:** In INIT-REBOOT it broadcasts a REQUEST for its old address. The local server sees the address does not belong to this subnet and sends a NAK, so the client drops the address and runs full DORA to get a local one.

11. **Q: How does an IPv6 host get its configuration?**
    **A:** From the router's Router Advertisement. With SLAAC the host builds its own address from the advertised /64 prefix. The M flag tells it to use stateful DHCPv6 for addresses, and the O flag tells it to use DHCPv6 only for other information such as DNS. The default gateway always comes from the RA, never from DHCPv6.

12. **Q: DHCP reservation vs static IP?**
    **A:** A reservation keeps the host on DHCP but the server always gives it the same IP, so options such as DNS changes are still managed centrally. A static IP is configured on the host itself, must be excluded from the pool to avoid conflicts, and works even when the DHCP server is down.

## Related Topics
- [IP Addressing](./ip-addressing.md) - private ranges, APIPA, broadcast addresses
- [ARP](./arp.md) - conflict detection after the ACK; ARP inspection uses snooping bindings
- [TCP vs UDP](./tcp-vs-udp.md) - why DHCP runs over UDP
- [DNS](./dns.md) - DHCP hands out the resolvers (option 6) and domain suffix (option 15)
- [Network Commands](./network-commands.md) - ipconfig, ip, tcpdump for troubleshooting
