# Firewalls

Brief: A firewall enforces an access-control policy between networks or on a host, allowing or blocking traffic by rules over addresses, ports, protocols, connection state and (for advanced types) application content. Types range from stateless packet filters (L3/L4) through stateful inspection to application-layer proxies, next-generation firewalls and web application firewalls (L7). Good designs use default deny, ordered rules, segmented zones such as a DMZ, and egress as well as ingress filtering.

## Detailed Theory

### What a Firewall Matches On
- **5-tuple**: source IP, destination IP, source port, destination port, protocol (TCP/UDP/ICMP...).
- **Direction and interface/zone**: inbound vs outbound, which interface or security zone.
- **Connection state** (stateful firewalls): NEW, ESTABLISHED, RELATED, INVALID.
- **Application, user, URL, content** (NGFW/WAF): e.g. "allow Slack, block BitTorrent", "block `' OR 1=1--` in a query string".
- **Actions**: allow/accept, deny/drop (silent), reject (sends TCP RST or ICMP unreachable), log.

### Types of Firewalls

| Type | OSI layer | Decides on | Pros | Cons |
|------|-----------|-----------|------|------|
| **Stateless packet filter** | L3-L4 | Each packet alone: IPs, ports, protocol, flags | Very fast, simple (router ACLs, AWS NACLs) | No context; return traffic needs broad rules; easy to fool with crafted packets |
| **Stateful inspection** | L3-L4 (+ state) | Packet + connection state table | Return traffic allowed automatically; blocks unsolicited packets | State table can be exhausted (SYN floods); no payload awareness |
| **Application / proxy gateway** | L7 | Terminates the connection and makes a new one; parses the protocol | Full protocol inspection; hides internal hosts | Slower; one proxy per protocol; can break some apps |
| **NGFW** | L3-L7 | Stateful + application identification, user identity, IPS, TLS inspection, threat intel | One box for many controls; app-aware rules | Expensive; TLS inspection has privacy and performance cost |
| **WAF** | L7 (HTTP) | HTTP requests/responses: SQLi, XSS, path traversal, bots, rate limits | Protects web apps on port 443, which other firewalls must allow | HTTP only; false positives; needs tuning |

**Stateless example problem**: to let internal clients browse, a stateless filter must allow inbound `TCP from any:443 to inside:1024-65535`. An attacker can then send packets with source port 443 to any high port. Checking the ACK flag ("established" in Cisco ACLs) helps, but crafted ACK packets still pass.

**Stateful inspection** records each allowed connection and only admits packets that belong to it. For connectionless UDP and ICMP it keeps **pseudo-state** (address/port pair plus idle timeout), e.g. a DNS reply is allowed only if it matches a recent query. Protocol helpers (ALGs) mark secondary connections, such as active-mode FTP data, as RELATED.

**Circuit-level gateway** (e.g. SOCKS): relays TCP/UDP sessions at the session layer without inspecting content.

**Proxy vs packet filter**: a proxy firewall breaks the end-to-end connection (client to proxy, proxy to server), so malformed protocol traffic never reaches the server directly. Reverse proxies and WAFs apply this to inbound web traffic.

### Connection State Table Example

```
Policy: allow inside -> outside TCP 443 and UDP 53; deny everything inbound.

1. 192.168.1.10:51514 -> 198.51.100.20:443  TCP SYN    matches allow rule -> entry created

State table (simplified, cf. Linux conntrack)
Proto  Inside                Outside               State         Expires
TCP    192.168.1.10:51514    198.51.100.20:443     ESTABLISHED   long (days on Linux)
UDP    192.168.1.10:53211    192.0.2.53:53         pseudo-state  seconds after last packet
TCP    192.168.1.22:40022    203.0.113.7:443       SYN_SENT      short

2. 198.51.100.20:443 -> 192.168.1.10:51514  TCP ACK    matches entry       -> allowed
3. 203.0.113.9:443   -> 192.168.1.10:51514  TCP ACK    no entry, no rule   -> dropped
4. 203.0.113.9:5555  -> 192.168.1.10:22     TCP SYN    no entry, deny      -> dropped
```

On Linux, `conntrack -L` (conntrack-tools) lists the table. Entries are removed after FIN/RST or an idle timeout.

### Rule Ordering and Default Deny

Most firewalls (iptables chains, Cisco ACLs, AWS NACLs, pf with `quick`) evaluate rules **top to bottom, first match wins**. An implicit or explicit final rule handles everything unmatched.

| # | Action | Source | Destination | Service |
|---|--------|--------|-------------|---------|
| 1 | ALLOW | any | 10.0.1.10 (web) | TCP 443 |
| 2 | ALLOW | 10.0.2.0/24 (admins) | 10.0.1.0/24 | TCP 22 |
| 3 | DENY + log | any | 10.0.1.0/24 | TCP 22 |
| 4 | DENY | any | any | any (default deny) |

- Put **specific rules before general ones**. If rule 3 were above rule 2, admins would be blocked: rule 2 is **shadowed**.
- **Default deny (allowlist)**: block everything, then allow only what is needed. Safer than **default allow (denylist)**, which only blocks known-bad traffic and fails open for anything new.
- Not all systems are first-match: AWS security groups have no order (union of allow rules), and pf without `quick` applies the *last* matching rule.

### Zones and DMZ

Interfaces are grouped into **zones** with different trust levels (outside/untrusted, DMZ, inside/trusted, management); policy is written per zone pair.

```
                         Internet (untrusted)
                                |
                       +-----------------+
                       |    Firewall     |
                       +-----------------+
                        |               |
            +-----------------+   +-----------------------+
            |      DMZ        |   |   Internal (trusted)  |
            | web / reverse   |   | app servers, DB,      |
            | proxy, mail,    |   | employee devices      |
            | public DNS      |   |                       |
            +-----------------+   +-----------------------+

Internet -> DMZ       : allow TCP 443 to web, TCP 25 to mail
Internet -> Internal  : deny
DMZ      -> Internal  : deny, except web -> app:8443 only
Internal -> DMZ       : allow admin access from a jump host
Internal -> Internet  : allow via egress rules / web proxy
```

A **DMZ** (perimeter network) holds internet-facing servers so that a compromised public server still cannot reach the internal network freely. Built either with one "three-legged" firewall (above) or two firewalls back to back (outer between internet and DMZ, inner between DMZ and LAN).

### Host vs Network Firewalls

| | Network firewall | Host-based firewall |
|---|------------------|---------------------|
| Where | Perimeter or between segments (appliance, router, cloud gateway) | On each machine: iptables/nftables/ufw, Windows Defender Firewall, macOS pf / Application Firewall |
| Protects | Whole subnets; north-south traffic | That host, including from other hosts on the same LAN (east-west) |
| Strength | Central policy, high throughput | Follows laptops off-network; per-process rules |
| Weakness | Blind to traffic that never crosses it | Must be managed on every host; malware with root can disable it |

Use both (defense in depth). Microsegmentation applies host- or hypervisor-level rules between every workload.

### Ingress vs Egress Filtering
- **Ingress**: controls what enters. Also drop spoofed sources (packets arriving from the internet claiming private or your own addresses).
- **Egress**: controls what leaves. It limits malware command-and-control and data exfiltration and stops your network from attacking others. Examples: allow DNS only to internal resolvers, web only via the proxy, outbound SMTP (TCP 25) only from mail servers; block everything else and log it.

### IDS vs IPS

| | IDS (Intrusion Detection System) | IPS (Intrusion Prevention System) |
|---|---|---|
| Placement | Out of band (copy of traffic via SPAN port or TAP) | Inline, in the traffic path |
| Action | Alerts and logs | Drops, resets or blocks in real time |
| Impact of false positive | Noise for analysts | Legitimate traffic blocked |
| Failure | Traffic unaffected | Must choose fail-open or fail-closed |
| Examples | Snort, Suricata, Zeek | Snort/Suricata inline mode, NGFW IPS modules |

Detection: **signature-based** (known patterns; few false positives, misses zero-days) vs **anomaly-based** (deviation from a baseline; catches novel attacks, more false positives). A firewall decides *which flows are allowed*; an IDS/IPS inspects *what happens inside allowed flows*.

### Cloud Firewalls (AWS)

| | Security Group (SG) | Network ACL (NACL) |
|---|---|---|
| Attached to | Network interface (instance level) | Subnet |
| State | **Stateful**: return traffic allowed automatically | **Stateless**: return traffic needs its own rule (ephemeral ports) |
| Rule types | **Allow only** | Allow and deny |
| Evaluation | All rules evaluated together (union) | Numbered rules, lowest number first, first match wins; final `*` rule denies |
| Default | New SG: no inbound, all outbound allowed | Default NACL allows all; a new custom NACL denies all |
| Sources | CIDR, prefix list, or another SG | CIDR blocks |
| Typical use | Primary control (e.g. "DB SG allows 5432 from app SG") | Coarse subnet guardrail, blocking specific IP ranges |

Azure NSGs and GCP VPC firewall rules are also stateful but support both allow and deny with priorities.

### NAT and Firewall in SOHO Routers

Home and small-office routers combine NAT (many private IPs behind one public IP), a stateful firewall, port forwarding and often UPnP. Because there is no NAT mapping for unsolicited inbound packets, they are dropped, which looks like protection. **But NAT is not a security control**:
- Its purpose is address conservation; the blocking comes from the stateful tracking that NAT needs, not from inspection.
- Outbound traffic is unrestricted; malware inside connects out freely.
- Port forwards and UPnP (which apps can trigger themselves) open inbound holes.
- With IPv6 there is usually no NAT: devices get global addresses, so an explicit stateful "deny unsolicited inbound" firewall is required. See [NAT](./nat.md).

## Practical Examples

### iptables (Linux host: web server)

```bash
iptables -F                                                        # flush filter table rules
iptables -A INPUT -i lo -j ACCEPT                                  # loopback
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP
iptables -A INPUT -p tcp -s 203.0.113.0/24 --dport 22 -j ACCEPT    # SSH from office range only
iptables -A INPUT -p tcp -m multiport --dports 80,443 -j ACCEPT
iptables -A INPUT -p icmp --icmp-type echo-request -j ACCEPT

# Set DROP policies last, so an SSH session is not cut off mid-setup
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

iptables -L INPUT -n -v --line-numbers                             # view rules with counters
iptables-save > /etc/iptables/rules.v4                             # persist (Debian/Ubuntu iptables-persistent)
```

`-A` appends (rule goes last), `-I INPUT 1` inserts at the top; since the first match wins, position matters. IPv6 needs separate `ip6tables` rules (and must allow ICMPv6, which IPv6 neighbor discovery depends on).

### nftables (modern replacement; one `inet` table covers IPv4 and IPv6)

```
#!/usr/sbin/nft -f
flush ruleset

table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;
        iif lo accept
        ct state established,related accept
        ct state invalid drop
        ip saddr 203.0.113.0/24 tcp dport 22 accept
        tcp dport { 80, 443 } accept
        icmp type echo-request accept
        meta l4proto ipv6-icmp accept
    }
    chain forward {
        type filter hook forward priority 0; policy drop;
    }
    chain output {
        type filter hook output priority 0; policy accept;
    }
}
```

Load with `nft -f /etc/nftables.conf`; inspect with `nft list ruleset`.

### ufw (Ubuntu front end to iptables/nftables)

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH                         # app profile; same as: sudo ufw allow 22/tcp
sudo ufw limit 22/tcp                          # rate-limit: deny IPs making 6+ connections in 30 s
sudo ufw allow proto tcp from any to any port 80,443
sudo ufw allow from 10.0.0.0/8 to any port 5432 proto tcp
sudo ufw deny out 25/tcp                       # egress filtering: block outbound SMTP
sudo ufw enable
sudo ufw status numbered                       # list rules with numbers
sudo ufw delete 3                              # delete rule number 3
```

## Limits of Firewalls

- **Encrypted traffic**: L3/L4 firewalls cannot see inside TLS. TLS interception (NGFW acting as a trusted CA) restores visibility at a cost in privacy, performance and breakage (certificate pinning); TLS 1.3 encrypts the server certificate and Encrypted Client Hello hides the SNI.
- **Allowed ports are abused**: malware command-and-control over HTTPS on 443, DNS tunneling over 53, SSH tunnels. "Port 443 open" does not mean "only web traffic".
- **Application attacks on allowed services**: SQL injection over 443 passes a network firewall; that is what a WAF (plus secure code) is for.
- **Insiders and lateral movement**: a perimeter firewall never sees east-west traffic inside a segment; use segmentation, host firewalls and Zero Trust.
- **Volumetric DDoS** saturates the upstream link before the firewall, and state tables can be exhausted; needs upstream scrubbing. See [DDoS Protection](../System_Design/ddos-protection.md).
- **Misconfiguration and rule sprawl**: shadowed, stale or overly broad rules (`any any allow`); forgotten IPv6 rules.
- No protection against phishing, stolen credentials or traffic that bypasses it (personal hotspots, VPNs).

## Interview Questions

1. **Q: What is the difference between a stateless and a stateful firewall?**
   **A:** A stateless filter judges each packet alone on IPs, ports and flags, so return traffic needs broad static rules. A stateful firewall tracks connections in a state table and automatically allows packets belonging to an established, permitted connection while dropping unsolicited ones.

2. **Q: Why do HTTP applications need a WAF if there is already a network firewall?**
   **A:** A network firewall must allow port 443 for the site to work and cannot see what is inside HTTP requests. A WAF parses HTTP at L7 and blocks application attacks such as SQL injection, XSS, path traversal and bad bots; it complements, not replaces, secure coding.

3. **Q: At which OSI layer does a firewall operate?**
   **A:** It depends on the type: packet filters work at L3/L4, stateful firewalls at L3/L4 with session state, and proxy firewalls, NGFWs and WAFs inspect up to L7.

4. **Q: What is "default deny" and why does rule order matter?**
   **A:** Default deny blocks everything not explicitly allowed, so new services and unknown traffic fail closed. Most rule sets are first-match, so a broad rule placed above a specific one shadows it; specific rules go first and the default deny goes last.

5. **Q: What is a DMZ?**
   **A:** A separate network zone for internet-facing servers (web, mail, reverse proxy). The internet may reach the DMZ only on specific ports, and the DMZ may reach the internal network only on narrowly defined paths, so a compromised public server does not give access to the LAN.

6. **Q: AWS security group vs network ACL?**
   **A:** Security groups attach to instances/ENIs, are stateful and support allow rules only, all evaluated together. NACLs attach to subnets, are stateless (return traffic and ephemeral ports must be allowed explicitly) and have numbered allow/deny rules evaluated in order.

7. **Q: IDS vs IPS?**
   **A:** An IDS monitors a copy of traffic out of band and raises alerts; an IPS sits inline and blocks malicious traffic in real time. IPS false positives break legitimate traffic, so IPS signatures are tuned more conservatively.

8. **Q: Is NAT a firewall?**
   **A:** No. NAT translates addresses to conserve IPv4 space; unsolicited inbound traffic is dropped only because there is no mapping. It does no inspection, does not restrict outbound traffic, is undone by port forwarding/UPnP, and is usually absent in IPv6, where an explicit stateful firewall is required.

9. **Q: Why bother with egress filtering?**
   **A:** Compromised hosts need outbound connections for command-and-control and exfiltration. Restricting outbound traffic (DNS only to internal resolvers, web via proxy, SMTP only from mail servers) limits malware and gives detection signals when blocked attempts are logged.

10. **Q: How does a stateful firewall handle connectionless UDP?**
    **A:** It creates a pseudo-connection entry from the outbound packet's addresses and ports and allows matching replies until an idle timeout expires. ICMP errors related to a tracked flow are allowed as RELATED.

11. **Q: Why use host-based firewalls if the network has a perimeter firewall?**
    **A:** The perimeter firewall does not see traffic between hosts on the same segment, and laptops leave the network. Host firewalls limit lateral movement and protect devices anywhere, as defense in depth.

12. **Q: What are the limitations of firewalls?**
    **A:** They cannot inspect encrypted payloads without TLS interception, cannot stop attacks tunneled through allowed ports or application bugs on allowed services, do not see insider/east-west traffic, cannot absorb volumetric DDoS, and are only as good as their rule sets.

## Related Topics
- [NAT](./nat.md) - address translation, often combined with a firewall in routers
- [Port Numbers](./port-numbers.md) - the ports firewall rules refer to
- [VPN Basics](./vpn.md) - VPN gateways often live on the firewall; ports to allow for IPsec/WireGuard
- [TCP vs UDP](./tcp-vs-udp.md) - why connection tracking differs for TCP and UDP
- [DDoS Protection](../System_Design/ddos-protection.md) - what firewalls cannot absorb alone
