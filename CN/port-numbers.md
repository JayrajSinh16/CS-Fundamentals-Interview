# Port Numbers

Brief: A port is a 16-bit number (0-65535) in the TCP or UDP header that identifies an application endpoint on a host, letting many applications share one IP address. Servers listen on fixed, well-known ports; clients get temporary ephemeral ports from the OS. A connection is identified by its 5-tuple, which is why one server port can serve thousands of clients at once.

## Detailed Theory

### Basics
- Ports live in the transport header (source and destination port, 16 bits each), so the range is 0-65535.
- Port spaces are **per protocol**: TCP 53 and UDP 53 are different endpoints and can be bound by different sockets.
- Port 0 is reserved and never used on the wire; `bind()` to port 0 means "OS, choose a free ephemeral port for me".
- **Socket** = IP + port + protocol at one end; **connection** = the pair of endpoints (the 5-tuple).

### IANA Ranges

| Range | Name | Notes |
|-------|------|-------|
| 0-1023 | System / well-known | Assigned to standard services; privileged on Unix |
| 1024-49151 | User / registered | Registered with IANA by vendors (e.g., 3306 MySQL, 5432 PostgreSQL) |
| 49152-65535 | Dynamic / private / ephemeral | Never assigned; for temporary client ports |

### Ephemeral Ports: OS Defaults
The IANA suggestion is 49152-65535, but each OS chooses its own range:

| OS | Default range | Ports | How to check |
|----|---------------|-------|--------------|
| Linux | 32768-60999 | 28,232 | `sysctl net.ipv4.ip_local_port_range` |
| Windows Vista / Server 2008 and later | 49152-65535 | 16,384 | `netsh int ipv4 show dynamicport tcp` |
| macOS | 49152-65535 | 16,384 | `sysctl net.inet.ip.portrange.first net.inet.ip.portrange.last` |

**Why ephemeral ports?** The client does not need a fixed, known port: nobody connects *to* it. Letting the OS pick a free one avoids conflicts, makes each of a host's connections to the same server distinguishable, and randomized source ports make blind spoofing harder (DNS source-port randomization is a key defence against cache poisoning).

### Common Ports

| Port | Protocol | Service | Notes |
|------|----------|---------|-------|
| 20, 21 | TCP | FTP data, control | Active mode uses 20 for data; see [FTP Modes](./ftp.md) |
| 22 | TCP | SSH (also SCP, SFTP) | |
| 23 | TCP | Telnet | Plaintext, avoid |
| 25 | TCP | SMTP | Server-to-server mail relay |
| 587 | TCP | SMTP submission | Client to mail server, STARTTLS |
| 465 | TCP | SMTPS submission | Implicit TLS |
| 53 | UDP and TCP | DNS | TCP for zone transfers and truncated (large) responses |
| 67, 68 | UDP | DHCP server, client | See [DHCP](./dhcp.md) |
| 69 | UDP | TFTP | |
| 80 | TCP | HTTP | |
| 110 / 995 | TCP | POP3 / POP3S | |
| 123 | UDP | NTP | |
| 143 / 993 | TCP | IMAP / IMAPS | See [Email Protocols](./email-protocols.md) |
| 161, 162 | UDP | SNMP agent, traps | |
| 389 / 636 | TCP | LDAP / LDAPS | |
| 443 | TCP and UDP | HTTPS | UDP 443 carries HTTP/3 over QUIC |
| 445 | TCP | SMB | |
| 500, 4500 | UDP | IPsec IKE, NAT-T | See [VPN Basics](./vpn.md) |
| 853 | TCP | DNS over TLS | |
| 3306 | TCP | MySQL | |
| 3389 | TCP (also UDP) | RDP | |
| 5432 | TCP | PostgreSQL | |
| 6379 | TCP | Redis | |
| 8080 | TCP | HTTP alternate | Dev servers, proxies; just a convention |
| 27017 | TCP | MongoDB | |

### Multiplexing and the 5-Tuple
A TCP connection is uniquely identified by **(protocol, source IP, source port, destination IP, destination port)**. Only the full tuple must be unique, so a server listening on one port can hold many connections at once:

```
                         Server 203.0.113.10, listening socket on :443
Client A 198.51.100.4:52001  --->  (TCP, 198.51.100.4, 52001, 203.0.113.10, 443)  accepted socket 1
Client A 198.51.100.4:52002  --->  (TCP, 198.51.100.4, 52002, 203.0.113.10, 443)  accepted socket 2
Client B 192.0.2.77:52001    --->  (TCP, 192.0.2.77,   52001, 203.0.113.10, 443)  accepted socket 3
```

- `accept()` returns a new socket per connection; all share local port 443. The kernel demultiplexes incoming segments by the full 4-tuple (plus protocol).
- The server's limit is memory and file descriptors, not ports.
- The client's limit: connections from one client IP to one server IP:port are bounded by the ephemeral range (about 28K on Linux by default). Proxies and NAT gateways hit this; sockets in TIME_WAIT keep holding ports (see [TCP Handshake & Termination](./tcp-handshake-termination.md)). Fixes: connection pooling / keep-alive, a wider port range, more source IPs, Linux `net.ipv4.tcp_tw_reuse` for outgoing connections.
- UDP has no connections: one socket receives datagrams from any peer, and `recvfrom()` returns the sender's IP:port.

### Binding Rules
- By default only one socket may bind a given (protocol, local IP, local port); a second `bind()` fails with **EADDRINUSE** ("Address already in use").
- `0.0.0.0:80` (wildcard, all interfaces) conflicts with `192.168.1.5:80` on the same protocol; how SO_REUSEADDR relaxes this differs by OS.
- On Linux an IPv6 wildcard socket (`[::]:80`) also accepts IPv4 by default (IPV6_V6ONLY off), so a separate `0.0.0.0:80` bind fails unless the IPv6 socket sets IPV6_V6ONLY.
- Different protocols never conflict: a TCP and a UDP socket can both bind port 53.

### SO_REUSEADDR vs SO_REUSEPORT

| Option | Linux / BSD behaviour | Typical use |
|--------|----------------------|-------------|
| **SO_REUSEADDR** | Lets a server bind its port while old connections on it are still in TIME_WAIT. Does not let two TCP sockets listen on the same IP:port. For UDP multicast, lets several receivers bind the same port | Set on every server socket so restarts do not fail with "Address already in use" |
| **SO_REUSEPORT** | Linux 3.9+: several sockets that all set it (same user) can bind the exact same IP:port; the kernel spreads incoming connections/datagrams across them by hashing the 4-tuple. BSD/macOS have the option with different semantics | Multi-process servers (e.g., nginx `reuseport`), one listener per CPU core |

**Windows differs**: SO_REUSEADDR lets a socket bind a port another socket is actively using (a port-hijacking risk), which is why Windows has **SO_EXCLUSIVEADDRUSE**; there is no SO_REUSEPORT.

### Privileged Ports (Unix)
- Binding a port below 1024 requires root or, on Linux, the **CAP_NET_BIND_SERVICE** capability. Linux makes the cutoff configurable with `net.ipv4.ip_unprivileged_port_start`. Windows has no such restriction; recent macOS allows non-root binds below 1024 on the wildcard address only.
- Ways to serve port 80/443 without running as root:

```bash
sudo setcap 'cap_net_bind_service=+ep' /usr/local/bin/myserver   # grant only this capability
sudo iptables -t nat -A PREROUTING -p tcp --dport 80 -j REDIRECT --to-ports 8080
# Or: app listens on 8080 behind a reverse proxy / load balancer that owns 80/443
```

## Practical Examples

### Who Is Listening / Using a Port

```bash
# Linux
ss -tulpn                              # TCP+UDP listeners, numeric, with process (sudo to see all)
ss -tn state established '( sport = :443 )'   # established connections on local port 443
sudo lsof -i :8080                     # which process uses port 8080

# macOS (and Linux)
lsof -i -P -n                          # all network sockets, numeric ports and hosts
lsof -iTCP -sTCP:LISTEN -P -n          # TCP listeners only

# Windows (cmd)
netstat -ano                           # all sockets, numeric, with owning PID
netstat -ano | findstr :443
tasklist /FI "PID eq 1234"             # map PID to process name
```

### Python: Fixed Server Port, Ephemeral Client Ports

```python
import socket

# Server socket. Port 0 = "OS, pick a free port" (a real server uses a fixed one, e.g. 8080)
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.bind(("127.0.0.1", 0))
srv.listen()
port = srv.getsockname()[1]
print("server listening on", srv.getsockname())

# A second socket cannot bind the same (IP, port, protocol) while the first holds it
dup = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    dup.bind(("127.0.0.1", port))
except OSError as e:
    print("second bind failed:", e.strerror)
dup.close()

# Two clients: the OS gives each its own ephemeral source port
clients = [socket.create_connection(("127.0.0.1", port)) for _ in range(2)]
for _ in clients:
    conn, peer = srv.accept()          # new socket per connection, same local port
    print("TCP", peer, "->", conn.getsockname())
    conn.close()
for c in clients:
    c.close()
srv.close()
```

Sample output (port numbers vary):
```
server listening on ('127.0.0.1', 49922)
second bind failed: Address already in use
TCP ('127.0.0.1', 49923) -> ('127.0.0.1', 49922)
TCP ('127.0.0.1', 49924) -> ('127.0.0.1', 49922)
```

## Interview Questions

1. **Q: What are the IANA port ranges?**
   **A:** 0-1023 well-known/system, 1024-49151 registered/user, 49152-65535 dynamic/private (ephemeral). OSes may use a different ephemeral range: Linux defaults to 32768-60999, Windows Vista+ to 49152-65535.

2. **Q: Why do clients use ephemeral ports?**
   **A:** Nobody needs to reach the client at a known port, so the OS assigns any free one. This avoids conflicts, keeps each connection's 5-tuple unique (several connections from one host to the same server differ only by source port), and randomization helps against spoofing.

3. **Q: How can one server port (443) handle thousands of clients?**
   **A:** Connections are identified by the full 5-tuple, not the server port alone. Each client IP:port pair makes a distinct tuple, and `accept()` creates a separate socket for each connection, all sharing local port 443.

4. **Q: Can two applications bind the same port?**
   **A:** Not normally: binding the same protocol, IP and port fails with EADDRINUSE. Exceptions: different protocols (TCP vs UDP), different specific local IPs, or SO_REUSEPORT on Linux where all sockets opt in and the kernel load-balances among them.

5. **Q: What does SO_REUSEADDR do?**
   **A:** On Linux/BSD it lets a server bind a port that still has connections in TIME_WAIT, so a restarted server does not fail with "Address already in use"; it does not allow two active TCP listeners on the same IP:port. On Windows it is more dangerous: it permits binding a port already in use, hence SO_EXCLUSIVEADDRUSE.

6. **Q: When does DNS use TCP instead of UDP?**
   **A:** For zone transfers, and when a response does not fit the UDP size limit (512 B classically, larger with EDNS): the server sets the TC (truncated) bit and the client retries over TCP. DNS over TLS uses TCP 853.

7. **Q: What are privileged ports, and how do you run a web server on 80 without root?**
   **A:** On Unix only root may bind ports below 1024. Options: grant CAP_NET_BIND_SERVICE with `setcap`, redirect 80 to 8080 with iptables, lower `ip_unprivileged_port_start`, or put the app behind a reverse proxy or load balancer.

8. **Q: How do you find which process is using port 8080?**
   **A:** Linux: `ss -tulpn` or `sudo lsof -i :8080`; macOS: `lsof -iTCP:8080 -P -n`; Windows: `netstat -ano | findstr :8080`, then `tasklist /FI "PID eq <pid>"`.

9. **Q: What is ephemeral port exhaustion and how do you fix it?**
   **A:** A client (often a proxy or NAT gateway) opening many short connections to one destination runs out of source ports, partly because closed connections sit in TIME_WAIT. Fix with connection pooling/keep-alive, a wider port range, extra source IPs, or `tcp_tw_reuse` on Linux.

10. **Q: What is the difference between 25, 465 and 587?**
    **A:** 25 is SMTP relay between mail servers; 587 is mail submission from clients, upgraded with STARTTLS; 465 is submission over implicit TLS.

11. **Q: What does binding to port 0 or to 0.0.0.0 mean?**
    **A:** Port 0 asks the OS to choose a free ephemeral port (read it back with `getsockname()`). Address 0.0.0.0 is the IPv4 wildcard: listen on all local interfaces, whereas 127.0.0.1 accepts only local connections.

## Related Topics
- [TCP vs UDP](./tcp-vs-udp.md) - the transport headers that carry the ports
- [Socket Programming](./socket-programming.md) - bind, listen, accept and connect in code
- [TCP Handshake & Termination](./tcp-handshake-termination.md) - TIME_WAIT and why ports stay busy after close
- [NAT Working](./nat.md) - PAT rewrites source ports to share one public IP
- [Network Commands](./network-commands.md) - more on ss, netstat and lsof
