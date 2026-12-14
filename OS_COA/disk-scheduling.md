# Disk Scheduling Algorithms

Disk scheduling decides the order in which pending read and write requests are sent to a hard disk, so that the read/write head travels as little as possible. On a magnetic disk, moving the arm costs milliseconds, which is millions of CPU cycles, so the order of service changes throughput dramatically. Interviews and exams test this with one request queue solved under FCFS, SSTF, SCAN, C-SCAN, LOOK and C-LOOK; the traps are the head direction, whether SCAN runs to the end of the disk, and whether the return jump is counted.

## 🎯 Core Concepts

### Disk Structure

```
              side view                            terms

  arm  +-- head 0 -> [ surface 0 ]--+          Track:    one ring on one surface
       |             [ platter 0  ] |          Sector:   an arc of a track; the smallest
       +-- head 1 -> [ surface 1 ]--+                    unit read or written (512 B or 4 KiB)
       |                            | spindle  Cylinder: the same track on every surface
       +-- head 2 -> [ surface 2 ]--+          Arm:      moves all heads together
       |             [ platter 1  ] |
       +-- head 3 -> [ surface 3 ]--+
```

- All heads sit on one arm assembly, so at any moment the disk is positioned on one **cylinder**. Disk scheduling is about the order of cylinders the arm visits.
- **Capacity** = surfaces × tracks per surface × sectors per track × bytes per sector (textbook model; real drives put more sectors on outer tracks, called zoned bit recording).
- Modern drives present the disk to the OS as a flat array of **logical block addresses (LBAs)** and hide the real geometry. The OS treats nearby LBAs as nearby cylinders, which is close enough for scheduling.

### Disk Access Time

```
Access time = Seek time + Rotational latency + Transfer time
```

| Component | Meaning | Typical way to compute it |
|-----------|---------|---------------------------|
| **Seek time** | Move the arm to the target cylinder | Given as an average, or proportional to cylinders moved |
| **Rotational latency** | Wait for the target sector to rotate under the head | Average = half a rotation = 0.5 × 60 / RPM seconds |
| **Transfer time** | Read or write the data as it passes the head | bytes ÷ transfer rate, or (sectors ÷ sectors per track) × rotation time |

- Seek time and rotational latency together are the **positioning time**. For small random requests they are almost all of the access time.
- **Disk bandwidth** = total bytes transferred ÷ total time from the first request to the completion of the last. Scheduling improves both access time and bandwidth.
- Scheduling algorithms reduce **seek time**, measured as total **head movement** in cylinders. They do not reduce rotational latency; the drive firmware handles that (see below).

## 🗂️ The Shared Worked Example

All six algorithms below use the same problem, a standard textbook example (Silberschatz uses this queue):

```
Cylinders:        0 to 199
Head starts at:   53, moving toward HIGHER cylinder numbers (toward 199)
Request queue:    98, 183, 37, 122, 14, 124, 65, 67   (in arrival order)

  0        14            37      53   65 67          98         122 124             183    199
  |--------x-------------x-------H----x--x-----------x-----------x--x---------------x------|
```

Total head movement is the sum of |next cylinder − current cylinder| over every move.

## 1️⃣ FCFS (First-Come, First-Served)

Serve requests in arrival order.

```
Order:  53 -> 98 -> 183 -> 37 -> 122 -> 14 -> 124 -> 65 -> 67
Moves:     45 +  85 + 146 +  85 + 108 + 110 +  59 +   2
Total:  640 cylinders
```

- **Pros**: Fair, simple, no starvation.
- **Cons**: Ignores position, so the arm swings wildly (183 → 37 → 122 → 14). Head direction does not matter for FCFS.

## 2️⃣ SSTF (Shortest Seek Time First)

Always serve the pending request closest to the current head position.

```
At 53:  65 is 12 away, 37 is 16 away         -> 65
At 65:  67 is 2 away                         -> 67
At 67:  37 is 30 away, 98 is 31 away         -> 37
At 37:  14 is 23 away, 98 is 61 away         -> 14
At 14:  only higher requests remain          -> 98, 122, 124, 183

Order:  53 -> 65 -> 67 -> 37 -> 14 -> 98 -> 122 -> 124 -> 183
Moves:     12 +  2 + 30 + 23 + 84 + 24 +  2 + 59
Total:  236 cylinders
```

- **Pros**: Much better than FCFS on average.
- **Cons**: **Starvation**: if new requests keep arriving near the head, a far request may wait indefinitely. It is greedy, not optimal (see Q2). Head direction is ignored, except to break ties.
- SSTF is the disk-scheduling analogue of SJF in [CPU scheduling](./cpu-scheduling.md), and it shares SJF's starvation problem.

## 3️⃣ SCAN (Elevator)

The arm moves in one direction to the **end of the disk**, serving requests on the way, then reverses and serves requests on the way back.

```
Order:  53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> 199 (end) -> 37 -> 14
Moves:  (199 - 53) + (199 - 14) = 146 + 185
Total:  331 cylinders
```

- **Pros**: No starvation; every request is served within two sweeps.
- **Cons**: Travels to cylinder 199 even though no request is there. Waits are uneven: right after the arm leaves one end, a new request at that end waits for nearly two full sweeps, while middle cylinders are passed twice per round trip.

## 4️⃣ C-SCAN (Circular SCAN)

Serve requests in one direction only. At the end, return immediately to the other end **without serving** anything, and start again.

```
Order:  53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> 199 (end)
        -> jump to 0 -> 14 -> 37
Moves:  (199 - 53) + (199 - 0) + (37 - 0) = 146 + 199 + 37
Total:  382 cylinders counting the return, 183 without it
```

- **Pros**: More uniform waiting time. The disk is treated as a circular list, so every cylinder waits about the same time between visits.
- **Cons**: More total movement than SCAN once the return is counted. The return is fast (no stops), so the real time cost is smaller than the distance suggests.

## 5️⃣ LOOK

Like SCAN, but the arm only goes as far as the **last request** in each direction, then reverses.

```
Order:  53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> 37 -> 14
Moves:  (183 - 53) + (183 - 14) = 130 + 169
Total:  299 cylinders
```

## 6️⃣ C-LOOK

Like C-SCAN, but the arm goes only to the last request in the current direction, then jumps back to the **lowest pending request** (not to cylinder 0).

```
Order:  53 -> 65 -> 67 -> 98 -> 122 -> 124 -> 183 -> jump to 14 -> 37
Moves:  (183 - 53) + (183 - 14) + (37 - 14) = 130 + 169 + 23
Total:  322 cylinders counting the return, 153 without it
```

## 📊 Results for the Shared Example

| Algorithm | Service order after 53 | Total (return counted) | Total (return not counted) |
|-----------|------------------------|-----------------------|----------------------------|
| FCFS | 98, 183, 37, 122, 14, 124, 65, 67 | 640 | 640 |
| SSTF | 65, 67, 37, 14, 98, 122, 124, 183 | 236 | 236 |
| SCAN | 65, 67, 98, 122, 124, 183, (199), 37, 14 | 331 | 331 |
| C-SCAN | 65, 67, 98, 122, 124, 183, (199), (0), 14, 37 | 382 | 183 |
| LOOK | 65, 67, 98, 122, 124, 183, 37, 14 | 299 | 299 |
| C-LOOK | 65, 67, 98, 122, 124, 183, 14, 37 | 322 | 153 |

### Conventions to State in an Exam

- **Direction**: the answer changes with direction. With the head at 53 moving toward **0** instead, SCAN gives (53 − 0) + (183 − 0) = **236** (the figure Silberschatz uses) and LOOK gives (53 − 14) + (183 − 14) = 39 + 169 = **208**.
- **The return jump** in C-SCAN and C-LOOK: Silberschatz describes it as a return trip that serves no requests. Many exam keys add it to the total because the head does move; others leave it out. Write both or state your assumption.
- **SCAN vs LOOK**: in Silberschatz, SCAN and C-SCAN go to the physical end of the disk, while LOOK and C-LOOK stop at the last request. Tanenbaum's "elevator algorithm" reverses at the last request in the current direction, which is LOOK in Silberschatz's terms. If a question says "elevator", check which one it means.
- **SSTF ties**: if two requests are equally close, the question should say which wins (often the one in the current direction, or the earlier arrival).

## 💻 Python Simulator

The simulator below reproduces the table. It prints the service order (including the disk ends visited by SCAN and C-SCAN) and the total with and without the return jump.

```python
def schedule(alg, head, queue, up=True, max_cyl=199):
    """Return (path, jump): cylinders visited in order, and the index of the
    return-jump segment path[jump-1] -> path[jump] (None if there is none)."""
    if alg == "FCFS":
        return list(queue), None
    if alg == "SSTF":
        pending, path = list(queue), []
        while pending:
            nxt = min(pending, key=lambda r: abs(r - head))  # tie: earlier request
            pending.remove(nxt)
            path.append(nxt)
            head = nxt
        return path, None
    if up:
        ahead = sorted(r for r in queue if r >= head)
        behind = sorted((r for r in queue if r < head), reverse=True)
        edge, far_edge = max_cyl, 0
    else:
        ahead = sorted((r for r in queue if r <= head), reverse=True)
        behind = sorted(r for r in queue if r > head)
        edge, far_edge = 0, max_cyl
    if alg in ("SCAN", "C-SCAN"):
        ahead.append(edge)                 # these two run to the end of the disk
    if alg in ("SCAN", "LOOK") or not behind:
        return ahead + behind, None
    restart = [far_edge] if alg == "C-SCAN" else []
    path = ahead + restart + behind[::-1]  # same direction as the first sweep
    return path, len(ahead)


def head_movement(head, path, skip=None):
    total = 0
    for i, cyl in enumerate(path):
        if i != skip:
            total += abs(cyl - head)
        head = cyl
    return total


queue, start = [98, 183, 37, 122, 14, 124, 65, 67], 53
for alg in ["FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"]:
    path, jump = schedule(alg, start, queue, up=True)
    total = head_movement(start, path)
    line = f"{alg:7} {total:4}  {path}"
    if jump is not None:
        line += f"  (without return: {head_movement(start, path, skip=jump)})"
    print(line)
```

Output:

```
FCFS     640  [98, 183, 37, 122, 14, 124, 65, 67]
SSTF     236  [65, 67, 37, 14, 98, 122, 124, 183]
SCAN     331  [65, 67, 98, 122, 124, 183, 199, 37, 14]
C-SCAN   382  [65, 67, 98, 122, 124, 183, 199, 0, 14, 37]  (without return: 183)
LOOK     299  [65, 67, 98, 122, 124, 183, 37, 14]
C-LOOK   322  [65, 67, 98, 122, 124, 183, 14, 37]  (without return: 153)
```

Every total matches the hand calculation. Passing `up=False` gives SCAN 236 and LOOK 208, the values quoted above for a head moving toward 0.

## ⚖️ Starvation and Fairness

| Algorithm | Starvation possible? | Variance of waiting time | Best suited to |
|-----------|----------------------|--------------------------|----------------|
| FCFS | No | Low variance, high average | Light load |
| SSTF | Yes | High | Light to moderate load where throughput matters more than fairness |
| SCAN / LOOK | No | Moderate (ends wait longer than the middle) | Heavy load |
| C-SCAN / C-LOOK | No | Lowest of the position-aware algorithms | Heavy load, when uniform response time matters |

- **Why SSTF starves**: it always picks the nearest request. A steady stream of nearby requests keeps the arm in one region, and a request at the far edge never becomes the nearest.
- **Arm stickiness**: even SCAN can stall if one process keeps issuing requests to the cylinder under the head. Variants such as **N-step SCAN** (serve the queue in batches of N, new arrivals wait for the next batch) and **FSCAN** (freeze the current queue during a sweep) bound this delay.
- **Deadlines**: practical schedulers combine position ordering with per-request expiry times so that no request waits too long, as the Linux mq-deadline scheduler below does.
- **Choosing an algorithm** (Silberschatz's advice): SSTF is a common, natural choice, and SCAN and C-SCAN perform better under heavy load because they cannot starve requests. Under very light load, when the queue rarely holds more than one request, all algorithms behave like FCFS.

## 🚀 SSDs and Modern Linux I/O Schedulers

### Why the Textbook Picture Has Changed

- **SSDs have no moving parts**: no seek time and no rotational latency. Reading LBA 10 after LBA 1,000,000 costs about the same as reading LBA 11, so minimizing "head movement" is meaningless. SSD performance depends instead on internal parallelism across flash chips, on the flash translation layer and on garbage collection.
- **Drives schedule internally**: SATA hard disks with **Native Command Queuing (NCQ)** accept up to 32 queued commands and reorder them using the real geometry and the current rotational position, which the OS cannot see. The OS-level elevator is now a coarse first pass.
- **Request merging still matters**: combining adjacent small requests into one large request helps both HDDs and SSDs.

### Linux Block-Layer Schedulers

Since Linux 5.0, only the multi-queue block layer (blk-mq) remains; the older CFQ, deadline and noop schedulers were removed with the legacy single-queue path. The current choices are:

| Scheduler | Idea | Typical use |
|-----------|------|-------------|
| `none` | No reordering; requests go straight to the device queues | NVMe SSDs |
| `mq-deadline` | Sorts by sector like an elevator, but each request has an expiry time (defaults: reads 500 ms, writes 5 s) so none starve | SATA HDDs and SSDs |
| `bfq` (Budget Fair Queueing) | Gives each process a proportional share of the device's throughput; favors interactive and soft real-time applications | Desktops, slower devices |
| `kyber` | Throttles queue depth to meet read and write latency targets | Fast multi-queue devices |

On Linux, check or change a device's scheduler through sysfs (the bracketed name is the active one):

```
$ cat /sys/block/sda/queue/scheduler
[mq-deadline] kyber bfq none
$ echo bfq | sudo tee /sys/block/sda/queue/scheduler
```

The output above is illustrative; the list depends on the kernel build, and defaults are often set by distribution udev rules.

## 🧮 Solved Problems

### Problem 1: Access Time for One Request

**Given**: A 7200 RPM disk, average seek time 9 ms, 512-byte sectors, 500 sectors per track. Find (a) the average rotational latency, (b) the average time to read one sector, (c) the average time to read 4 KiB (8 consecutive sectors) at a random location, and (d) the sustained transfer rate from one track.

```
One rotation       = 60 / 7200 s = 8.333 ms
(a) Avg latency    = 8.333 / 2   = 4.167 ms
Transfer, 1 sector = 8.333 / 500 = 0.0167 ms

(b) 1 sector  = 9 + 4.167 + 0.0167      = 13.18 ms
(c) 8 sectors = 9 + 4.167 + 8 × 0.0167  = 9 + 4.167 + 0.133 = 13.30 ms
(d) Rate      = 500 × 512 bytes per 8.333 ms = 256,000 / 0.008333 = 30.72 MB/s
```

**Answer**: (a) **4.17 ms**, (b) **13.18 ms**, (c) **13.30 ms**, (d) **30.72 MB/s**. Seek and rotation are over 99% of the single-sector time. Random 4 KiB reads at 13.30 ms each manage about 1000 / 13.30 ≈ 75 per second, or roughly 0.3 MB/s, about 100 times slower than sequential reading. That gap is why disk scheduling and contiguous file layout matter.

### Problem 2: Disk Capacity

**Given**: 4 platters (8 recording surfaces), 10,000 tracks per surface, 500 sectors per track, 512 bytes per sector. Find the number of cylinders, the capacity of one cylinder, and the total capacity.

```
Cylinders         = tracks per surface        = 10,000
Cylinder capacity = 8 × 500 × 512             = 2,048,000 bytes
Total capacity    = 8 × 10,000 × 500 × 512    = 20,480,000,000 bytes
                  = 20.48 GB (decimal)        ≈ 19.07 GiB
```

**Answer**: **10,000** cylinders, **2,048,000 bytes** per cylinder, **20.48 GB** in total.

### Problem 3: Converting Head Movement to Time

**Given**: In the shared example, assume seek time is proportional to distance at 0.1 ms per cylinder. Compare FCFS, SSTF and LOOK.

```
FCFS: 640 × 0.1 = 64.0 ms
SSTF: 236 × 0.1 = 23.6 ms
LOOK: 299 × 0.1 = 29.9 ms
```

**Answer**: SSTF needs **23.6 ms** of seeking, LOOK **29.9 ms** and FCFS **64.0 ms**. Real seek time is not linear (the arm accelerates, coasts and settles, so short seeks cost relatively more), but the linear model is what most exam questions use.

## 🎯 Interview Questions & Answers

### Q1: What are the components of disk access time, and which one does disk scheduling reduce?
**Answer:** Disk access time is seek time plus rotational latency plus transfer time, and disk scheduling reduces seek time. Seek time moves the arm to the right cylinder; rotational latency waits for the sector to come under the head (on average half a rotation, 4.17 ms at 7200 RPM); transfer time reads the data. For small random requests, seek and rotation are over 99% of the total. Algorithms such as SSTF and SCAN cut seek time by choosing the order of cylinders; rotational ordering is left to the drive's firmware, which knows the platter's position.

### Q2: Is SSTF optimal?
**Answer:** No; SSTF is greedy, so it does not always minimize total head movement, and it can starve requests. In the standard example (head at 53, queue 98, 183, 37, 122, 14, 124, 65, 67), SSTF moves 236 cylinders, but LOOK with the head moving toward 0 serves the same queue in 208: 53 → 37 → 14, then 14 → 65 → ... → 183, which is 39 + 169. SSTF's greedy first moves to 65 and 67 force it back down past 53 before the long trip to 183. For a fixed batch, the true minimum is easy: go to the nearer extreme request, then sweep to the other one (208 here).

### Q3: Why is C-SCAN considered fairer than SCAN?
**Answer:** C-SCAN gives a more uniform waiting time because it serves requests in only one direction and treats the cylinders as a circle. In SCAN, the cylinders just behind the head after a reversal are visited again soon, while a request at the far end waits for nearly two sweeps; middle cylinders get the best service. In C-SCAN every cylinder is visited once per cycle at about the same interval. The price is the unproductive return trip, which raises total head movement when it is counted.

### Q4: What is the difference between SCAN and LOOK?
**Answer:** SCAN always runs the arm to the physical end of the disk before reversing, while LOOK reverses at the last pending request in the current direction. LOOK therefore never wastes movement on empty cylinders at the edges: in the shared example SCAN moves 331 cylinders and LOOK 299, because SCAN travels from 183 to 199 and back for nothing. The same difference separates C-SCAN from C-LOOK. Textbooks name these differently (Tanenbaum's "elevator algorithm" is LOOK), so state your definition.

### Q5: Cylinders 0–199, head at 50 moving toward higher cylinders, queue 82, 170, 43, 140, 24, 16, 190. Find the total head movement for SCAN and C-LOOK.
**Answer:** SCAN moves 332 cylinders; C-LOOK moves 341 counting the return jump (167 without it).

```
SCAN:   50 -> 82 -> 140 -> 170 -> 190 -> 199 (end) -> 43 -> 24 -> 16
        (199 - 50) + (199 - 16) = 149 + 183 = 332

C-LOOK: 50 -> 82 -> 140 -> 170 -> 190 -> jump to 16 -> 24 -> 43
        (190 - 50) + (190 - 16) + (43 - 16) = 140 + 174 + 27 = 341
        without the jump: 140 + 27 = 167
```

The simulator above gives the same numbers for this queue.

### Q6: Which disk scheduling algorithms can cause starvation, and how is it prevented?
**Answer:** SSTF can starve requests, because a far request never becomes the nearest while new requests keep arriving near the head. FCFS cannot starve anything, and SCAN, C-SCAN, LOOK and C-LOOK bound the wait to about two sweeps, although a process that keeps hitting the cylinder under the head can still hold the arm there. Prevention uses batching (N-step SCAN, FSCAN), aging, or deadlines: Linux mq-deadline sorts requests by position but serves any request whose expiry time has passed.

### Q7: Does disk scheduling matter for SSDs?
**Answer:** Seek-minimizing scheduling does not, because an SSD has no arm and no rotation, so the order of addresses barely affects access time. What still matters is merging adjacent requests, keeping enough requests queued to use the SSD's internal parallelism, and fairness between processes (for example, reads stuck behind a burst of writes). That is why Linux commonly uses the `none` scheduler for NVMe SSDs, leaving ordering to the device, and keeps `mq-deadline` or `bfq` for hard disks and slower devices.

### Q8: When the OS schedules requests by block number, is it really minimizing seek distance?
**Answer:** Only approximately, because modern drives hide their real geometry behind logical block addresses. The OS assumes that close LBAs are physically close, which is mostly true, but drives remap bad sectors to spare areas and put more sectors on outer tracks, so cylinder numbers are not visible to the OS. The drive itself (with NCQ on SATA) reorders its queued commands using the real geometry and the current rotational position. The OS elevator provides coarse ordering and merging; the drive does the fine-grained optimization.

---
[← Back to Main Guide](./README.md) | [← Previous: Directory Structures](./directory-structures.md) | [Next: Von Neumann vs Harvard Architecture →](./von-neumann-vs-harvard.md)

**Related Topics:**

- [CPU Scheduling Algorithms](./cpu-scheduling.md) - FCFS and SJF in CPU scheduling mirror FCFS and SSTF here, starvation included
- [File Organization Methods](./file-organization.md) - Contiguous allocation and extents reduce seeks before scheduling even starts
- [I/O Techniques](./io-techniques.md) - How the request reaches the disk controller (interrupts, DMA)
- [RAID Levels](./raid-levels.md) - Spreading requests across several disks
