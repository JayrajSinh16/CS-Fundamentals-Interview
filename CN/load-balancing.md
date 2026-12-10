# Load Balancing

Brief: A load balancer spreads client traffic across a pool of servers behind one address, removes unhealthy servers from the pool, and lets you scale horizontally. This page covers the networking side: what the load balancer does to packets and connections at Layer 4 vs Layer 7, how return traffic flows, and how traffic is spread globally. Algorithms, HA architectures and cloud products are covered in depth in [System Design: Load Balancers](../System_Design/load-balancers.md).

## Detailed Theory

### Where a Load Balancer Sits
```
                        VIP 203.0.113.10:443
Clients ──Internet──▶  ┌───────────────┐
                       │ Load Balancer │──▶ 10.0.1.11:8080  (healthy)
                       │  (VIP owner)  │──▶ 10.0.1.12:8080  (healthy)
                       └───────────────┘──X 10.0.1.13:8080  (failed health check)
```
- Clients connect to a **Virtual IP (VIP)**, not to any one server.
- The LB picks a backend using an algorithm and a health-check view of the pool.

### Layer 4 vs Layer 7

| Aspect | Layer 4 (transport) | Layer 7 (application) |
|--------|---------------------|-----------------------|
| Decides using | IPs, ports, protocol (the 5-tuple) | HTTP method, path, host, headers, cookies |
| TCP connections | Can forward one client flow as-is | Terminates client TCP, opens a second connection to the backend |
| TLS | Passthrough (can still route on SNI) | Usually terminates TLS, can re-encrypt to backend |
| Sees payload? | No | Yes: can rewrite, compress, cache, block |
| Cost and speed | Cheaper, faster, protocol-agnostic (any TCP/UDP) | More CPU and memory per request, HTTP/gRPC-aware |
| Typical uses | Databases, game servers, raw TCP/UDP, first tier at huge scale | Web apps, path-based routing, canary releases |

```
Layer 4 (NAT mode):    Client ── TCP flow ──▶ LB (rewrites dst IP/port) ──▶ Backend

Layer 7 (full proxy):  Client ── TCP+TLS #1 ──▶ LB ── TCP (+TLS) #2 ──▶ Backend
                                         (two separate connections)
```

### Forwarding Modes and Return Traffic
- **NAT mode (DNAT)**: the LB rewrites the destination to the chosen backend. Replies must route back through the LB so it can rewrite the source back to the VIP (the LB is the backend's gateway).
- **Full proxy / SNAT**: the LB also rewrites the source to its own IP, so replies come back to it naturally. The backend no longer sees the client IP (see below).
- **Direct Server Return (DSR)**: the LB only rewrites the destination MAC (or tunnels the packet). The backend has the VIP on a loopback interface that does not answer ARP, and replies **directly to the client**, bypassing the LB. This works well when responses are much larger than requests (video, downloads). It is Layer 4 only.

```
DSR:   Client ──request──▶ LB ──(same IP packet, new dst MAC)──▶ Backend
       Client ◀──────────────response (src = VIP)───────────────┘
```

### Preserving the Client IP
When the LB proxies or SNATs, the backend sees the LB's address. Options:
- **`X-Forwarded-For` / `Forwarded` headers** (HTTP only): the L7 LB appends the client IP. Trust them only when they're set by your own proxies, because clients can forge them.
- **PROXY protocol**: a short header at the start of the TCP connection that carries the original addresses. It works for any TCP protocol, and both sides must enable it.
- **DSR or plain DNAT**: the client IP is never rewritten.

### Health Checks
- **L4 check**: can a TCP connection be opened to the port? It's cheap, but an app that returns 500 still looks healthy.
- **L7 check**: `GET /health` must return `200` within a timeout. This catches application failures.
- Use rise/fall thresholds (for example, 3 failures to remove and 2 passes to re-add) to avoid flapping. **Connection draining** lets in-flight requests finish before a server is removed.

### Session Persistence (Sticky Sessions)
- **Source-IP hash**: works at L4, but it spreads load badly when many users share one IP (corporate NAT, carrier-grade NAT), and it breaks when a mobile client's IP changes.
- **Cookie-based**: the L7 LB sets or reads a cookie naming the backend. It's more precise but needs L7 (and TLS termination for HTTPS).
- Prefer stateless backends with a shared session store. Stickiness reduces the LB's freedom to balance load and to fail over cleanly.

### Global Traffic Distribution
- **DNS-based GSLB**: the authoritative DNS returns different IPs per region, health and load. It's simple, but resolvers and clients cache answers for the TTL (sometimes longer), so failover is not instant.
- **Anycast**: the same IP prefix is announced through BGP from many sites, and each client reaches the "nearest" site in BGP terms. It gives fast failover and absorbs DDoS traffic, and fits UDP and short TCP flows best, because a routing change mid-flow can move a long TCP connection to a site that doesn't know it.
- **ECMP**: routers hash the 5-tuple to spread flows across equal-cost next hops. Very large deployments put a horizontally scaled L4 LB tier behind ECMP routers, then an L7 tier behind that.

### Avoiding the LB as a Single Point of Failure
- **Active-passive pair** sharing a floating VIP through VRRP (for example, keepalived). The standby takes over the VIP when the active node fails.
- **Active-active**: several LB nodes behind ECMP or anycast.
- Managed cloud LBs are built to be redundant across zones.

### Common Algorithms (summary)

| Algorithm | Picks | Good for |
|-----------|-------|----------|
| Round robin / weighted RR | Next server in turn (weighted by capacity) | Similar, short requests |
| Least connections | Server with the fewest active connections | Long or uneven connections |
| Least response time | Fastest, least-loaded server | Mixed latency backends |
| Hash (source IP, URL, header) | The same server for the same key | Stickiness, cache locality |
| Consistent hashing | Mostly the same server when the pool changes | Caches, sharded backends |

Details and code examples: [System Design: Load Balancers](../System_Design/load-balancers.md).

## Interview Questions

1. **Q: What is the difference between an L4 and an L7 load balancer?**
   **A:** An L4 LB balances TCP/UDP flows using IPs and ports, without looking at the payload, so it is fast and works for any protocol. An L7 LB terminates the connection (and usually TLS), reads HTTP data such as path, host and cookies, and opens its own connection to the backend. That allows content-based routing, header rewriting and caching, at higher CPU cost.

2. **Q: When would you use sticky sessions, and what are the downsides?**
   **A:** Use them when backends keep per-user state in memory and you can't move it yet (legacy apps, WebSocket servers). Downsides: load becomes uneven, a server failure loses those sessions, and source-IP stickiness misbehaves behind shared NAT. A shared session store (such as Redis) with stateless servers is usually better.

3. **Q: How does a backend learn the real client IP behind a load balancer?**
   **A:** For HTTP, the L7 LB adds `X-Forwarded-For` or `Forwarded`, which the app should trust only from known proxies. For other TCP protocols, enable the PROXY protocol on both the LB and the backend. With DSR or pure DNAT, the source IP is never changed.

4. **Q: What is Direct Server Return and why use it?**
   **A:** In DSR, the LB forwards the request without changing the IP header (only the MAC, or by tunnelling), and the backend replies directly to the client using the VIP as its source. Because responses skip the LB, the LB's bandwidth only has to cover the much smaller request traffic, which suits download- and video-heavy services. It only works at L4, and the backends need the VIP on a loopback interface that doesn't answer ARP.

5. **Q: DNS-based global load balancing vs anycast: what are the trade-offs?**
   **A:** DNS GSLB is easy and can steer by health or geography, but failover is delayed by DNS caching and TTLs, and it steers by the resolver's location, not the client's. Anycast fails over as fast as BGP converges and spreads DDoS traffic across sites, but you control routing less precisely, and route changes can break long-lived TCP connections.

6. **Q: How do you avoid the load balancer becoming a single point of failure?**
   **A:** Run at least two nodes. Either use an active-passive pair sharing a floating VIP through VRRP, or use active-active nodes behind ECMP routers or anycast. Managed cloud load balancers provide this redundancy across availability zones.

7. **Q: TLS termination vs TLS passthrough at the load balancer?**
   **A:** With termination, the LB decrypts, so it can route by path or cookie, cache, and offload crypto from the backends, but it must hold the certificates, and traffic to the backend is plaintext unless re-encrypted. With passthrough, the LB forwards encrypted bytes (optionally routing on the SNI in the ClientHello), which keeps end-to-end encryption but limits it to L4 decisions.

8. **Q: What is the difference between a load balancer, a reverse proxy and an API gateway?**
   **A:** A reverse proxy sits in front of servers and forwards requests on their behalf. A load balancer is a reverse proxy (or L4 forwarder) whose main job is spreading load across many servers. An API gateway is an L7 reverse proxy that adds API concerns such as authentication, rate limiting, request transformation and routing to many services.

9. **Q: Why might health checks show a server as healthy while users get errors?**
   **A:** The check may be L4-only (the TCP port is open while the app is broken), or `/health` may not exercise dependencies such as the database. Use L7 checks that reflect real readiness, and add passive health checks that remove servers based on live error rates.

## Related Topics
- [System Design: Load Balancers](../System_Design/load-balancers.md) - algorithms, HA architectures, cloud LBs, implementation examples
- [System Design: Reverse Proxy & API Gateway](../System_Design/reverse-proxy.md) - how LBs relate to proxies and gateways
- [CDN](./cdn.md) - edge caching, often in front of the load balancer
- [NAT](./nat.md) - the address rewriting that L4 load balancers rely on
- [DNS](./dns.md) - the basis of DNS-based global load balancing
