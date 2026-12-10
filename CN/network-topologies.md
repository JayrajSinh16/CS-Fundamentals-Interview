# Network Topologies

Brief: A topology is the arrangement of nodes and links in a network: the physical topology is how cables and devices are actually laid out, the logical topology is how data flows. Classic topologies (bus, star, ring, mesh, tree, hybrid) trade cost against fault tolerance and scalability. Modern data centers use spine-leaf (a folded Clos network) with ECMP for predictable, multi-path east-west bandwidth.

## Detailed Theory

### Physical vs Logical Topology
- **Physical**: the real wiring and device placement.
- **Logical**: the path signals and frames take, determined by the devices and protocols.

| Setup | Physical | Logical | Why |
|-------|----------|---------|-----|
| Ethernet hub | Star | Bus | The hub repeats every signal to every port, so all hosts share one medium like a bus cable |
| Token Ring with a MAU (IEEE 802.5) | Star | Ring | The central MAU wires its ports into an internal ring, so the token passes station to station in a fixed order |
| Ethernet switch | Star | Star (point-to-point per port) | Each frame goes only to the destination port |
| Wi-Fi in infrastructure mode | No cables | Star around the AP, but a shared medium like a bus | All clients contend for the same radio channel |

### Bus
```
 Term                                                Term
  []====+==========+==========+==========+==========[]
        |          |          |          |
       PC1        PC2        PC3        PC4
```
- One shared backbone cable (classic 10BASE5/10BASE2 coax Ethernet); a **terminator** at each end absorbs the signal so it does not reflect back.
- Every node receives every transmission; one collision domain; only one node can transmit at a time (CSMA/CD).
- Pros: least cable, cheap, simple for a few nodes.
- Cons: a break anywhere in the backbone (or a missing terminator) takes down the whole segment; hard to locate faults; performance falls as nodes are added; limited length.

### Star
```
          PC1    PC2
            \    /
   PC6 ---[ Switch ]--- PC3
            /    \
          PC5    PC4
```
- Every node has its own link to a central device (switch, formerly hub).
- Pros: one cable failure affects only one node; easy to add/remove nodes and troubleshoot; with a switch, each link gets full dedicated bandwidth.
- Cons: the central device is a **single point of failure (SPOF)**; more cable than bus.
- Most common LAN topology today (usually as an extended star / tree). SPOF mitigated with redundant switches, dual-homed uplinks, switch stacking.

### Ring and Dual Ring
```
 Single ring                     Dual ring (counter-rotating)
   A ---> B                        A ===== B
   ^      |                        ||     ||     outer: clockwise
   |      v                        ||     ||     inner: counter-clockwise
   D <--- C                        D ===== C
```
- Each node connects to exactly two neighbors; data travels around the ring in one direction, each node regenerating it. Access usually by **token passing** (Token Ring, FDDI), so there are no collisions and access is deterministic.
- Single ring: one broken link or failed node breaks the whole ring.
- **Dual ring** (FDDI, SONET/SDH): two rings in opposite directions. If a link breaks, the nodes on either side **wrap** the primary ring onto the secondary, forming one longer ring and keeping all nodes connected:
```
 Link B-C fails:   A ===== B
                   ||      ))   B wraps: outer ring -> inner ring
                   ||
                   ||      ))   C wraps: inner ring -> outer ring
                   D ===== C
 Result: one ring of roughly double length (B -> A -> D -> C -> D -> A -> B) over both fibers
```
- Pros: predictable performance under load; dual ring survives one failure.
- Cons: adding/removing a node disrupts the ring; latency grows with ring size. Mostly legacy in LANs; ring designs survive in carrier/metro optical networks.

### Mesh
```
 Full mesh, n = 4 (6 links)        Partial mesh
     A ------- B                      A ------- B
     | \     / |                      |       / |
     |   \ /   |                      |     /   |
     |   / \   |                      |   /     |
     | /     \ |                      | /       |
     D ------- C                      D         C
```
- **Full mesh**: every node links directly to every other node.
  - Links = **n(n-1)/2**; each node needs **n-1** ports.
  - Example: 6 nodes -> 6 x 5 / 2 = **15 links**, 5 ports per node. 10 nodes -> 45 links. 50 nodes -> 1,225 links. Growth is O(n^2).
- **Partial mesh**: only some nodes have multiple links (typical for WAN cores and the Internet backbone).
- Pros: no SPOF, many alternate paths, dedicated links (no shared bandwidth), easy fault isolation.
- Cons: cabling, ports and configuration grow quadratically; expensive.
- Same math applies to VPN tunnels: full mesh of 10 sites = 45 tunnels; hub-and-spoke = 9 tunnels (but the hub becomes a SPOF and every spoke-to-spoke packet takes two hops).

### Tree (Hierarchical)
```
              [Core]
             /      \
        [Dist-1]   [Dist-2]
        /    \        |    \
    [Acc-1] [Acc-2] [Acc-3] [Acc-4]
     | |     | |     | |     | |
    hosts   hosts   hosts   hosts
```
- A "star of stars": a root connects to intermediate devices, which connect to leaves. Classic campus design (core, distribution, access).
- Pros: scales by adding branches; hierarchical management and fault isolation per branch.
- Cons: failure of a higher-level device cuts off its whole subtree; root/core is a SPOF unless duplicated; traffic between distant branches crosses the top of the tree.

### Hybrid
- Combination of two or more topologies, e.g. star-bus (switches connected by a backbone), star-ring, or stars connected by a partial-mesh WAN.
- Almost every real network is hybrid; the Internet is a huge partial mesh of autonomous systems with stars and trees at the edges.

## Comparison

| Topology | Cable/port cost | Fault tolerance | Scalability | Single point of failure | Typical use |
|----------|-----------------|-----------------|-------------|-------------------------|-------------|
| Bus | Lowest | Poor: backbone break kills all | Poor | Backbone cable | Legacy coax Ethernet |
| Star | Moderate | Good for links; poor for center | Good (until center's ports run out) | Central device | Office/home LANs |
| Ring | Low-moderate | Poor (single); good (dual) | Poor: changes disrupt ring | Any link/node (single ring) | Legacy Token Ring, FDDI; SONET/metro rings |
| Full mesh | Highest, O(n^2) | Excellent | Poor beyond small n | None | Small critical cores, WAN core routers |
| Partial mesh | High | Good | Good | Depends on design | WANs, Internet backbone |
| Tree | Moderate | Subtree loss on upper failure | Good | Root/upper nodes | Campus networks |
| Hybrid | Varies | Varies | Good | Depends | Most real networks |

## Data-Center Topologies

### Traditional 3-Tier (Core / Aggregation / Access)
```
            [Core-1]======[Core-2]
             /    \        /    \
        [Agg-1]=====[Agg-2]   [Agg-3]=====[Agg-4]
        /  |  \      ...        ...
   [Acc] [Acc] [Acc]            (STP blocks redundant L2 links)
     |     |     |
  servers servers servers
```
Designed for **north-south** traffic (clients outside to servers). It struggles with modern **east-west** (server-to-server) traffic from microservices, distributed storage and big-data jobs:
- **STP** blocks redundant L2 links, leaving roughly half the uplink capacity idle.
- Server-to-server traffic between pods climbs to aggregation or core and back: variable hop count and latency.
- Oversubscription compounds at each tier, creating bottlenecks at aggregation/core.
- Scaling means buying bigger aggregation/core chassis (scale-up); a failed aggregation switch affects a large part of the network.

### Spine-Leaf (Folded Clos)
```
   2 spines x 2 leaves                  Connectivity of a 4 x 4 fabric
     [Spine-1]     [Spine-2]                     Spine-1 Spine-2 Spine-3 Spine-4
        |    \     /    |              Leaf-1       X       X       X       X
        |     \   /     |              Leaf-2       X       X       X       X
        |      \ /      |              Leaf-3       X       X       X       X
        |      / \      |              Leaf-4       X       X       X       X
        |     /   \     |              X = one uplink
     [Leaf-1]     [Leaf-2]             No leaf-leaf or spine-spine links
      |  |  |      |  |  |
     servers      servers
```
- **Leaf** (top-of-rack) switches connect servers; every leaf connects to every **spine**; no leaf-leaf or spine-spine links.
- Any server reaches any server in another rack via **leaf -> spine -> leaf**: same hop count and similar latency for every pair.
- Usually an **L3 routed fabric** (BGP or OSPF between leaf and spine) instead of STP, so all links are active and **ECMP** spreads traffic across all spines.
- **Scale out**: add spines for more bandwidth, add leaves for more server ports. Limits: number of leaves <= spine port count; number of spines <= leaf uplink count. Link count = leaves x spines (16 leaves x 4 spines = 64 links).
- **Graceful degradation**: losing one of 4 spines removes 25% of fabric capacity, not connectivity.
- **Clos network**: a multistage switching design from Charles Clos (Bell Labs, 1953) for telephone exchanges; spine-leaf is a 3-stage Clos "folded" so ingress and egress stages are the same leaf switches. Large fabrics add a super-spine stage (5-stage Clos).

### ECMP (Equal-Cost Multi-Path)
- The routing table holds several next hops with equal cost; the switch hashes each packet's **5-tuple** (src IP, dst IP, protocol, src port, dst port) to pick one.
- Hashing is **per flow**, so all packets of one TCP connection take the same path (no reordering), while many flows spread across all spines.
- Caveat: a few very large flows ("elephant flows") can collide on one path, so load balancing is statistical, not perfect.

### Oversubscription (Worked Example)
- Ratio = total server-facing bandwidth / total uplink bandwidth on a leaf.
- Leaf with 48 x 10 Gbps server ports = 480 Gbps down; 4 x 40 Gbps uplinks = 160 Gbps up. Ratio = 480 / 160 = **3:1**. If every server transmits off-rack at full rate, each gets about one third of its link speed.
- Adding a fifth 40 Gbps uplink and spine: 480 / 200 = 2.4:1. A 1:1 (non-blocking) fabric needs uplink capacity equal to downlink capacity.

| Aspect | 3-tier | Spine-leaf |
|--------|--------|------------|
| Optimized for | North-south | East-west |
| Redundant links | Blocked by STP | All active via ECMP |
| Server-to-server path | Variable: 1, 3 or 5 switches (access, via aggregation, via core) | 3 switches (leaf-spine-leaf) between any two racks |
| Scaling | Scale-up (bigger chassis) | Scale-out (more spines/leaves) |
| Failure impact | Large (aggregation/core) | Proportional capacity loss |

## Interview Questions

1. **Q: Star vs mesh: pros and cons?**
   **A:** Star is cheap and easy to manage (one link per node, cable faults isolated) but the central device is a single point of failure. Full mesh has no SPOF and many paths but needs n(n-1)/2 links and n-1 ports per node, so it is costly and does not scale; partial mesh is the usual compromise for WANs.

2. **Q: Why do data centers use Clos / spine-leaf?**
   **A:** Traffic is mostly east-west between servers. Spine-leaf gives every rack pair the same leaf-spine-leaf path, uses all links at once via L3 routing and ECMP instead of STP, scales out by adding spines or leaves, and loses only a fraction of capacity when a spine fails.

3. **Q: How many links does a full mesh of 8 nodes need?**
   **A:** n(n-1)/2 = 8 x 7 / 2 = 28 links, with 7 ports per node.

4. **Q: What is the difference between physical and logical topology? Give an example.**
   **A:** Physical is the actual cabling; logical is how data flows. A hub network is physically a star but logically a bus because every frame is repeated to all hosts; Token Ring with a MAU is a physical star but a logical ring.

5. **Q: What happens when a cable breaks in a bus, a ring and a dual ring?**
   **A:** Bus: the whole segment fails (signal reflections, no termination). Single ring: the ring is broken and communication stops. Dual ring: nodes adjacent to the break wrap traffic onto the counter-rotating ring and the network keeps running.

6. **Q: What is ECMP and why does it hash per flow?**
   **A:** ECMP installs multiple equal-cost next hops and spreads traffic across them by hashing header fields (usually the 5-tuple). Per-flow hashing keeps a connection's packets on one path, avoiding reordering that would hurt TCP.

7. **Q: Why did the 3-tier data-center design struggle?**
   **A:** It was built for north-south traffic; STP blocks redundant links (wasting bandwidth), east-west traffic takes variable and longer paths through aggregation/core, oversubscription compounds per tier, and growth requires bigger core boxes.

8. **Q: What is the single point of failure in a star topology and how do you remove it?**
   **A:** The central switch. Use redundant switches with hosts or access switches dual-homed to both, switch stacking or chassis redundancy, and redundant uplinks.

9. **Q: What topology is the Internet?**
   **A:** A hybrid: a partial mesh of interconnected autonomous systems at the core, with tree and star topologies inside ISPs and customer networks.

10. **Q: What is an oversubscription ratio?**
    **A:** Downstream (server-facing) bandwidth divided by upstream bandwidth on a switch. 48 x 10G ports with 4 x 40G uplinks is 480:160 = 3:1, meaning servers get a third of line rate if all send off-rack at once.

11. **Q: Tree vs star?**
    **A:** A tree is a hierarchy of stars: it scales better and isolates faults per branch, but a failure of an upper-level node disconnects the entire subtree below it.

## Related Topics
- [Hub vs Switch vs Router](./hub-switch-router.md) - devices at the center of star and tree topologies
- [LAN vs WAN](./lan-vs-wan.md) - where each topology is used
- [Routing Algorithms & Protocols](./routing-algorithms-protocols.md) - OSPF/BGP and equal-cost paths in routed fabrics
- [Load Balancing](./load-balancing.md) - flow distribution at higher layers
