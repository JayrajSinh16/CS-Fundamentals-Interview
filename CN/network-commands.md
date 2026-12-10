# Network Commands

Brief: A small set of CLI tools covers almost all network troubleshooting: ping and traceroute/mtr for reachability and path, dig/nslookup for DNS, ip/ifconfig/ipconfig and route tables for local configuration, ss/netstat for sockets, arp for L2 neighbors, nc and curl for TCP and HTTP, tcpdump for packets and iperf3 for throughput. Work bottom-up through the layers and know each tool's flags on Linux, macOS and Windows.

## Detailed Theory

### ping: Reachability, RTT, Loss
- Sends **ICMP Echo Request** (type 8) and waits for **Echo Reply** (type 0). Tests L3 reachability only.
- Output: one line per reply with `icmp_seq`, `ttl` (remaining TTL on the reply; initial values are typically 64 on Linux/macOS, 128 on Windows, 255 on many routers) and `time` (RTT). Summary: % packet loss and min/avg/max/stddev (macOS) or mdev (Linux), a rough jitter indicator.
```
$ ping -c 3 192.0.2.10                         # macOS output shown; Windows: ping -n 3
64 bytes from 192.0.2.10: icmp_seq=0 ttl=57 time=21.4 ms
...
3 packets transmitted, 3 packets received, 0.0% packet loss
round-trip min/avg/max/stddev = 20.9/21.3/21.7/0.3 ms
```

| Purpose | Linux | macOS | Windows |
|---------|-------|-------|---------|
| Count | `-c 4` (default: forever) | `-c 4` (default: forever) | `-n 4` (default: 4); `-t` forever |
| Interval | `-i 0.2` | `-i 0.2` | n/a |
| Payload size | `-s 1472` (default 56) | `-s 1472` (default 56) | `-l 1472` (default 32) |
| Don't Fragment | `-M do` | `-D` | `-f` |
| Set TTL | `-t 5` | `-m 5` | `-i 5` |

- Path MTU test: `ping -D -s 1472 host` (macOS), `ping -M do -s 1472 host` (Linux), `ping -f -l 1472 host` (Windows). 1472 + 8 (ICMP) + 20 (IP) = 1500; if it fails but smaller sizes work, something on the path has a smaller MTU.
- No reply does not prove the host is down: ICMP is often filtered by firewalls.

### traceroute / tracert: The Path
- Sends probes with **TTL = 1, 2, 3, ...**. Each router that decrements TTL to 0 drops the probe and returns **ICMP Time Exceeded** (type 11), revealing itself and the RTT to it. The destination answers differently: ICMP Port Unreachable for UDP probes, Echo Reply for ICMP probes, SYN-ACK/RST for TCP probes.
- **Probe type differs by OS**: Linux/macOS `traceroute` sends **UDP** to high ports (base 33434) by default; Windows `tracert` sends **ICMP Echo**. Each sends 3 probes per hop. Default max hops: 30 on Linux and Windows, 64 on macOS.
```
traceroute -n example.com          # Linux/macOS, -n = no reverse DNS (faster)
traceroute -I example.com          # ICMP probes (Linux needs root)
sudo traceroute -T -p 443 host     # Linux: TCP SYN to port 443 (gets through firewalls that allow HTTPS)
sudo traceroute -P TCP -e -p 443 host   # macOS equivalent (-e keeps the port fixed; last hop may show as lost)
tracert -d example.com             # Windows, -d = no DNS; -h 20 = max hops
tracepath example.com              # Linux, no root, also reports path MTU
```
Reading the output (practical example, illustrative):
```
$ traceroute -n example.com
 1  192.168.1.1     1.1 ms   1.0 ms   1.0 ms     home router
 2  10.20.0.1       8.4 ms   7.9 ms   8.1 ms     ISP access
 3  * * *                                        no ICMP reply: rate-limited or filtered, fine if later hops answer
 4  198.51.100.9    9.9 ms  45.3 ms  10.0 ms     one spike, later hops normal: router deprioritizes ICMP, not a problem
 5  198.51.100.33  95.2 ms  96.0 ms  94.9 ms     jump that persists to the end: real (long-haul link or congestion)
 6  203.0.113.10   97.9 ms  98.0 ms  97.7 ms     destination
```
- A problem is latency or loss that **starts at hop N and continues to the destination**. A jump can simply be distance (e.g. an ocean crossing at ~5 ms per 1,000 km one way).
- RTTs include the **return path**, which may differ (asymmetric routing). With ECMP, different probes can show different routers on the same hop.

### mtr: traceroute + ping Continuously
- Probes every hop repeatedly and shows per-hop `Loss%`, `Snt`, `Last`, `Avg`, `Best`, `Wrst`, `StDev`; much better than one traceroute for intermittent issues.
- `mtr -rwc 100 example.com` (report mode, wide, 100 cycles); `-n` no DNS; `-T` TCP, `-u` UDP probes. Install via package manager/Homebrew. Windows alternatives: `pathping` (built in), WinMTR.
- Same rule as traceroute: loss at one middle hop that does not continue to later hops is ICMP rate limiting, not real loss.

### dig / nslookup: DNS (brief; see [DNS](./dns.md))
```
dig example.com                 # full answer: status, ANSWER section, TTL, query time, server used
dig +short example.com A        # just the addresses
dig @1.1.1.1 example.com        # ask a specific resolver (compare with the default one)
dig +trace example.com          # walk root -> TLD -> authoritative
dig -x 192.0.2.10               # reverse (PTR) lookup
nslookup example.com 8.8.8.8    # available on all three OSes
```
- Read `status:` first: NOERROR (fine), NXDOMAIN (name does not exist), SERVFAIL (resolver failed, often DNSSEC or authoritative server problems). `aa` flag = authoritative answer; nslookup's "Non-authoritative answer" means it came from a recursive resolver.
- dig and nslookup query DNS servers directly and **bypass the hosts file and OS resolver cache**. To see what applications get: `getent hosts name` (Linux), `dscacheutil -q host -a name name` (macOS), or `ping name` on any OS.
- Resolver config: `resolvectl status` or `/etc/resolv.conf` (Linux), `scutil --dns` (macOS), `ipconfig /all` (Windows). Flush cache: `resolvectl flush-caches`, `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder`, `ipconfig /flushdns`.

### ip / ifconfig / ipconfig: Interfaces
```
ip -br addr        ip link        ip -s link       # Linux: addresses, link state, error/drop counters
ifconfig en0       ipconfig getifaddr en0          # macOS (ifconfig is deprecated on Linux)
ipconfig /all      ipconfig /release   ipconfig /renew   # Windows: MAC, DHCP server, lease, DNS servers
```
- Check: interface UP/RUNNING, an IP in the expected subnet, correct netmask, gateway and DNS servers, MTU.
- An address in **169.254.0.0/16** (link-local/APIPA) means the host failed to get a DHCP lease.

### ip route / netstat -rn / route print: Routing Table
```
ip route                          # Linux: "default via 192.168.1.1 dev eth0 ..."
ip route get 1.1.1.1              # which route, interface and source IP would be used
netstat -rn                       # macOS (also Linux legacy); flags U=up, G=gateway, H=host route
route -n get 1.1.1.1              # macOS equivalent of "ip route get"
route print                       # Windows; PowerShell: Get-NetRoute, Find-NetRoute -RemoteIPAddress 1.1.1.1
```
- Look for a **default route** (0.0.0.0/0 or `default`) via the correct gateway; with a VPN up, check whether more-specific routes send traffic into the tunnel (longest prefix match wins).

### ss / netstat: Sockets and Ports
```
ss -tulpn                          # Linux: TCP+UDP, listening, process, numeric
ss -tan state established          # established TCP connections
ss -ti                             # per-connection TCP internals: rtt, cwnd, retrans
netstat -an -p tcp                 # macOS (address and port shown as 127.0.0.1.8080)
lsof -nP -iTCP -sTCP:LISTEN        # macOS/Linux: listening sockets with process
lsof -nP -i :8080                  # who uses port 8080
netstat -ano                       # Windows: all connections with PID; netstat -b shows the exe (admin)
Get-NetTCPConnection -State Listen # Windows PowerShell
```
- `127.0.0.1:8080` = only local clients can connect; `0.0.0.0:8080` or `*:8080` = all interfaces. Binding to loopback is the classic "works locally, not remotely" cause.
- States: many **TIME_WAIT** = lots of short-lived connections closed by this side (normal, can exhaust ports); many **CLOSE_WAIT** = the application is not closing sockets after the peer closed (bug); stuck **SYN_SENT** = remote not answering (filtered or down). See [TCP Handshake & Termination](./tcp-handshake-termination.md).

### arp / ip neigh: L2 Neighbors
```
arp -a                            # all OSes: IP -> MAC cache
ip neigh                          # Linux: states REACHABLE, STALE, FAILED, INCOMPLETE
ndp -a                            # macOS IPv6 neighbors; Linux "ip -6 neigh"; Windows Get-NetNeighbor
sudo arp -d 192.168.1.1           # delete an entry (macOS/Linux; Windows: arp -d 192.168.1.1)
```
- Gateway entry missing, `(incomplete)` or FAILED: the host cannot reach the gateway at L2 (cable, Wi-Fi, VLAN, wrong subnet).
- Two IPs (e.g. gateway and another host) mapping to the same MAC may indicate ARP spoofing. See [ARP](./arp.md).

### curl: HTTP(S) End to End
```
curl -v https://example.com                    # verbose: resolved IP, TCP connect, TLS version/cert, headers
curl -I https://example.com                    # HEAD request: status line and headers only
curl -L -v http://example.com                  # follow redirects (spot redirect loops)
curl --resolve example.com:443:192.0.2.10 https://example.com   # pin a server IP, keep Host/SNI
# also: -4/-6 force IPv4/IPv6, --connect-timeout 5, -m 10 (max total seconds), -k (skip cert check; testing only)
curl -s -o /dev/null -w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total} code=%{http_code}\n' https://example.com
```
- In `-v` output: `*` lines are curl's info (connection, TLS), `>` request sent, `<` response received.
- `-w` times are **cumulative from the start**, so subtract to get phases. Illustrative result `dns=0.012 tcp=0.045 tls=0.080 ttfb=0.230 total=0.250`:

| Phase | Calculation | Value | Points to |
|-------|-------------|-------|-----------|
| DNS | time_namelookup | 12 ms | Slow resolver if large |
| TCP handshake | connect - namelookup | 33 ms | About 1 RTT |
| TLS handshake | appconnect - connect | 35 ms | 1 RTT (TLS 1.3) + crypto |
| Server wait | starttransfer - appconnect | 150 ms | Backend time + 1 RTT |
| Download | total - starttransfer | 20 ms | Body size / bandwidth |

- On Windows 10+, `curl.exe` is built in; in Windows PowerShell 5.1, plain `curl` is an alias for `Invoke-WebRequest`, so type `curl.exe`.

### nc (netcat): Raw TCP/UDP
```
nc -vz example.com 443            # is the TCP port reachable? (Windows: Test-NetConnection example.com -Port 443)
nc -vzu 192.0.2.53 53             # UDP "scan": unreliable, UDP has no handshake to confirm
nc -l 8080                        # listen (BSD/macOS and OpenBSD nc; traditional netcat: nc -l -p 8080)
printf 'GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n' | nc example.com 80
```
- **Connection refused** = host reachable, got RST: nothing listening on that port. **Timed out** = no response at all: a firewall drops packets, or the host/route is down.

### tcpdump: Packet Capture
```
sudo tcpdump -i any -nn port 53                    # Linux, all interfaces, DNS (macOS: -i en0 or -i all)
sudo tcpdump -i en0 -nn host 192.0.2.10 and tcp port 443
sudo tcpdump -i eth0 -nn 'tcp[tcpflags] & (tcp-syn|tcp-rst) != 0'   # SYNs and RSTs only
sudo tcpdump -i eth0 -w capture.pcap -c 1000       # save for Wireshark; read back with -r
```
- Flags: `-i` interface, `-n`/`-nn` no name/port resolution, `-c` count, `-w`/`-r` write/read pcap, `-v` verbose, `-A` ASCII payload, `-X` hex+ASCII. Filters (BPF): `host`, `net`, `port`, `src`/`dst`, `tcp`/`udp`/`icmp`, combined with `and`/`or`/`not`.
- Illustrative line: `IP 192.0.2.10.51514 > 203.0.113.10.443: Flags [S], seq 1000, win 65535, length 0`. TCP flags: `[S]` SYN, `[S.]` SYN-ACK, `[.]` ACK, `[P.]` PSH-ACK, `[F.]` FIN, `[R]` RST. Repeated `[S]` with no `[S.]` = SYN not answered (filtered); `[S]` then `[R]` = port closed.
- On Windows use Wireshark or the built-in `pktmon`.

### iperf3: Throughput
```
iperf3 -s                         # on the server (default port 5201)
iperf3 -c server                  # TCP test, 10 s by default, client sends
iperf3 -c server -R -P 4 -t 30    # reverse direction, 4 parallel streams, 30 s
iperf3 -c server -u -b 50M        # UDP at 50 Mbit/s: reports jitter and lost datagrams
```
- Compare sender vs receiver rates; `Retr` = TCP retransmissions. If one stream is slow but `-P 4` fills the link, suspect window/RTT limits (see [Latency, Bandwidth, Throughput](./latency-bandwidth-throughput.md)).

### Windows netsh (selected)
- `netsh interface ip show config` (addresses, gateway, DNS), `netsh wlan show interfaces` (Wi-Fi signal, rate), `netsh winsock reset` and `netsh int ip reset` (repair a broken stack, then reboot).

## Linux / macOS / Windows Equivalents

| Task | Linux | macOS | Windows |
|------|-------|-------|---------|
| Ping 4 times | `ping -c 4 host` | `ping -c 4 host` | `ping -n 4 host` |
| Trace path | `traceroute`, `tracepath`, `mtr` | `traceroute`, `mtr` (Homebrew) | `tracert`, `pathping` |
| Interface IPs | `ip addr` | `ifconfig` | `ipconfig /all` |
| Routing table | `ip route` | `netstat -rn` | `route print` |
| Route used for an IP | `ip route get IP` | `route -n get IP` | `Find-NetRoute -RemoteIPAddress IP` |
| Listening ports | `ss -tulpn` | `lsof -nP -iTCP -sTCP:LISTEN` | `netstat -ano`, `Get-NetTCPConnection -State Listen` |
| ARP/neighbors | `ip neigh` | `arp -a` | `arp -a`, `Get-NetNeighbor` |
| DNS lookup | `dig`, `getent hosts` | `dig`, `dscacheutil -q host -a name` | `nslookup`, `Resolve-DnsName` |
| DNS config | `resolvectl status` | `scutil --dns` | `ipconfig /all` |
| Flush DNS cache | `resolvectl flush-caches` | `sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder` | `ipconfig /flushdns` |
| TCP port test | `nc -vz host 443` | `nc -vz host 443` | `Test-NetConnection host -Port 443` |
| HTTP request | `curl` | `curl` | `curl.exe` |
| Packet capture | `tcpdump` | `tcpdump` | Wireshark, `pktmon` |

## Troubleshooting Workflow: "The Website Doesn't Load"

Work bottom-up; each step rules out a layer.

| Step | Layer | Check | Command | If it fails |
|------|-------|-------|---------|-------------|
| 1 | L1/L2 | Link up, Wi-Fi associated, gateway MAC known | `ip link`, `ifconfig en0`, `arp -a` | Cable, Wi-Fi, switch port, VLAN |
| 2 | L3 local | Valid IP (not 169.254.x.x), mask, default route | `ip addr`, `ip route`, `ipconfig /all` | DHCP or static config |
| 3 | L3 local | Gateway reachable | `ping 192.168.1.1` | LAN problem |
| 4 | L3 remote | Internet reachable by IP (no DNS involved) | `ping 1.1.1.1`, `traceroute -n 1.1.1.1` | ISP/router/firewall; traceroute shows where it stops |
| 5 | DNS | Name resolves; compare resolvers | `dig example.com`, `dig @1.1.1.1 example.com` | Resolver down, wrong DNS server, hosts-file override |
| 6 | L4 | TCP port open | `nc -vz example.com 443` | Refused: service down. Timeout: firewall/proxy |
| 7 | TLS | Handshake and certificate valid | `curl -v https://example.com`, `openssl s_client -connect example.com:443 -servername example.com` | Expired/mismatched cert, clock skew, TLS interception |
| 8 | L7 | HTTP status and content | `curl -I`, `curl -L -v` | 4xx/5xx, redirect loop, server issue |

- Works by IP but not by name: DNS. Works for curl but not the browser: browser cache, proxy settings, extensions, HSTS. Works on another network: local firewall, proxy or ISP. Only IPv6 fails: compare `curl -4` and `curl -6`.

## Ping vs curl Testing

| Aspect | ping | curl |
|--------|------|------|
| Layer | L3 (ICMP) | L7 (HTTP over TCP and TLS) |
| Proves | Host's IP is reachable and answers ICMP | DNS, TCP port, TLS and the web application all work |
| Measures | RTT, jitter, loss | DNS, connect, TLS, TTFB and total time; status code |
| False negative | ICMP blocked but website fine | Rare (e.g. client-side proxy/cert issues) |
| False positive | Host answers ping but web server is down or returns 500 | Rare |
| Use for | Basic connectivity and path quality | Is the service actually working, and which phase is slow |

## Interview Questions

1. **Q: How do you debug a DNS problem?**
   **A:** Check the configured resolvers (`scutil --dns`, `resolvectl status`, `ipconfig /all`), then query with `dig name` and compare with a public resolver (`dig @1.1.1.1 name`). Read the status (NXDOMAIN vs SERVFAIL), use `dig +trace` to find the failing delegation, check for hosts-file overrides with `getent hosts`, and flush the local cache if records changed.

2. **Q: What is the difference between testing with ping and with curl?**
   **A:** ping sends ICMP and only proves L3 reachability; it can fail when ICMP is blocked and succeed when the web server is down. curl performs DNS, TCP, TLS and HTTP, so it proves the service works end to end and its timing variables show which phase is slow.

3. **Q: How does traceroute work?**
   **A:** It sends probes with increasing TTL starting at 1; each router that decrements TTL to zero returns ICMP Time Exceeded, revealing one hop at a time, until the destination responds. Linux/macOS send UDP probes by default and Windows tracert sends ICMP Echo.

4. **Q: traceroute shows `* * *` at a hop but the destination is reachable. Is there a problem?**
   **A:** Usually not: that router does not send or rate-limits ICMP Time Exceeded, or a firewall filters it. It only matters if all hops after it also time out or loss continues to the destination.

5. **Q: How do you locate a high-latency hop?**
   **A:** Run `traceroute -n` or better `mtr -rwc 100` and look for the hop where latency or loss increases and stays high for every later hop; isolated spikes at one middle hop are ICMP deprioritization. Remember a jump may just be geographic distance.

6. **Q: "Connection refused" vs "connection timed out"?**
   **A:** Refused means the host replied with a TCP RST: it is reachable but nothing listens on that port. Timed out means no reply at all: a firewall is silently dropping packets or the host or route is down.

7. **Q: How do you find which process is listening on port 8080?**
   **A:** Linux `ss -tlpn 'sport = :8080'` or `lsof -nP -i :8080`; macOS `lsof -nP -i :8080`; Windows `netstat -ano | findstr :8080` then look up the PID, or `Get-NetTCPConnection -LocalPort 8080`.

8. **Q: A service works with curl on the server but not from other machines. What do you check?**
   **A:** Whether it listens on 127.0.0.1 instead of 0.0.0.0 (`ss -tlpn`), the host firewall and cloud security groups, then `nc -vz` from the client to distinguish refused from timed out, and the route between them.

9. **Q: How do you break down where the time goes in a slow HTTPS request?**
   **A:** Use `curl -w` with time_namelookup, time_connect, time_appconnect, time_starttransfer and time_total; they are cumulative, so subtracting gives DNS, TCP handshake, TLS handshake, server processing and download times.

10. **Q: Many connections in CLOSE_WAIT or TIME_WAIT: what does it mean?**
    **A:** CLOSE_WAIT means the peer closed but the local application never called close, typically a socket leak bug. TIME_WAIT is normal on the side that closed first and lasts 2 x MSL; large numbers indicate many short connections and can exhaust ephemeral ports, fixed by connection reuse.

11. **Q: How would you measure bandwidth between two hosts?**
    **A:** Run `iperf3 -s` on one and `iperf3 -c host` on the other, test both directions with `-R`, try parallel streams with `-P`, and use `-u -b <rate>` to measure UDP jitter and loss.

12. **Q: How do you capture connection setup and teardown packets (SYN, FIN, RST) for one server?**
    **A:** `sudo tcpdump -nn -i eth0 host <server> and 'tcp[tcpflags] & (tcp-syn|tcp-fin|tcp-rst) != 0'`, or write a full capture with `-w file.pcap` and inspect it in Wireshark. Repeated SYNs without a SYN-ACK point to filtering; a SYN answered by RST means the port is closed.

## Related Topics
- [DNS](./dns.md) - record types, resolution steps and more dig usage
- [Latency, Bandwidth, Throughput](./latency-bandwidth-throughput.md) - interpreting RTT, jitter and iperf3 results
- [ARP](./arp.md) - what `arp -a` and `ip neigh` show
- [TCP 3-way Handshake & 4-way Termination](./tcp-handshake-termination.md) - TCP states seen in ss/netstat
- [HTTP/HTTPS](./http-https.md) - status codes and headers seen in curl output
