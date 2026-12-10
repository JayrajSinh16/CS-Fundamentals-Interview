# VPN Basics

Brief: A Virtual Private Network extends a private network across an untrusted one (usually the internet) by encapsulating packets in an encrypted, authenticated tunnel. The main designs are IPsec (IKEv2), SSL/TLS VPNs, OpenVPN and WireGuard, used for remote access (user to network) and site-to-site (network to network) connectivity. Interviews focus on tunnel encapsulation, IPsec modes and protocols, split tunneling, MTU problems, and how VPNs compare with proxies and Zero Trust.

## Detailed Theory

### What a Tunnel Is

A tunnel wraps (encapsulates) an inner packet, addressed with private IPs, inside an outer packet addressed between the two public tunnel endpoints. Routers on the internet only see the outer header.

```
Inner packet (private):        [IP 10.0.0.5 -> 10.1.0.9][TCP][Data]

After VPN encapsulation:
[Outer IP 198.51.100.1 -> 203.0.113.2][VPN header][ encrypted: IP 10.0.0.5 -> 10.1.0.9 | TCP | Data ][auth tag]
'----- visible on the internet ------'            '-------- encrypted + integrity-protected --------'
```

A tunnel by itself is **not** encryption: GRE (IP protocol 47) and IP-in-IP encapsulate without any crypto. A VPN = tunnel + encryption + integrity + peer authentication + key exchange.

### Remote Access vs Site-to-Site

```
Remote access (client-to-site):
  [Laptop + VPN client] ==== encrypted tunnel over internet ====> [VPN gateway] --- corporate LAN

Site-to-site (network-to-network):
  [Branch LAN]---[Gateway A] ==== IPsec tunnel over internet ====> [Gateway B]---[HQ LAN / cloud VPC]
   hosts need no VPN software; gateways encrypt traffic between the two prefixes
```

| | Remote access | Site-to-site |
|---|---------------|--------------|
| Endpoints | User device to gateway | Gateway (router/firewall) to gateway |
| Typical protocols | IKEv2, SSL/TLS VPN, OpenVPN, WireGuard | IPsec (IKEv2), WireGuard, sometimes GRE over IPsec |
| Authentication | User identity (certificate, credentials + MFA, SSO) | Pre-shared key or device certificates |
| Uptime | On demand | Always on; often redundant tunnels with dynamic routing (BGP) |
| Example | Employee working from home | Branch office to HQ, on-prem data center to cloud VPC |

### IPsec

A suite of protocols that secures traffic at the network layer (L3), transparently to applications.

| Component | Role |
|-----------|------|
| **IKE (v2)** | Authenticates peers, negotiates algorithms, runs Diffie-Hellman, creates and rekeys SAs. Runs on **UDP 500** (UDP 4500 once NAT is detected) |
| **ESP** (Encapsulating Security Payload, **IP protocol 50**) | Encryption + integrity + anti-replay for the payload |
| **AH** (Authentication Header, **IP protocol 51**) | Integrity + authentication only (no encryption), including immutable outer IP header fields |
| **SA** (Security Association) | One-way agreement: algorithms, keys, lifetime, mode, identified by an **SPI** (Security Parameter Index). Two SAs per bidirectional flow |
| **SPD / SAD** | Security Policy Database (which traffic to protect, drop or bypass) / Security Association Database (active SAs and keys) |

**IKEv2 setup** (4 messages create the IKE SA and the first Child SA):

```
Initiator                                              Responder
IKE_SA_INIT: HDR, SAi1, KEi, Ni           ------->                       (algorithms, DH public value, nonce)
                                          <-------    HDR, SAr1, KEr, Nr [, CERTREQ]
             --- both derive keys from DH; everything below is encrypted (SK{...}) ---
IKE_AUTH:    HDR, SK{IDi, [CERT,] AUTH, SAi2, TSi, TSr}  ------->       (identity, proof, Child SA, traffic selectors)
                                          <-------    HDR, SK{IDr, [CERT,] AUTH, SAr2, TSi, TSr}
Later: CREATE_CHILD_SA (rekey / extra SAs), INFORMATIONAL (delete, dead-peer detection)
```

- Authentication: pre-shared key, certificates, or EAP (username/password, MFA) for remote users.
- IKEv1 needed more messages (Main Mode 6 + Quick Mode 3) and bolted-on extensions. IKEv2 has built-in NAT traversal, EAP and **MOBIKE** (keeps the tunnel when a phone switches between Wi-Fi and mobile data).
- Use strong DH groups (e.g. 14 = 2048-bit MODP, 19/20 = P-256/P-384, 31 = Curve25519); avoid groups 1, 2 and 5. Enable PFS for Child SA rekeys.

**ESP vs AH**

| | ESP | AH |
|---|-----|----|
| Confidentiality | Yes | No |
| Integrity / authentication | Yes (ESP header + payload) | Yes (payload + immutable outer IP fields) |
| Works through NAT | Yes, with NAT-T | No: NAT rewrites the authenticated IP header, so the check fails |
| Usage | Almost all deployments | Rare; ESP with integrity covers its use cases |

**Transport vs tunnel mode**

```
Original packet:      [IP hdr][TCP][Data]

ESP transport mode:   [IP hdr][ESP hdr][TCP][Data][ESP trailer][ICV]
                                       '--- encrypted --------'
                              '--- authenticated -------------'

ESP tunnel mode:      [New IP hdr][ESP hdr][Orig IP hdr][TCP][Data][ESP trailer][ICV]
                                           '--- encrypted ---------------------'
                                  '--- authenticated --------------------------'

ESP tunnel + NAT-T:   [New IP hdr][UDP 4500][ESP hdr][Orig IP hdr][TCP][Data][ESP trailer][ICV]
```

| | Transport mode | Tunnel mode |
|---|----------------|-------------|
| What is protected | Payload only; original IP header kept | Entire original packet, wrapped in a new IP header |
| Endpoints | The two communicating hosts | Usually gateways (also remote-access clients) |
| Hides internal addressing | No | Yes |
| Typical use | Host-to-host, or protecting a GRE/L2TP tunnel | Site-to-site and remote access |

**NAT traversal (NAT-T)**: ESP has no ports, so NAT/PAT devices cannot map it. IKEv2 detects NAT during IKE_SA_INIT (NAT_DETECTION payloads); if present, IKE moves to UDP 4500 and ESP is wrapped in UDP 4500, with keepalives to hold the NAT mapping open. Firewall ports for IPsec: **UDP 500, UDP 4500, IP protocol 50** (and 51 only if AH is used).

### SSL/TLS VPNs

- Use TLS (usually TCP 443), so they pass almost any firewall or hotel Wi-Fi that allows HTTPS.
- **Clientless**: a browser portal that reverse-proxies internal web apps (and RDP/SSH via HTML5). Only those apps are reachable, not the whole network.
- **Full-tunnel client**: installs a virtual network adapter, giving L3 access like IPsec. Cisco AnyConnect (now Cisco Secure Client) uses TLS for control and prefers DTLS over UDP for data, since tunneling over TCP hurts performance.
- Internet-facing VPN appliances from several major vendors have had repeated critical pre-authentication vulnerabilities, so patching them is urgent.

### OpenVPN

- Open source, runs in user space; uses TLS (OpenSSL) for the control channel (authentication, key exchange) and its own data channel (e.g. AES-GCM).
- Default port **UDP 1194**; can run over TCP (e.g. 443) to get through restrictive networks, at the cost of TCP-over-TCP "meltdown": inner and outer TCP both retransmit on loss and throughput collapses.
- `tun` device = routed L3 tunnel; `tap` device = bridged L2 (Ethernet) tunnel.
- Authentication with client certificates (own PKI), optionally plus username/password; `tls-crypt` encrypts the control channel too.

### WireGuard

- Modern L3 VPN, in the Linux kernel since 5.6; kernel or user-space implementations exist for other OSes. **UDP only**; 51820 is the conventional port.
- Fixed crypto, no negotiation: **Curve25519** (ECDH), **ChaCha20-Poly1305** (AEAD), **BLAKE2s** (hashing), HKDF, built on the Noise protocol framework. If a primitive breaks, the protocol is versioned rather than negotiated (no downgrade attacks).
- 1-RTT handshake; session keys rotate about every 2 minutes, giving forward secrecy.
- Small code base (roughly 4,000 lines for the kernel implementation), which makes audits feasible.
- **Cryptokey routing**: each peer is a public key plus `AllowedIPs`. Outbound, a destination IP selects the peer; inbound, a decrypted packet is accepted only if its source IP is in that peer's `AllowedIPs`.
- Silent to unauthenticated packets (port scans see nothing); roams automatically when a peer's IP changes.
- Trade-offs: no built-in user management or dynamic IP assignment (peers and tunnel IPs are static config); UDP can be blocked on some networks.

Minimal config (wg-quick format; keys are syntactically valid placeholders, generate real ones with `wg genkey | tee private.key | wg pubkey > public.key`):

```ini
# /etc/wireguard/wg0.conf on the client
[Interface]
PrivateKey = CLIENTxPRIVATExKEYxPLACEHOLDERxxxxxxxxxxxxA=
Address = 10.8.0.2/32
DNS = 10.8.0.1

[Peer]
PublicKey = SERVERxPUBLICxKEYxPLACEHOLDERxxxxxxxxxxxxxA=
Endpoint = vpn.example.com:51820
AllowedIPs = 10.8.0.0/24, 10.0.0.0/16      # split tunnel; use 0.0.0.0/0, ::/0 for full tunnel
PersistentKeepalive = 25                   # keep NAT mapping alive (seconds)
```

```ini
# /etc/wireguard/wg0.conf on the server
[Interface]
PrivateKey = SERVERxPRIVATExKEYxPLACEHOLDERxxxxxxxxxxxxA=
Address = 10.8.0.1/24
ListenPort = 51820

[Peer]
PublicKey = CLIENTxPUBLICxKEYxPLACEHOLDERxxxxxxxxxxxxxA=
AllowedIPs = 10.8.0.2/32
```

Bring up with `sudo wg-quick up wg0`, inspect with `sudo wg show`. `Address`, `DNS` and `PostUp` are wg-quick additions, not understood by plain `wg setconf`. For the server to route client traffic onward it also needs IP forwarding (`sysctl -w net.ipv4.ip_forward=1`) and usually NAT/masquerade.

## Comparison

| | IPsec (IKEv2) | SSL/TLS VPN | OpenVPN | WireGuard |
|---|---------------|-------------|---------|-----------|
| Layer | L3, kernel | L3 (client) or L7 portal (clientless) | L3 (`tun`) or L2 (`tap`), user space | L3, kernel |
| Transport | IKE UDP 500/4500; ESP = IP proto 50 | TLS on TCP 443, often DTLS on UDP | UDP 1194 default, or TCP | UDP (51820 by convention) |
| Crypto | Negotiated suites (AES-GCM, SHA-2, DH groups) | TLS cipher suites | TLS control channel, negotiated data cipher | Fixed: Curve25519, ChaCha20-Poly1305, BLAKE2s |
| Restrictive networks | Can be blocked (ESP, UDP 500/4500) | Best: looks like HTTPS | Good (TCP 443 option) | Fine if UDP is allowed |
| Performance | High (kernel, hardware offload) | Moderate | Moderate (user-space copies) | High (lean, kernel) |
| Configuration | Complex; vendor interop issues | Vendor product | Moderate; needs a PKI | Simple: keys + AllowedIPs |
| Native OS support | Built into Windows, macOS, iOS, Android | Vendor client or browser | Separate client | Official apps; Linux kernel |
| Typical use | Site-to-site, cloud VPN gateways | Corporate remote access | Self-hosted and consumer VPNs | Modern remote access, mesh VPNs (e.g. Tailscale) |

**IPsec vs SSL VPN in one line**: IPsec is an L3 standard ideal for always-on site-to-site links and native OS clients but is harder to configure and to get through NAT/firewalls; an SSL VPN rides on HTTPS, traverses almost any network and can grant per-application (clientless) access, but is vendor-specific.

## Split Tunnel vs Full Tunnel

| | Full tunnel | Split tunnel |
|---|-------------|--------------|
| Routing | All traffic (default route `0.0.0.0/0`, `::/0`) goes through the VPN | Only corporate prefixes (e.g. `10.0.0.0/8`) use the VPN; the rest goes directly to the internet |
| Security | All traffic passes corporate inspection, DLP and logging; protects users on public Wi-Fi | Internet traffic bypasses corporate controls; the device is attached to the internet and the corporate network at once |
| Performance | Hairpinning: SaaS and video traffic detours via HQ, adding latency and load on the VPN concentrator | Lower latency, much less VPN bandwidth |
| Pitfalls | Capacity planning | DNS leaks (internal names resolved by public DNS), IPv6 leaks if only IPv4 routes are tunneled |

Variants: **inverse split tunnel** (tunnel everything except a list, e.g. video-conferencing or Microsoft 365 endpoints) and **split DNS** (only internal domains go to corporate DNS).

## MTU and Overhead

Encapsulation adds headers, so a full 1500-byte inner packet no longer fits in a 1500-byte Ethernet MTU.

| Tunnel | Approximate overhead |
|--------|----------------------|
| GRE over IPv4 | 24 bytes (20 outer IP + 4 GRE) |
| WireGuard | 60 bytes over IPv4, 80 over IPv6 (outer IP + 8 UDP + 32 WireGuard), hence wg-quick's default MTU of 1420 |
| IPsec ESP tunnel mode | Roughly 50 to 80 bytes, depending on cipher, padding and NAT-T (+8 for UDP) |

- **Symptom**: ping, SSH and small pages work, but large downloads, file copies or some TLS handshakes hang. Cause: packets with DF set exceed the tunnel MTU and the ICMP "Fragmentation Needed" (IPv4 type 3 code 4) / "Packet Too Big" (ICMPv6 type 2) replies are blocked, breaking Path MTU Discovery (a **PMTUD black hole**).
- **Fixes**: lower the tunnel interface MTU; clamp TCP MSS on the gateway, e.g. `iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu`; allow those ICMP messages through firewalls.
- **Test**: send non-fragmentable pings of increasing size: Linux `ping -M do -s 1372 10.8.0.1`, macOS `ping -D -s 1372 10.8.0.1`, Windows `ping -f -l 1372 10.8.0.1` (payload + 28 bytes of IP/ICMP headers = packet size).

## VPN vs Proxy vs Zero Trust (ZTNA)

| | VPN | Proxy | ZTNA (Zero Trust Network Access) |
|---|-----|-------|----------------------------------|
| Layer / scope | L3: all IP traffic routed into the tunnel | L7 (HTTP) or L5 (SOCKS), only apps configured to use it | Per application, per session |
| Encryption | Yes, the tunnel | Not inherently (HTTPS through a proxy stays end-to-end TLS) | Yes (TLS/mTLS) |
| Access granted | Network-level: once connected, whole subnets are reachable | Whatever the proxy forwards | Only specific apps, after checking identity, device posture and context on every request |
| Trust model | Perimeter: inside the tunnel = trusted | N/A | "Never trust, always verify", least privilege |
| Stolen credentials | Attacker can scan and move laterally | N/A | Limited to the apps that user may access; apps are not exposed to the internet |
| Examples | IPsec, OpenVPN, WireGuard | Squid, SOCKS5, corporate web proxy | Google BeyondCorp, Cloudflare Access, Zscaler Private Access |

ZTNA is replacing remote-access VPNs in many organizations because it removes broad network access and the exposed VPN concentrator; site-to-site VPNs remain common.

## Consumer VPN Privacy Caveats

- A VPN **moves trust** from your ISP or Wi-Fi operator to the VPN provider, which can see your traffic metadata (destinations, timing, volume) and any unencrypted content.
- "No-logs" claims are hard to verify; independent audits, court records and jurisdiction are the only evidence. Free VPNs often monetize user data.
- It does **not** make you anonymous: cookies, logged-in accounts, browser fingerprinting and payment details still identify you. It does not stop malware or phishing.
- Leaks: DNS queries outside the tunnel, IPv6 traffic not tunneled, WebRTC exposing the real IP; a kill switch blocks traffic if the tunnel drops.
- Most sites already use HTTPS, so on public Wi-Fi the main gain is hiding DNS lookups and which sites you visit from the local network and ISP.
- Legitimate uses: untrusted Wi-Fi, hiding browsing from the ISP, censorship circumvention, geo-restricted content (may violate service terms).

## Interview Questions

1. **Q: IPsec vs SSL VPN?**
   **A:** IPsec works at L3 using IKE (UDP 500/4500) and ESP (IP protocol 50), is standardized and built into most OSes, and is the usual choice for site-to-site. SSL VPNs use TLS on port 443, pass through nearly any firewall or NAT, and can offer clientless per-application access, but they are vendor-specific and TCP-based tunnels can perform worse.

2. **Q: What are the pros and cons of split tunneling?**
   **A:** Pros: lower latency for internet and SaaS traffic and far less load on the VPN gateway. Cons: internet traffic bypasses corporate security controls, a compromised device bridges the internet and the corporate network, and DNS/IPv6 leaks are easier.

3. **Q: Transport mode vs tunnel mode in IPsec?**
   **A:** Transport mode keeps the original IP header and protects only the payload, typically host-to-host. Tunnel mode encrypts the entire original packet and adds a new outer IP header, hiding internal addresses; it is used between gateways and for remote access.

4. **Q: ESP vs AH, and why is AH rarely used?**
   **A:** ESP provides encryption plus integrity; AH provides only integrity, but also covers immutable outer IP header fields. AH breaks through NAT because NAT changes the authenticated header, and ESP with integrity already meets almost every need.

5. **Q: What is a Security Association and what does IKE do?**
   **A:** An SA is a one-way agreement on algorithms, keys and lifetime, identified by an SPI; a bidirectional flow needs two. IKE authenticates the peers, runs Diffie-Hellman to derive keys, negotiates and creates SAs, and rekeys them before they expire.

6. **Q: How does IPsec work through NAT?**
   **A:** NAT-T: IKE detects NAT during IKE_SA_INIT, then moves to UDP 4500 and encapsulates ESP in UDP so NAT devices can track it by port, sending keepalives to hold the mapping. Firewalls must allow UDP 500, UDP 4500 and IP protocol 50.

7. **Q: Why is WireGuard considered simpler and faster than IPsec or OpenVPN?**
   **A:** It uses one fixed modern cipher set (Curve25519, ChaCha20-Poly1305, BLAKE2s) with no negotiation, a 1-RTT handshake, a very small code base and an in-kernel implementation. Configuration is just key pairs and AllowedIPs (cryptokey routing).

8. **Q: Remote-access vs site-to-site VPN?**
   **A:** Remote access connects an individual device running a VPN client to a gateway, authenticated by user identity. Site-to-site connects two gateways permanently so entire networks (branch and HQ, or data center and cloud VPC) reach each other without client software on the hosts.

9. **Q: Over a VPN, ping works but large downloads hang. Why?**
   **A:** Most likely an MTU/PMTUD black hole: tunnel headers make full-size packets too big, and the ICMP "fragmentation needed" messages are blocked, so large packets are silently dropped. Fix by lowering the tunnel MTU, clamping TCP MSS, or allowing the ICMP messages.

10. **Q: VPN vs proxy?**
    **A:** A VPN tunnels all IP traffic from the device (or chosen routes) at L3 and encrypts it. A proxy relays only the traffic of applications configured to use it, at L7 or via SOCKS, and does not inherently encrypt anything.

11. **Q: What is ZTNA and why is it replacing VPNs?**
    **A:** Zero Trust Network Access grants access to individual applications after verifying user identity and device posture on each request, instead of placing the user on the network. It limits lateral movement after credential theft and removes the internet-exposed VPN concentrator.

12. **Q: Does a consumer VPN make you anonymous?**
    **A:** No. It hides your traffic from the local network and ISP but shifts that visibility to the VPN provider, and websites can still identify you through cookies, logins and fingerprinting. Its value depends on trusting the provider and on avoiding DNS, IPv6 and WebRTC leaks.

## Related Topics
- [Cryptography Basics](./cryptography-basics.md) - Diffie-Hellman, AEAD and forward secrecy used by every VPN
- [SSL/TLS Handshake](./ssl-tls.md) - the protocol under SSL VPNs and OpenVPN's control channel
- [Firewalls](./firewalls.md) - ports and protocols to allow; VPN gateways often run on the firewall
- [NAT](./nat.md) - why ESP needs NAT-T and why WireGuard uses keepalives
- [IP Addressing](./ip-addressing.md) - private address ranges used inside tunnels
