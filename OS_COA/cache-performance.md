# Cache Performance

Cache performance analysis measures how much time a processor spends on memory accesses: how often the cache misses, what each miss costs, and how those stalls add to the CPI. Interviewers and GATE papers ask these numericals often because they show whether you know where the time goes, not only how a cache is organized. Mapping techniques, replacement and write policies are covered in [Cache Memory & Mapping Techniques](./cache-memory.md); this page builds on them.

## 🎯 Core Concepts

- **Hit time**: time to access the cache when the data is present, including the tag check.
- **Hit rate (h)**: fraction of accesses found in the cache.
- **Miss rate (m)**: fraction of accesses not found in the cache; m = 1 − h.
- **Miss penalty**: the extra time to fetch the block from the next level and deliver the word, on top of the hit time.
- **AMAT (average memory access time)**: the average time per access, combining hits and misses.
- **Local miss rate**: misses at a level divided by the accesses that reach that level.
- **Global miss rate**: misses at a level divided by all memory accesses the CPU makes.
- **Misses per instruction**: miss rate × memory accesses per instruction, often quoted per 1000 instructions (MPKI).
- **Memory stall cycles**: cycles the processor waits for memory beyond the normal hit time.

Miss rate alone does not measure performance. A larger or more associative cache can have a lower miss rate and still be slower, because its longer hit time is paid on every access. AMAT and, in the end, CPU time are the measures to compare.

## ⏱️ Average Memory Access Time (AMAT)

### Single level

```
AMAT = Hit time + Miss rate × Miss penalty
```

With a 1-cycle hit time, a 5% miss rate and a 100-cycle miss penalty, AMAT = 1 + 0.05 × 100 = 6 cycles.

The weighted form used in [Cache Memory](./cache-memory.md) gives the same result:

```
h × Tc + (1 − h) × (Tc + Tm)  =  Tc + (1 − h) × Tm
```

### Multiple levels

The miss penalty of L1 is the average time to get the data from everything below L1, which is itself an AMAT:

```
AMAT            = Hit time(L1) + Miss rate(L1) × Miss penalty(L1)
Miss penalty(L1) = Hit time(L2) + Local miss rate(L2) × Miss penalty(L2)

AMAT = HT1 + MR1 × (HT2 + MR2_local × MP2)
```

For three levels, nest once more: MP2 = HT3 + MR3_local × MP3.

### Local vs global miss rate

```
Global miss rate(L2) = Miss rate(L1) × Local miss rate(L2)
                     = L2 misses / all CPU memory accesses
```

| | Local miss rate | Global miss rate |
|---|---|---|
| Denominator | Accesses that reach this level | All memory accesses made by the CPU |
| For L1 | Same as global | Same as local |
| For L2 | Often high, because L1 has already served the easy hits | MR(L1) × local MR(L2) |
| Use it for | The AMAT formula | Judging how often the CPU really goes to memory |

L2's local miss rate can look poor (50% in Problem 2 below) while the L2 still removes most of the cost of L1 misses. Judge an L2 by its global miss rate or by its effect on AMAT, not by its local miss rate.

## 🔀 Hierarchical vs Simultaneous Access

GATE problems distinguish two ways of organizing the lookup. The question is whether main memory starts its access only after the cache misses, or at the same time as the cache.

```
 Hierarchical (serial, look-through)       Simultaneous (parallel, look-aside)

 CPU ---> Cache ---miss---> Memory         CPU ---+---> Cache
                                                  |
                                                  +---> Memory

 Memory is accessed only after the         Both lookups start together; on a hit
 cache lookup fails.                       the memory access is abandoned.
```

| Organization | Time on hit | Time on miss | Effective access time |
|---|---|---|---|
| Hierarchical | Tc | Tc + Tm | h·Tc + (1 − h)(Tc + Tm) = Tc + (1 − h)·Tm |
| Simultaneous | Tc | Tm | h·Tc + (1 − h)·Tm |

For three levels with local hit rates H1 and H2, and main memory always hitting (H3 = 1):

```
Hierarchical:
T = H1·T1 + (1 − H1)·H2·(T1 + T2) + (1 − H1)(1 − H2)·(T1 + T2 + T3)

Simultaneous:
T = H1·T1 + (1 − H1)·H2·T2 + (1 − H1)(1 − H2)·T3
```

Points to check when reading a question:

- If the question does not say which organization it means, state the assumption you use. Some textbooks write T = h·C + (1 − h)·M, where M is the whole time taken by a miss. That is the hierarchical formula if M includes the cache lookup, and the simultaneous one if it does not.
- H2 in the formulas is the local hit rate of L2 (hits among accesses that reach L2). If the question gives the fraction of *all* accesses served by L2, do not multiply it by (1 − H1) again.
- If a miss must bring a whole block into the cache before the word is read, the miss time is the block transfer time, plus Tc if the word is then read from the cache.

The two formulas for any number of levels, as a short Python check:

```python
def eat_hierarchical(hits, times):
    """hits[i]: local hit rate of level i (last level 1.0); times[i]: access time."""
    total, reach, elapsed = 0.0, 1.0, 0.0
    for h, t in zip(hits, times):
        elapsed += t                  # every level searched so far adds its time
        total += reach * h * elapsed  # fraction served at this level x time taken
        reach *= 1 - h                # fraction that misses and goes deeper
    return total

def eat_simultaneous(hits, times):
    total, reach = 0.0, 1.0
    for h, t in zip(hits, times):
        total += reach * h * t        # served here, after only this level's time
        reach *= 1 - h
    return total

print(round(eat_hierarchical([0.9, 1.0], [10, 100]), 2))          # 20.0
print(round(eat_simultaneous([0.9, 1.0], [10, 100]), 2))          # 19.0
print(round(eat_hierarchical([0.8, 0.9, 1.0], [2, 10, 100]), 2))  # 6.0
print(round(eat_simultaneous([0.8, 0.9, 1.0], [2, 10, 100]), 2))  # 5.4
```

### Writes

With **write-through**, every write goes to the next level. Without a write buffer a write costs about Tm whether it hits or not, so writes can dominate the average (Problem 4). A write buffer lets the processor continue as soon as the write is queued; it stalls only when the buffer is full.

With **write-back**, writes that hit stay in the cache. The extra cost appears on a miss that evicts a dirty block, because the old block must be written back before (or while) the new one is fetched. If the write-back is not overlapped:

```
Miss penalty = Block transfer time × (1 + fraction of evicted blocks that are dirty)
```

## 🧠 CPU Time and Memory Stall Cycles

AMAT measures the memory system alone. To see the effect on the program, fold the stalls into the CPI:

```
CPU time            = Instruction count × CPI × Clock cycle time

Memory stall cycles = IC × (Memory accesses / Instruction) × Miss rate × Miss penalty
                    = IC × (Misses / Instruction) × Miss penalty

CPI_effective       = CPI_base + Memory stall cycles per instruction
```

CPI_base already includes cache hits, because a hit is part of the normal pipeline flow. The miss penalty must be in clock cycles.

With split instruction and data caches, every instruction makes one instruction fetch, but only loads and stores use the data cache:

```
Stall cycles per instruction =  I-cache miss rate × Miss penalty
                             + (Loads and stores per instruction) × D-cache miss rate × Miss penalty
```

Two consequences, both shown in Problem 5:

1. The lower CPI_base is, the larger the share of time lost to stalls. A better pipeline makes memory a bigger bottleneck.
2. Memory latency is fixed in nanoseconds. A faster clock turns the same latency into more cycles of miss penalty, so doubling the clock rate gives much less than double the performance.

Out-of-order processors can overlap part of a miss with useful work, so the simple formula overstates their stalls. For in-order pipelines and exam problems, it is the standard model.

## 🧩 Why Misses Happen: The 3 Cs

| Miss type | Cause | Would still occur in | Reduced by |
|---|---|---|---|
| **Compulsory (cold)** | First reference to a block | An infinite cache | Larger blocks, prefetching |
| **Capacity** | The working set is larger than the cache | A fully associative cache of the same size | A larger cache |
| **Conflict (collision)** | Too many active blocks map to the same set | Only direct-mapped and set-associative caches | Higher associativity, a victim cache |

The classes are defined by simulation. Compulsory misses are the misses of an infinite cache. Capacity misses are the extra misses of a fully associative cache of the real size. Conflict misses are the extra misses of the real cache over that fully associative one. Multiprocessors add a fourth C, **coherence misses**: a block is invalidated because another core wrote to it.

### Trade-offs: block size, associativity and cache size

| Change | Benefit | Cost |
|---|---|---|
| Larger block size | Fewer compulsory misses (exploits spatial locality) | Higher miss penalty; for a fixed cache size, fewer blocks, so more conflict and capacity misses once blocks get too large |
| Higher associativity | Fewer conflict misses | Longer hit time (more tag comparators, wider multiplexer), more power |
| Larger cache | Fewer capacity misses | Longer hit time, more area, power and cost |

Miss rate against block size is U-shaped. At first, larger blocks exploit spatial locality; past some point the cache holds too few blocks and the miss rate rises again. The rise starts earlier for small caches.

```
Miss rate
   |
   | *                                   *
   |    *                           *        <- too few blocks:
   |       *                   *                conflict and capacity
   |          *    *    *   *                   misses rise
   |    spatial locality cuts
   |    compulsory misses
   +-----------------------------------------> Block size
```

Since the miss penalty keeps growing with block size, the block size with the lowest AMAT is usually smaller than the one with the lowest miss rate.

Hennessy and Patterson report two rules of thumb from their benchmark measurements. They are observations, not laws:

- **2:1 cache rule**: a direct-mapped cache of size N has about the same miss rate as a 2-way set-associative cache of size N/2 (observed for caches up to about 128 KB).
- For the cache sizes they measured, 8-way set associativity removes nearly as many misses as full associativity.

## 🛠️ Techniques to Improve Cache Performance

AMAT has three terms, and each technique targets one of them.

### Reduce the miss rate

- **Larger blocks, larger caches, higher associativity**: see the trade-offs above.
- **Hardware prefetching**: the cache detects a pattern (the next line, or a constant stride) and fetches blocks before they are requested. Accurate prefetches turn misses into hits. Inaccurate ones waste memory bandwidth and evict useful data (cache pollution).
- **Software prefetching**: the compiler or programmer inserts prefetch instructions, such as `__builtin_prefetch` in GCC and Clang or the `PREFETCHh` instructions on x86. The prefetch must be early enough to hide the latency, but not so early that the block is evicted before it is used.
- **Compiler and code changes**: loop interchange, loop blocking (tiling) and better data layout improve locality. [Cache Memory](./cache-memory.md) has examples.

### Reduce the miss penalty

- **Multi-level caches**: an L2 (and L3) catches most L1 misses, so the usual L1 miss penalty is the L2 hit time rather than a trip to DRAM.
- **Victim cache**: a small, fully associative buffer that holds blocks recently evicted from L1. On an L1 miss it is checked first; a hit there swaps the block back in a cycle or two instead of going to L2. It recovers many conflict misses of a direct-mapped cache (Jouppi, 1990).
- **Critical word first and early restart**: with critical word first, memory sends the requested word first and the CPU resumes as soon as it arrives, while the rest of the block fills in. Early restart fetches the block in normal order but resumes as soon as the requested word arrives. Both help most with large blocks.
- **Write buffer**: write-through writes and dirty write-backs wait in a buffer instead of stalling the CPU. A read miss must then either check the buffer for its address or wait for the buffer to drain; checking and letting the read go first is the usual choice. A merging (write-combining) buffer combines writes to the same block into one transfer.
- **Non-blocking (lockup-free) caches**: the cache keeps serving hits while a miss is outstanding (*hit under miss*), and can track several outstanding misses at once (*miss under miss*) using miss status holding registers (MSHRs). Out-of-order processors rely on this to overlap misses with each other and with computation.

### Reduce the hit time

- **Small, simple L1**: a small L1 with modest associativity fits in one or a few clock cycles. That is why L1 caches stay small even though larger ones would miss less.
- **Way prediction**: predict which way of the set will hit and check that way first, giving close to direct-mapped hit time with set-associative miss rates.
- **Virtually indexed, physically tagged (VIPT) L1**: index the cache with page-offset bits while the TLB translates the page number in parallel. See [Paging](./paging.md) for the TLB.
- **Pipelined cache access**: split the access across several cycles so the clock can be faster. Latency in cycles grows, but a new access can start every cycle.

| Technique | Main target |
|---|---|
| Larger blocks, larger cache, higher associativity | Miss rate |
| Prefetching (hardware or software) | Miss rate (compulsory and capacity misses) |
| Compiler optimizations (blocking, loop interchange) | Miss rate |
| Victim cache | Miss penalty of conflict misses |
| Multi-level caches | Miss penalty |
| Critical word first, early restart | Miss penalty |
| Write buffer, read priority over writes | Miss penalty and write stalls |
| Non-blocking caches | Effective miss penalty (overlapping misses) |
| Small simple L1, way prediction, VIPT | Hit time |

## 🧮 Solved Problems

### Problem 1: Single-level AMAT

A cache has a 1-cycle hit time and a 4% miss rate. A miss costs 80 cycles. The clock is 2 GHz. Find AMAT in cycles and nanoseconds. Then consider a larger cache with a 3% miss rate and a 2-cycle hit time.

```
AMAT = 1 + 0.04 × 80 = 1 + 3.2 = 4.2 cycles
Cycle time at 2 GHz = 0.5 ns  ->  AMAT = 4.2 × 0.5 = 2.1 ns

Larger cache: AMAT = 2 + 0.03 × 80 = 2 + 2.4 = 4.4 cycles
```

**Answer:** 4.2 cycles (2.1 ns). The larger cache has a lower miss rate but a higher AMAT (4.4 cycles), so it is slower.

### Problem 2: Two levels, local and global miss rates

In 1000 memory references there are 40 misses in L1 and 20 misses in L2. L1 hit time is 1 cycle, L2 hit time is 10 cycles, and main memory takes 200 cycles. There are 1.5 memory references per instruction. (This is the classic Hennessy and Patterson example.)

**(a) Miss rates**

```
L1 miss rate (local = global) = 40 / 1000 = 4%
L2 local miss rate            = 20 / 40   = 50%
L2 global miss rate           = 20 / 1000 = 2%   (= 4% × 50%)
```

**(b) AMAT**

```
AMAT = 1 + 0.04 × (10 + 0.5 × 200)
     = 1 + 0.04 × 110
     = 1 + 4.4 = 5.4 cycles
```

**(c) Memory stall cycles per instruction**

```
References per 1000 instructions = 1000 × 1.5 = 1500
L1 misses per 1000 instructions  = 1500 × 0.04 = 60
L2 misses per 1000 instructions  = 1500 × 0.02 = 30

Stalls per instruction = (60 × 10 + 30 × 200) / 1000 = (600 + 6000) / 1000 = 6.6 cycles
Check: (AMAT − hit time) × references per instruction = (5.4 − 1) × 1.5 = 6.6
```

**(d) Without L2**

```
AMAT = 1 + 0.04 × 200 = 9 cycles
```

**Answer:** the L2 cuts AMAT from 9 to 5.4 cycles even though its local miss rate is 50%.

### Problem 3: Hierarchical vs simultaneous access

**(a) Two levels.** Tc = 10 ns, Tm = 100 ns, h = 0.9.

```
Hierarchical: 0.9 × 10 + 0.1 × (10 + 100) = 9 + 11 = 20 ns
Simultaneous: 0.9 × 10 + 0.1 × 100        = 9 + 10 = 19 ns
```

**(b) Three levels.** T1 = 2 ns, H1 = 0.8; T2 = 10 ns, H2 = 0.9 (local); T3 = 100 ns, H3 = 1.

```
Hierarchical:
T = 0.8 × 2 + 0.2 × 0.9 × (2 + 10) + 0.2 × 0.1 × (2 + 10 + 100)
  = 1.6 + 2.16 + 2.24 = 6.0 ns
Check with AMAT: 2 + 0.2 × (10 + 0.1 × 100) = 2 + 0.2 × 20 = 6.0 ns

Simultaneous:
T = 0.8 × 2 + 0.2 × 0.9 × 10 + 0.2 × 0.1 × 100
  = 1.6 + 1.8 + 2.0 = 5.4 ns
```

**(c) Required hit rate.** With Tc = 10 ns and Tm = 100 ns, what hit rate gives an effective access time of 15 ns?

```
Hierarchical: 10 + (1 − h) × 100 = 15        ->  1 − h = 0.05   ->  h = 0.95
Simultaneous: 10h + 100(1 − h) = 15          ->  100 − 90h = 15 ->  h = 85/90 ≈ 0.944
```

**Answer:** (a) 20 ns and 19 ns; (b) 6.0 ns and 5.4 ns; (c) 0.95 and about 0.944.

### Problem 4: Write-through with a read/write mix

80% of accesses are reads and 20% are writes. Tc = 20 ns, Tm = 200 ns, and the read hit rate is 0.9. The cache is write-through with no write allocate, reads are hierarchical, and there is no write buffer, so every write takes Tm (the cache copy, if any, is updated in parallel).

```
Average read time = 0.9 × 20 + 0.1 × (20 + 200) = 18 + 22 = 40 ns
Write time        = 200 ns
Average access    = 0.8 × 40 + 0.2 × 200 = 32 + 40 = 72 ns

With a write buffer that never fills (writes finish at cache speed):
Average access    = 0.8 × 40 + 0.2 × 20 = 32 + 4 = 36 ns
```

**Answer:** 72 ns without a write buffer, 36 ns with one. Writes are only 20% of accesses but cost 40 of the 72 ns. Some versions of this problem charge a read miss Tm instead of Tc + Tm (giving 38 ns for reads); the method is the same.

### Problem 5: CPI with memory stalls

A processor has a CPI of 2 with a perfect cache. The I-cache miss rate is 2%, the D-cache miss rate is 4%, the miss penalty is 100 cycles, and 36% of instructions are loads or stores. (This is the classic Patterson and Hennessy example.)

```
I-cache stalls per instruction = 0.02 × 100        = 2.00
D-cache stalls per instruction = 0.36 × 0.04 × 100 = 1.44
CPI_effective                  = 2 + 2.00 + 1.44   = 5.44

Speedup with a perfect cache   = 5.44 / 2 = 2.72
```

Now double the clock rate. Memory latency stays the same in nanoseconds, so the miss penalty becomes 200 cycles:

```
CPI_fast = 2 + 0.02 × 200 + 0.36 × 0.04 × 200 = 2 + 4 + 2.88 = 8.88

Speedup  = (IC × 5.44 × T) / (IC × 8.88 × T/2) = 5.44 / 4.44 ≈ 1.23
```

If instead the pipeline improves so CPI_base = 1, stalls take 3.44 / 4.44 ≈ 77% of the time, against 3.44 / 5.44 ≈ 63% before.

**Answer:** CPI = 5.44. Doubling the clock gives a speedup of about 1.23, not 2.

### Problem 6: Miss penalty and memory organization

A cache block holds 4 words of 4 bytes. Sending the address takes 1 cycle, each DRAM access takes 15 cycles, and sending one word over the bus takes 1 cycle. Compare three memory organizations. (Another classic Patterson and Hennessy example.)

```
One-word-wide memory and bus:   1 + 4 × 15 + 4 × 1 = 65 cycles
                                bandwidth = 16 bytes / 65 cycles ≈ 0.25 bytes/cycle

Four-word-wide memory and bus:  1 + 15 + 1 = 17 cycles
                                bandwidth = 16 / 17 ≈ 0.94 bytes/cycle

Four interleaved banks,         1 + 15 + 4 × 1 = 20 cycles
one-word bus:                   bandwidth = 16 / 20 = 0.80 bytes/cycle
```

**Answer:** 65, 17 and 20 cycles. Interleaving gets most of the benefit of a wide memory without a wide bus, because the four bank accesses overlap. See [Memory Types (RAM & ROM)](./memory-types.md) for how memory is built from chips.

## 🎯 Interview Questions & Answers

### Q1: What is AMAT, and why is miss rate alone a poor measure of cache performance?
**Answer:** AMAT is the average time per memory access: hit time + miss rate × miss penalty. Miss rate ignores the other two terms. A larger or more associative cache can lower the miss rate but lengthen the hit time, which is paid on every access, so AMAT can rise (Problem 1: 4.2 against 4.4 cycles). A low miss rate is also worth less if each miss is cheap, for example when a good L2 sits behind L1. For whole-program performance, go one step further and compare CPU time.

### Q2: What is the difference between local and global miss rate, and which one should you use to judge an L2 cache?
**Answer:** Local miss rate divides a level's misses by the accesses that reach that level; global miss rate divides them by all accesses the CPU makes. For L2, global miss rate = L1 miss rate × L2 local miss rate. Judge L2 by its global miss rate or its effect on AMAT. Its local miss rate always looks high because L1 has already served the easy hits. In Problem 2 the L2 has a 50% local miss rate but only a 2% global miss rate, and it cuts AMAT from 9 to 5.4 cycles.

### Q3: How do hierarchical and simultaneous access differ in effective access time calculations?
**Answer:** In hierarchical access, memory is accessed only after the cache misses, so a miss costs Tc + Tm; in simultaneous access, cache and memory start together, so a miss costs only Tm.

```
Hierarchical: T = h·Tc + (1 − h)(Tc + Tm)
Simultaneous: T = h·Tc + (1 − h)·Tm
```

With Tc = 10 ns, Tm = 100 ns and h = 0.9, they give 20 ns and 19 ns. Simultaneous access is slightly faster, but it starts a memory access on every reference, including the hits, which wastes memory bandwidth and power. That is why most processors look up the levels one after another.

### Q4: Does a larger block size always reduce the miss rate?
**Answer:** No. Larger blocks cut compulsory misses by exploiting spatial locality, but for a fixed cache size they mean fewer blocks, so conflict and capacity misses rise once blocks get too large. The miss rate against block size is U-shaped, and the rise starts earlier in small caches. Larger blocks also raise the miss penalty, because more bytes must be transferred, so the block size that minimizes AMAT is usually smaller than the one that minimizes miss rate.

### Q5: Is higher associativity always better?
**Answer:** No. Higher associativity removes conflict misses, but it lengthens the hit time (more tag comparators and a wider multiplexer) and uses more power, and the gains shrink quickly: Hennessy and Patterson found 8-way about as effective as fully associative for the caches they measured. Since the hit time is paid on every access, L1 caches use modest associativity, while L2 and L3 caches, where the miss penalty matters more than the hit time, use higher associativity.

### Q6: A processor has a base CPI of 1.0, an I-cache miss rate of 1%, a D-cache miss rate of 5%, 30% loads and stores, and a 50-cycle miss penalty. What is the effective CPI, and what fraction of time is spent stalled?
**Answer:** The effective CPI is 2.25, and about 56% of the time is spent stalled.

```
I-cache stalls = 0.01 × 50        = 0.50 cycles per instruction
D-cache stalls = 0.30 × 0.05 × 50 = 0.75 cycles per instruction
CPI_effective  = 1.0 + 0.50 + 0.75 = 2.25
Stalled share  = 1.25 / 2.25 ≈ 0.556 = 55.6%
```

A perfect cache would make this processor 2.25 times faster.

### Q7: What are a victim cache and a non-blocking cache, and what does each improve?
**Answer:** A victim cache is a small, fully associative buffer that holds blocks recently evicted from L1; a non-blocking cache keeps working while misses are outstanding. The victim cache lowers the cost of conflict misses: when a just-evicted block is needed again, it comes back in a cycle or two instead of from L2. A non-blocking cache serves hits during a miss (hit under miss) and can have several misses in flight (miss under miss), tracked by MSHRs. That overlaps miss latencies and lowers the effective miss penalty, which out-of-order processors depend on.

### Q8: Why are L1 caches kept small when a larger cache would miss less?
**Answer:** Because the L1 hit time is on the critical path of every load and instruction fetch, and a larger array is slower. Longer word lines and bit lines, more ways and a wider multiplexer all add delay, and an extra cycle of load latency slows every dependent instruction. A virtually indexed, physically tagged L1 has another limit: to avoid aliasing, cache size divided by associativity should not exceed the page size. With 4 KB pages that allows 32 KB at 8 ways or 48 KB at 12 ways, which is one reason many x86 L1 data caches have those sizes. Capacity is left to the L2 and L3.

---
[← Back to Main Guide](./README.md) | [← Previous: Cache Memory & Mapping Techniques](./cache-memory.md) | [Next: Memory Types (RAM & ROM) →](./memory-types.md)

**Related Topics:**

- [Cache Memory & Mapping Techniques](./cache-memory.md) - Mapping, replacement and write policies used in these calculations
- [Memory Types (RAM & ROM)](./memory-types.md) - SRAM and DRAM, the technologies behind caches and main memory
- [Pipelining & Hazards](./pipelining-hazards.md) - How memory stalls and pipeline stalls add to CPI
- [Paging](./paging.md) - TLBs and effective access time with address translation
- [Virtual Memory & Page Replacement](./virtual-memory.md) - The next level of the hierarchy, where a miss is a page fault
