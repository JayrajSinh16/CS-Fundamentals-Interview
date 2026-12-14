# RAID Levels

RAID (Redundant Array of Independent Disks) combines several physical disks into one logical volume to gain performance through striping, reliability through mirroring or parity, or both. Interviewers ask about it because each level is a clear trade-off between capacity, fault tolerance and write cost, and because the numericals (usable capacity, failures tolerated, write penalty) and the trick questions (RAID 10 vs 01, "is RAID a backup?") are easy to get wrong.

## 🎯 Core Concepts

### Origin of the Name

The term comes from the 1988 paper by Patterson, Gibson and Katz, "A Case for Redundant Arrays of Inexpensive Disks (RAID)". The industry later replaced "Inexpensive" with "Independent". The paper defined levels 1 to 5; RAID 0 and RAID 6 were named afterwards.

### Building Blocks

- **Striping**: Split data into chunks (the **stripe unit** or **chunk**, for example 64 KiB) and place consecutive chunks on different disks. One **stripe** is the set of chunks at the same position on every disk. Striping adds performance, not redundancy.
- **Mirroring**: Write identical copies of the data to two or more disks.
- **Parity**: Store the XOR of the data chunks in a stripe. If any one chunk is lost, XOR-ing all the others (including parity) rebuilds it.
- **Degraded mode**: The array is still working after a disk failure, but with reduced or no redundancy, and reads of the lost disk's data must be reconstructed.
- **Rebuild (resync)**: Reconstructing the failed disk's contents onto a replacement. A **hot spare** is an idle disk that the controller uses automatically when a disk fails.
- **Hardware vs software RAID**: A hardware controller does the work on a card, often with a battery- or flash-backed write cache. Software RAID runs in the OS: Linux `md` (managed with `mdadm`), Windows Storage Spaces, or ZFS RAID-Z.

### How XOR Parity Works

```
D0 = 1011
D1 = 0110
D2 = 1100
P  = D0 xor D1 xor D2 = 1011 xor 0110 xor 1100 = 0001

Disk holding D1 fails:
D1 = D0 xor D2 xor P = 1011 xor 1100 xor 0001 = 0110   (recovered)
```

XOR works because x xor x = 0: XOR-ing everything that survives cancels every block except the missing one. The same idea in Python, including the shortcut used for small writes:

```python
from functools import reduce


def xor_blocks(blocks):
    return bytes(reduce(lambda a, b: a ^ b, column) for column in zip(*blocks))


data = [b"RAID", b"is n", b"ot a", b"back"]   # 4 data blocks on 4 disks
parity = xor_blocks(data)                    # parity block on a 5th disk

lost = 2                                     # disk 2 fails
survivors = [blk for i, blk in enumerate(data) if i != lost] + [parity]
print("rebuilt block:", xor_blocks(survivors))

# Small write: update one block without reading the other data disks
new = b"OT A"
new_parity = xor_blocks([parity, data[lost], new])   # P' = P xor D_old xor D_new
data[lost] = new
print("parity correct:", new_parity == xor_blocks(data))
```

Output:

```
rebuilt block: b'ot a'
parity correct: True
```

Parity can rebuild a lost block only when the controller **knows which disk failed**. It cannot tell which disk returned silently wrong data; that needs checksums, which file systems such as ZFS and Btrfs add.

## 🧱 The Standard Levels

In the diagrams, A1, A2, ... are consecutive chunks of data, and Ap, Aq are parity chunks for stripe A.

### RAID 0: Striping, No Redundancy

```
  Disk 0   Disk 1   Disk 2
  [ A1 ]   [ A2 ]   [ A3 ]
  [ A4 ]   [ A5 ]   [ A6 ]
```

- **Capacity**: N × disk size (100%).
- **Fault tolerance**: none. Losing **any** disk loses the whole array, so an N-disk RAID 0 is less reliable than one disk.
- **Performance**: reads and writes both scale up to about N times one disk for large transfers.
- **Use**: scratch space and caches that can be regenerated. Strictly, it has no redundancy, so the "R" in RAID does not apply.

### RAID 1: Mirroring

```
  Disk 0   Disk 1
  [ A1 ]   [ A1 ]
  [ A2 ]   [ A2 ]
```

- **Capacity**: one disk's worth, whatever the number of copies (50% for a two-way mirror).
- **Fault tolerance**: N − 1 disk failures for an N-way mirror.
- **Performance**: reads can be served by either copy, so random read throughput can roughly double; every write goes to all copies, so writes are no faster than one disk.
- **Rebuild**: simple copy from the surviving disk, with no parity calculation.
- **Use**: boot and OS disks, small servers, anything that needs simplicity and fast recovery.

### RAID 2: Bit-Level Striping with Hamming Code

- Data is striped **bit by bit** across disks, and extra disks store a Hamming error-correcting code (for example, 4 data disks and 3 check disks for a Hamming(7,4) code, giving 4/7 = 57% capacity).
- All spindles must rotate in sync, and every I/O uses every disk.
- Designed to correct a failed disk using the code.
- **Obsolete**: modern drives already carry their own internal ECC, so dedicated Hamming disks are wasted. It appears in exams, not in data centers.

### RAID 3: Byte-Level Striping with a Dedicated Parity Disk

```
  Disk 0     Disk 1     Disk 2     Disk 3 (parity)
  [ byte 0 ] [ byte 1 ] [ byte 2 ] [ P(0-2) ]
  [ byte 3 ] [ byte 4 ] [ byte 5 ] [ P(3-5) ]
```

- **Capacity**: (N − 1) × disk size. **Fault tolerance**: 1 disk.
- Every request touches every disk, so the array serves **one request at a time** with high bandwidth. Good for long sequential streams, poor for many small random requests.
- Needs synchronized spindles; rarely used today.

### RAID 4: Block-Level Striping with a Dedicated Parity Disk

```
  Disk 0   Disk 1   Disk 2   Disk 3 (parity)
  [ A1 ]   [ A2 ]   [ A3 ]   [ Ap ]
  [ B1 ]   [ B2 ]   [ B3 ]   [ Bp ]
  [ C1 ]   [ C2 ]   [ C3 ]   [ Cp ]
```

- **Capacity**: (N − 1) × disk size. **Fault tolerance**: 1 disk.
- Unlike RAID 3, a small read touches only one disk, so independent reads run in parallel.
- **Bottleneck**: every write must also update the single parity disk, so the parity disk limits write throughput, however many data disks there are.
- RAID 4 works well when writes arrive as full stripes; NetApp's WAFL file system, which gathers writes into full stripes, is a known user of RAID 4 and its double-parity variant RAID-DP.

### RAID 5: Block-Level Striping with Distributed Parity

```
  Disk 0   Disk 1   Disk 2   Disk 3
  [ A1 ]   [ A2 ]   [ A3 ]   [ Ap ]
  [ B1 ]   [ B2 ]   [ Bp ]   [ B3 ]
  [ C1 ]   [ Cp ]   [ C2 ]   [ C3 ]
  [ Dp ]   [ D1 ]   [ D2 ]   [ D3 ]
```

- **Capacity**: (N − 1) × disk size; minimum 3 disks. **Fault tolerance**: 1 disk.
- Parity rotates across all disks, removing RAID 4's parity-disk bottleneck. Small writes to different stripes can proceed in parallel if their parity chunks are on different disks.
- **Reads**: fast, close to RAID 0 with N − 1 data disks.
- **Small writes**: 4 disk I/Os each (the small-write penalty, below).
- **Degraded mode**: every read of the failed disk's data requires reading all the other disks in the stripe.

### RAID 6: Block-Level Striping with Double Distributed Parity

```
  Disk 0   Disk 1   Disk 2   Disk 3   Disk 4
  [ A1 ]   [ A2 ]   [ A3 ]   [ Ap ]   [ Aq ]
  [ B1 ]   [ B2 ]   [ Bp ]   [ Bq ]   [ B3 ]
  [ C1 ]   [ Cp ]   [ Cq ]   [ C2 ]   [ C3 ]
```

- Two independent parity chunks per stripe: **P** is plain XOR, **Q** is a Reed-Solomon code computed with Galois-field arithmetic. With two equations, any two missing chunks can be solved for.
- **Capacity**: (N − 2) × disk size; minimum 4 disks. **Fault tolerance**: any 2 disks.
- **Small writes**: 6 disk I/Os each, and more CPU work for Q.
- **Use**: large arrays of large disks, where a second failure during a long rebuild is a real risk.

### RAID 10 (RAID 1+0): A Stripe of Mirrors

```
               RAID 0 (stripe)
          +-----------+-----------+
       RAID 1      RAID 1      RAID 1
      +------+    +------+    +------+
      D0   D1     D2   D3     D4   D5
      A1   A1     A2   A2     A3   A3
      A4   A4     A5   A5     A6   A6
```

- Disks are first paired into mirrors, then data is striped across the pairs.
- **Capacity**: N / 2 × disk size; minimum 4 disks. **Fault tolerance**: 1 disk guaranteed, and up to N / 2 if each failure hits a different pair.
- **Performance**: fast reads and writes; a small write costs 2 I/Os and no parity calculation.
- **Rebuild**: copy one disk from its mirror partner; the rest of the array is not involved.
- **Use**: databases and other write-heavy, latency-sensitive workloads.

### RAID 01 (RAID 0+1): A Mirror of Stripes

```
                 RAID 1 (mirror)
          +-------------+-------------+
       RAID 0 set A              RAID 0 set B
      +-----+-----+             +-----+-----+
      D0    D1    D2            D3    D4    D5
      A1    A2    A3            A1    A2    A3
```

- Two complete RAID 0 sets mirror each other. Same capacity as RAID 10 (N / 2).
- **Weaker fault tolerance**: one failed disk takes its whole stripe set offline, so the array is now a single RAID 0 set, and **any** failure in the other set is fatal.
- **Slower rebuild**: the whole failed stripe set is resynchronized, not just one disk.
- This is why RAID 10 is preferred: same disks, same capacity, better survival odds (see Problem 4).

### Nested and Other Variants

- **RAID 50 / RAID 60**: stripe (RAID 0) across several RAID 5 or RAID 6 groups, trading capacity for faster rebuilds and higher throughput.
- **ZFS RAID-Z (1, 2, 3)**: single, double or triple parity like RAID 5/6, but with variable-width stripes written copy-on-write, which avoids the RAID 5 "write hole" described below.

## ✍️ The Small-Write Penalty

When a write is smaller than a full stripe, a parity RAID must keep the parity correct without rewriting the whole stripe. It uses **read-modify-write**:

```
P_new = P_old xor D_old xor D_new

RAID 5 small write:
  1. read  old data      D_old
  2. read  old parity    P_old
  3. write new data      D_new
  4. write new parity    P_new          -> 4 I/Os for one logical write

RAID 6 small write: read D, P, Q; write D, P, Q -> 6 I/Os
```

| Level | Disk I/Os per small random write |
|-------|----------------------------------|
| RAID 0 | 1 |
| RAID 1 / RAID 10 | 2 (one per copy) |
| RAID 5 | 4 |
| RAID 6 | 6 |

- **Full-stripe writes** avoid the penalty: if all data chunks of a stripe are written together, parity is computed from the new data alone. Controllers with write-back cache, and file systems that batch writes, try to turn small writes into full-stripe writes.
- **The write hole**: if power fails after the data is written but before the parity is, the stripe's parity is silently wrong, and a later rebuild produces corrupt data. Battery- or flash-backed controller cache, a write journal (Linux `md` offers one) or copy-on-write designs (ZFS RAID-Z) close the hole.

## 🔧 Rebuild Risk

When a disk fails in RAID 5, the array has **no redundancy** until the rebuild finishes. The rebuild must read every sector of every surviving disk, and:

- **Rebuild time grows with disk size**: a large disk can take a day or more to rebuild, longer if the array is serving normal traffic at the same time (see Problem 5).
- **Unrecoverable read errors (UREs)**: a sector that cannot be read during the rebuild cannot be reconstructed, because there is no remaining redundancy. Data sheets commonly specify at most 1 URE per 10¹⁴ bits read for desktop drives, and 1 per 10¹⁵ bits or better for enterprise drives. These are upper bounds, not measured rates, but large arrays read enough bits that the risk is significant. Depending on the controller, a URE loses one stripe or aborts the whole rebuild.
- **Correlated failures**: disks from the same batch, with the same age and workload, tend to fail close together, and the heavy rebuild load stresses the survivors.

This is why RAID 6 or RAID 10 is the usual recommendation for arrays of multi-terabyte hard disks.

## 🚫 RAID Is Not a Backup

RAID protects against **disk hardware failure** and keeps the system running while a disk is replaced. It does not protect against:

- Accidental deletion or overwriting: the mistake is written to every mirror and parity block at once.
- Ransomware, malware and software bugs that corrupt files.
- File system corruption, or a failing controller that writes garbage to all disks.
- Losing the whole machine: theft, fire, flood, power surge.
- More simultaneous disk failures than the level tolerates.

A backup is an independent copy, separated in time (you can restore yesterday's version) and in place (it does not share the server's fate). A common guideline is the **3-2-1 rule**: 3 copies of the data, on 2 different kinds of media, with 1 copy off-site. Snapshots help with deletion, but they live on the same disks, so they are not a backup either unless they are copied elsewhere.

## ⚖️ Comparison of RAID Levels

N = number of disks, S = size of one disk.

| Level | Technique | Min disks | Usable capacity | Disk failures tolerated | Reads | Small writes (I/Os) | Typical use |
|-------|-----------|-----------|-----------------|-------------------------|-------|---------------------|-------------|
| 0 | Block striping | 2 | N × S | 0 | Excellent | 1 | Scratch, caches |
| 1 | Mirroring | 2 | S | N − 1 | Very good | 2 (N for N-way) | OS disks, small servers |
| 2 | Bit striping + Hamming | Varies (7 for 4 data + 3 check) | Data disks × S | 1 | Good (one request at a time) | All disks | Historical only |
| 3 | Byte striping + parity disk | 3 | (N − 1) × S | 1 | Good for sequential | All disks | Historical, streaming |
| 4 | Block striping + parity disk | 3 | (N − 1) × S | 1 | Very good | 4 (parity disk is the bottleneck) | Full-stripe-write systems |
| 5 | Block striping + distributed parity | 3 | (N − 1) × S | 1 | Very good | 4 | Read-heavy, general file storage |
| 6 | Block striping + double distributed parity | 4 | (N − 2) × S | 2 | Very good | 6 | Large arrays of big disks |
| 10 (1+0) | Stripe of mirrors | 4 | N / 2 × S | 1 guaranteed, up to N / 2 | Excellent | 2 | Databases, write-heavy |
| 01 (0+1) | Mirror of stripes | 4 | N / 2 × S | 1 guaranteed, up to N / 2 if all in one set | Excellent | 2 | Rarely chosen; RAID 10 is better |

## 🧮 Solved Problems

Disk sizes below are in decimal TB, as drive makers label them. An operating system that reports binary units will show a "4 TB" disk as 4 × 10¹² / 2⁴⁰ ≈ 3.64 TiB; that is a unit difference, not lost space.

### Problem 1: Usable Capacity of Six 4 TB Disks

**Given**: Six 4 TB disks. Find the usable capacity, efficiency and failures tolerated for RAID 0, 5, 6, 10, and a 6-way RAID 1 mirror.

```
Raw capacity = 6 × 4 = 24 TB

RAID 0:  6 × 4       = 24 TB   (100 %)    tolerates 0
RAID 5:  (6 - 1) × 4 = 20 TB   (83.3 %)   tolerates 1
RAID 6:  (6 - 2) × 4 = 16 TB   (66.7 %)   tolerates 2
RAID 10: (6 / 2) × 4 = 12 TB   (50 %)     tolerates 1 guaranteed, up to 3
RAID 1 (6-way):        4 TB    (16.7 %)   tolerates 5
```

**Answer**: **24, 20, 16, 12 and 4 TB** respectively.

### Problem 2: Mixed Disk Sizes

**Given**: RAID 5 built from three 4 TB disks and one 2 TB disk. What is the usable capacity?

```
Each member contributes only the size of the smallest disk: 2 TB
Usable = (4 - 1) × 2 TB = 6 TB
Unused = 3 × (4 - 2) TB = 6 TB on the larger disks
```

**Answer**: **6 TB**. Standard RAID treats every member as the size of the smallest one, so mixing sizes wastes space.

### Problem 3: Disks Needed for a Target Capacity

**Given**: 6 TB disks; at least 30 TB usable is required. How many disks are needed for RAID 5, RAID 6 and RAID 10?

```
30 / 6 = 5 disks' worth of data

RAID 5:  N - 1 >= 5  ->  N = 6
RAID 6:  N - 2 >= 5  ->  N = 7
RAID 10: N / 2 >= 5  ->  N = 10
```

**Answer**: **6, 7 and 10** disks.

### Problem 4: RAID 10 vs RAID 01 After One Failure

**Given**: One disk has already failed. Assuming every remaining disk is equally likely to fail next, what is the probability that the next failure destroys the array? Compute for 4 and 6 disks.

```
RAID 10: fatal only if the failed disk's mirror partner fails
         4 disks: 1 partner among 3 survivors = 1/3 ≈ 33 %
         6 disks: 1 partner among 5 survivors = 1/5 = 20 %

RAID 01: the failed disk's stripe set is already offline;
         fatal if ANY disk of the other set fails
         4 disks: 2 of 3 survivors = 2/3 ≈ 67 %
         6 disks: 3 of 5 survivors = 3/5 = 60 %
```

**Answer**: RAID 10 **1/3 and 1/5**; RAID 01 **2/3 and 3/5**. Same disks and capacity, but RAID 01 is two to three times as likely to be lost on the next failure.

### Problem 5: Rebuild Time and URE Risk

**Given**: A RAID 5 array of five 12 TB desktop disks. One fails. Assume the rebuild reads at a sustained 150 MB/s with no other load, and use the data-sheet figure of 1 URE per 10¹⁴ bits read. Find (a) the rebuild time and (b) the chance of completing the rebuild without a URE.

```
(a) Rebuild time = 12 × 10^12 bytes / (150 × 10^6 bytes/s)
                 = 80,000 s ≈ 22.2 hours

(b) Data read    = 4 surviving disks × 12 TB = 48 TB
                 = 48 × 10^12 × 8 bits = 3.84 × 10^14 bits
    Expected UREs = 3.84 × 10^14 / 10^14 = 3.84
    P(no URE)     ≈ e^(-3.84) ≈ 0.021 ≈ 2.1 %
    With the enterprise figure (1 per 10^15 bits): e^(-0.384) ≈ 68 %
```

**Answer**: (a) about **22 hours** at best; (b) about **2%** taking the desktop specification literally, about **68%** with the enterprise one. Real drives usually do better than their data-sheet bound, so treat (b) as a worst case. The trend is the point: bigger disks mean longer rebuilds and more bits that must read cleanly, which is the argument for RAID 6 or RAID 10.

### Problem 6: Random-Write Performance

**Given**: 8 disks, each assumed to deliver 150 random IOPS. Find the effective IOPS for (a) 100% small random writes and (b) a 70% read / 30% write mix, for RAID 0, 10, 5 and 6.

```
Raw IOPS = 8 × 150 = 1,200
Effective IOPS = Raw / (read fraction × 1 + write fraction × write penalty)

               (a) all writes       (b) 70 % reads, 30 % writes
RAID 0  (×1):  1,200 / 1 = 1,200    1,200 / (0.7 + 0.3) = 1,200
RAID 10 (×2):  1,200 / 2 =   600    1,200 / (0.7 + 0.6) ≈   923
RAID 5  (×4):  1,200 / 4 =   300    1,200 / (0.7 + 1.2) ≈   632
RAID 6  (×6):  1,200 / 6 =   200    1,200 / (0.7 + 1.8) =   480
```

**Answer**: (a) **1,200 / 600 / 300 / 200**; (b) **1,200 / 923 / 632 / 480**. RAID 5 and 6 cost much more than RAID 10 on write-heavy workloads, which is why databases usually sit on RAID 10.

## 🎯 Interview Questions & Answers

### Q1: What is RAID, and what are striping, mirroring and parity?
**Answer:** RAID combines several disks into one logical volume, using striping for performance and mirroring or parity for redundancy. Striping spreads consecutive chunks of data across disks so they can be read or written in parallel, but adds no protection. Mirroring writes identical copies to two or more disks. Parity stores the XOR of the data chunks in each stripe, so any single lost chunk can be recomputed from the others; it costs one disk of capacity instead of half the array, but makes small writes more expensive.

### Q2: When would you choose RAID 5, RAID 6 or RAID 10?
**Answer:** Choose RAID 10 for write-heavy, latency-sensitive workloads such as databases, RAID 6 for large arrays of big disks where capacity matters, and RAID 5 only for small arrays or read-mostly data. RAID 10 has the cheapest writes (2 I/Os) and the fastest, simplest rebuild, but only 50% capacity. RAID 6 survives any two failures with N − 2 capacity, but small writes cost 6 I/Os. RAID 5 gives N − 1 capacity, but a second problem during a long rebuild, such as another failure or an unreadable sector, loses data.

### Q3: RAID 10 and RAID 01 use the same disks and give the same capacity. Which is better, and why?
**Answer:** RAID 10 is better, because it survives more failure combinations and rebuilds faster. In RAID 10 (a stripe of mirrors), the array is lost only if both disks of the same mirror pair fail. In RAID 01 (a mirror of stripes), one failure takes its whole stripe set offline, so any failure in the other set is fatal. With 6 disks, after one failure the chance that the next failure is fatal is 1/5 for RAID 10 but 3/5 for RAID 01. RAID 10 also rebuilds by copying one disk, while RAID 01 resynchronizes a whole stripe set.

### Q4: What is the small-write penalty in RAID 5, and why is RAID 4 worse?
**Answer:** A small write in RAID 5 costs 4 disk I/Os: read the old data and old parity, then write the new data and new parity, with P_new = P_old xor D_old xor D_new. RAID 4 has the same 4-I/O cost, but its parity lives on a single dedicated disk, so every write in the array queues on that one disk, which caps write throughput no matter how many data disks are added. RAID 5 rotates parity across all disks, so writes to different stripes can proceed in parallel. Full-stripe writes avoid the penalty in both.

### Q5: You have eight 2 TB disks. What usable capacity and fault tolerance do RAID 5, RAID 6 and RAID 10 give?
**Answer:** RAID 5 gives 14 TB and tolerates 1 failure; RAID 6 gives 12 TB and tolerates any 2; RAID 10 gives 8 TB and tolerates 1 guaranteed, up to 4.

```
RAID 5:  (8 - 1) × 2 = 14 TB
RAID 6:  (8 - 2) × 2 = 12 TB
RAID 10: (8 / 2) × 2 =  8 TB   (4 mirror pairs; survives if no pair loses both disks)
```

### Q6: Why is RAID 5 considered risky for arrays of large disks?
**Answer:** Because a RAID 5 array has no redundancy during a rebuild, and with large disks the rebuild takes many hours and must read every bit of every surviving disk. During that window a second disk failure, or a single unrecoverable read error on a surviving disk, means data that cannot be reconstructed. Data-sheet error rates of 1 in 10¹⁴ bits make a clean read of tens of terabytes far from certain, the rebuild load stresses disks of the same age, and failures are correlated. RAID 6 or RAID 10 keeps redundancy during the rebuild.

### Q7: Is RAID a backup?
**Answer:** No; RAID protects only against disk hardware failure, not against data loss in general. If a user deletes a file, ransomware encrypts it, or software corrupts it, RAID faithfully writes the damage to every mirror and parity block at once. It also offers no protection against controller failure, theft, fire or flood, because every copy is in the same machine. A backup is an independent copy you can restore from a point in time, ideally following the 3-2-1 rule: 3 copies, 2 media types, 1 off-site.

### Q8: Does RAID 1 make reads faster, writes faster, or both?
**Answer:** RAID 1 can make reads faster, but not writes. Every write must go to every copy, so write throughput is that of a single disk at best, and slightly worse because the write completes only when the slowest disk finishes. Reads can be served from either copy, so a controller can spread random reads across the mirrors and roughly double read IOPS for a two-way mirror. Whether a single sequential stream gets faster depends on the implementation.

---
[← Back to Main Guide](./README.md) | [← Previous: I/O Techniques](./io-techniques.md)

**Related Topics:**

- [I/O Techniques](./io-techniques.md) - DMA and controllers that move data to and from the array
- [Disk Scheduling Algorithms](./disk-scheduling.md) - Seek and rotational costs behind each RAID disk I/O
- [File Organization Methods](./file-organization.md) - How the file system allocates the blocks that RAID stripes across disks
- [Sharding vs Replication](../DBMS/sharding-vs-replication.md) - The same striping and mirroring ideas applied across machines
