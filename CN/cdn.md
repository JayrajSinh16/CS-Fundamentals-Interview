# CDN

Brief: A Content Delivery Network is a set of geographically distributed edge servers (Points of Presence, POPs) that cache and serve content close to users. That cuts latency and offloads the origin server. This page covers the networking side: how a user is routed to a nearby edge, why that is faster at the TCP/TLS level, and the HTTP headers that control caching. CDN architecture, optimization and monitoring are covered in depth in [System Design: CDN](../System_Design/cdn.md).

## Detailed Theory

### Request Flow
```
1. DNS:     www.example.com  ──CNAME──▶  example.cdn-provider.net
            CDN's authoritative DNS (or anycast) ──▶ IP of a nearby edge POP

2. Connect: Client ══ TCP + TLS (short RTT) ══▶ Edge POP

3. Serve:   Edge cache HIT  ──▶ respond immediately
            Edge cache MISS ──▶ Origin shield (mid-tier cache) ──▶ Origin
                                (warm, reused connections)
```

### How Users Reach the Nearest Edge
| Method | How it works | Trade-offs |
|--------|--------------|------------|
| **DNS-based steering** | The site's hostname CNAMEs to the CDN. The CDN's authoritative DNS returns an edge IP chosen from the resolver's location (more precisely with EDNS Client Subnet), plus edge health and load | Fine-grained control. Accuracy depends on where the resolver is, and failover is slowed by DNS caching |
| **Anycast** | Every POP announces the same IP prefix through BGP, and routers deliver packets to the "closest" POP in BGP terms | Fast failover and spreads DDoS traffic. BGP-closest is not always lowest-latency, and route changes can move a long-lived flow |

Many CDNs combine both: anycast for DNS servers and edges, and DNS to steer between them.

### Why a CDN Is Faster at the Network Level
- **Shorter RTT for handshakes**: the TCP handshake (1 RTT) plus the TLS 1.3 handshake (1 RTT) complete with a POP perhaps 10 ms away instead of an origin 150 ms away. Every round trip before the first byte gets cheaper.
- **Faster TCP ramp-up**: slow start grows the congestion window once per RTT, so a short RTT reaches full speed sooner. Loss on the short last-mile path is also recovered faster.
- **Warm connections to the origin**: the edge reuses long-lived, already-ramped connections to the origin, so even uncacheable (dynamic) requests skip the client-to-origin handshakes.
- **Offload**: cache hits never reach the origin, which reduces its bandwidth, CPU and egress cost.
- **Modern protocols at the edge**: HTTP/2, HTTP/3 (QUIC) and TLS 1.3 can be offered to clients even if the origin only speaks HTTP/1.1.

### Caching Controls (HTTP)
```http
Cache-Control: public, max-age=60, s-maxage=86400, stale-while-revalidate=30
ETag: "v42-a1b2c3"
Vary: Accept-Encoding
```
- `max-age`: freshness lifetime for any cache (browser and CDN). `s-maxage`: overrides `max-age` for **shared** caches such as CDNs.
- `private`: only the browser may cache it (per-user data). `no-store`: nobody caches it. `no-cache`: may be stored, but must be revalidated before every use.
- **Revalidation**: when content is stale, the edge sends `If-None-Match: <ETag>` (or `If-Modified-Since`). The origin answers `304 Not Modified` without a body if the content is unchanged.
- `stale-while-revalidate`: serve the stale copy immediately and refresh it in the background.
- **Cache key**: usually scheme + host + path + query. `Vary` adds request headers to the key, and varying on high-variety headers (such as `User-Agent` or `Cookie`) destroys the hit ratio.

### Invalidation and Cache Busting
- **Versioned URLs** (`app.3f9c2.js`): give the asset a long TTL (for example, 1 year with `immutable`) and change the URL when the content changes. No purge is needed.
- **Purge / invalidate** by URL, prefix or tag through the CDN API. Propagation to all POPs takes time.
- **Short TTL plus revalidation** for HTML and other entry points that reference versioned assets.

### Beyond Static Caching
- **TLS termination** at the edge, with certificates managed by the CDN.
- **DDoS absorption and WAF**: anycast spreads attack traffic across many POPs, and edge rules block abusive requests before they reach the origin.
- **Origin shield**: one designated mid-tier POP that all edges go through on a miss, so the origin sees one request instead of one per POP.
- **Edge compute**: running small functions at the POP (redirects, A/B routing, auth checks).

### CDN vs Load Balancer
| | CDN | Load balancer |
|---|-----|---------------|
| Main job | Serve cached content close to users | Spread traffic across servers in a pool |
| Location | Many POPs worldwide, at the network edge | In front of your servers, in your region or data center |
| Reduces | Latency and origin load | Per-server load, and the impact of server failures |
| Typical setup | Users → CDN → load balancer → app servers | Behind the CDN, in front of the origin servers |

## Interview Questions

1. **Q: How does a CDN route a user to the nearest edge server?**
   **A:** Either by DNS or by anycast. With DNS, the site's hostname CNAMEs to the CDN, and the CDN's authoritative DNS returns the IP of a nearby, healthy POP based on the resolver's (or, with EDNS Client Subnet, the client's) location. With anycast, all POPs advertise the same IP through BGP, and the network delivers packets to the topologically closest one.

2. **Q: How is a CDN different from a load balancer?**
   **A:** A CDN caches and serves content from many locations near users to cut latency and origin load. A load balancer spreads requests across a pool of servers in one place for capacity and availability. They are complementary: a common setup is users → CDN → load balancer → app servers.

3. **Q: How do you handle cache busting for static assets?**
   **A:** Put a content hash or version in the filename (for example `app.3f9c2.js`), serve it with a very long TTL, and reference the new URL from HTML that has a short TTL. Changing the URL means you never need to purge. Purging by URL or tag is the fallback for content whose URL can't change.

4. **Q: Why can a CDN speed up dynamic, uncacheable content?**
   **A:** The client's TCP and TLS handshakes finish against a nearby POP, so they take a few milliseconds instead of a full trip to the origin. The edge then forwards over warm, persistent connections to the origin, often over the CDN's optimized backbone. Shorter RTTs also make TCP's slow start and loss recovery faster.

5. **Q: What is the difference between `max-age` and `s-maxage`?**
   **A:** `max-age` sets how long any cache, browser or CDN, may treat the response as fresh. `s-maxage` applies only to shared caches such as CDNs and proxies and overrides `max-age` for them. That lets you cache at the edge for hours while browsers revalidate after a minute.

6. **Q: What is an origin shield?**
   **A:** It is a designated mid-tier cache between the edge POPs and the origin. On a miss, edges ask the shield instead of the origin, so many POP misses collapse into one origin fetch, which protects the origin and improves the hit ratio.

7. **Q: How does a CDN help against DDoS attacks?**
   **A:** Anycast spreads attack traffic across many POPs with huge combined capacity, and edge filtering (rate limits, WAF rules, SYN-flood protections) drops malicious traffic before it reaches the origin. Hiding the origin's IP and allowing only CDN IPs to reach it closes the bypass route.

8. **Q: What does `Vary` do, and how can it hurt the cache hit ratio?**
   **A:** `Vary` tells caches to store separate copies per value of the listed request headers, for example `Accept-Encoding` for gzip vs brotli. Varying on headers with many distinct values, such as `User-Agent` or `Cookie`, splits the cache into near-unique entries, so almost every request misses.

## Related Topics
- [System Design: CDN](../System_Design/cdn.md) - CDN architecture, optimization strategies, monitoring
- [System Design: Cache Invalidation](../System_Design/cache-invalidation.md) - purge and invalidation strategies
- [Load Balancing](./load-balancing.md) - what usually sits behind the CDN
- [DNS](./dns.md) - CNAMEs, TTLs and resolution, which CDN routing relies on
- [HTTP/HTTPS](./http-https.md) - the headers and protocol versions served at the edge
