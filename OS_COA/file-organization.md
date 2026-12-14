# File Organization Methods

A file system has to answer three questions: how a program reads a file (the **access method**), where the file's blocks go on disk (the **allocation method**), and how the OS keeps track of the blocks that are still free (**free-space management**). Interviewers ask about these because the trade-offs (fragmentation, random-access cost, maximum file size) show whether you understand how a disk is used, and inode max-file-size numericals are a staple of GATE-style exams.

## 🎯 Core Concepts

### Basic Terminology

- **File**: A named collection of related data that the OS stores on secondary storage. To the user it is a sequence of bytes or records; to the disk it is a set of blocks.
- **Block (cluster)**: The unit of allocation on disk, typically 4 KiB. A file always occupies a whole number of blocks, so the last block usually has some unused space (internal fragmentation).
- **Logical block number**: The position of a block inside the file (block 0, 1, 2, ...).
- **Physical block number**: The address of that block on the disk.
- **File Control Block (FCB)**: The per-file metadata record: owner, permissions, size, timestamps and the location of the data blocks. Unix calls it an **inode**; NTFS keeps it in the Master File Table.

### Three Separate Decisions

```
            Program                       File system                      Disk
   "read record 42 of payroll"  --->  which logical block?   --->  which physical block?
          ACCESS METHOD                  (file offset / 4096)        ALLOCATION METHOD

   Free blocks are tracked separately  --->  FREE-SPACE MANAGEMENT (bitmap, free list, ...)
```

The access method is about the interface a program sees. The allocation method is about the on-disk layout. They interact: an allocation method that cannot find block *i* quickly (linked allocation) makes direct access slow.

## 📂 File Access Methods

### 1. Sequential Access

Records are processed in order, one after another. The file system keeps a current-position pointer.

- Operations: `read_next()`, `write_next()` (append), `reset()` (rewind to the start).
- Modelled on magnetic tape, and still the most common pattern: editors, compilers, log files and media players all read files front to back.

```
 start                            current position                end
   |                                     v                         |
   [ rec 0 ][ rec 1 ][ rec 2 ][ rec 3 ][ rec 4 ][ rec 5 ][ rec 6 ]
                                         read_next() -->
```

### 2. Direct (Relative) Access

The file is viewed as a numbered sequence of fixed-size blocks or records, and any block can be read or written in any order.

- Operations: `read(n)`, `write(n)`, or `seek(n)` followed by `read_next()`.
- The block number *n* is **relative** to the start of the file; the OS maps it to a physical block.
- Needed by databases and any program that jumps to a record by key. For fixed-length records of length L, record *r* starts at byte offset `r × L`.

Sequential access is easy to simulate on top of direct access (keep a counter `cp` and call `read(cp++)`). The reverse is very inefficient.

### 3. Indexed (Indexed Sequential) Access

A separate **index** maps keys to block numbers. To find a record, search the index (small, often kept in memory), then read the one block it points to.

```
   Index file (sorted by key)          Relative (data) file
   +---------+-------+               +--------------------------+
   | Adams   |  blk 0 | ----------->  | block 0: Adams ... Baker |
   | Chen    |  blk 1 | ----------->  | block 1: Chen ... Gupta  |
   | Iyer    |  blk 2 | ----------->  | block 2: Iyer ... Khan   |
   +---------+-------+               +--------------------------+
```

For very large files the index itself gets a second-level index. IBM's ISAM (Indexed Sequential Access Method) used this design; B+ tree indexes in databases are its modern descendant.

| Access method | Typical operations | Strength | Weakness | Example use |
|---------------|--------------------|----------|----------|-------------|
| Sequential | read_next, write_next, reset | Simple, fast for whole-file scans | Reaching record *n* means reading all before it | Logs, compilers, media |
| Direct | read(n), write(n), seek | Any block in O(1) block reads | Needs fixed-size blocks/records | Databases, disk images |
| Indexed | search index, then read(n) | Fast lookup by key | Extra space and I/O for the index | Keyed records, ISAM |

## 💾 Allocation Methods

### 1. Contiguous Allocation

Each file occupies a set of consecutive blocks. The directory entry stores only the **start block** and the **length**.

```
Directory                      Disk blocks
+--------+-------+--------+    0   1   2   3   4   5   6   7   8   9  10  11
| file   | start | length |  +---+---+---+---+---+---+---+---+---+---+---+---+
| mail   |   1   |   3    |  |   | m | m | m |   | t | t |   | l | l | l | l |
| tr     |   5   |   2    |  +---+---+---+---+---+---+---+---+---+---+---+---+
| list   |   8   |   4    |
+--------+-------+--------+   Logical block i of a file = start + i
```

- **Access**: Both sequential and direct access are fast. Logical block *i* is simply at `start + i`, and reading the file sequentially needs almost no seeks.
- **Problems**:
  - **External fragmentation**: free space breaks into holes too small for new files. This is the same problem as variable-partition memory allocation (see [Fragmentation](./fragmentation.md)), and the same first-fit/best-fit strategies apply.
  - **File growth**: the OS must know the final size when the file is created. If the next block is taken, the file has to be moved or the write fails.
- **Extents**: Many file systems allocate a contiguous chunk (an **extent**) and link further extents when the file grows. ext4 describes file data with extents (start block + length), and NTFS stores data locations as "runs". Both are contiguous allocation made flexible.
- **Where pure contiguous allocation still fits**: read-only media such as CD-ROMs (ISO 9660), where files never grow.

### 2. Linked Allocation

Each file is a linked list of blocks that may be scattered anywhere. The directory stores the first (and often the last) block; each block holds a pointer to the next.

```
Directory: jeep  start = 9  end = 25

   block 9          block 16          block 1           block 10          block 25
 +--------+--+    +--------+--+     +--------+--+     +--------+--+     +--------+--+
 |  data  |16| -> |  data  | 1| ->  |  data  |10| ->  |  data  |25| ->  |  data  |-1|
 +--------+--+    +--------+--+     +--------+--+     +--------+--+     +--------+--+
                                                                          -1 = end of file
```

- **Advantages**: No external fragmentation; any free block can be used. Files grow easily.
- **Disadvantages**:
  - **Sequential access only** in practice. Reaching logical block *i* means reading the *i* blocks before it, one disk read each.
  - **Pointer overhead**: with 512-byte blocks and 4-byte pointers, 4/512 = 0.78% of every block is pointer, not data.
  - **Reliability**: one damaged pointer loses the rest of the file.
- **Clusters**: grouping blocks into clusters (say 4 blocks) reduces pointer overhead and seeks but increases internal fragmentation.

### 3. File Allocation Table (FAT): Linked Allocation, Moved to a Table

FAT takes the next-block pointers out of the data blocks and stores them together in a table at the start of the volume. The table has one entry per cluster. An entry holds the number of the next cluster, an end-of-file marker, or 0 for a free cluster.

```
Directory entry:  test   first cluster = 217

   cluster   FAT entry
   +-------+-----------+
   |  ...  |           |
   |  100  |     0     |   0 = cluster 100 is free
   |  ...  |           |
   |  217  |    618    |   after 217 comes 618
   |  ...  |           |
   |  339  |    EOF    |   339 is the last cluster
   |  ...  |           |
   |  618  |    339    |   after 618 comes 339
   +-------+-----------+

   Chain for "test": 217 -> 618 -> 339 -> EOF
```

- The FAT is small enough to cache in memory, so following the chain to logical block *i* costs memory lookups, not disk reads. That makes **direct access practical**, which plain linked allocation cannot offer.
- The FAT also doubles as the free-space map: free clusters are the entries equal to 0.
- Variants are named by entry width: FAT12, FAT16 and FAT32 (FAT32 uses 28 of the 32 bits for the cluster number). FAT is still used on USB drives and SD cards because almost every device can read it.
- Weakness: without caching, every access first seeks to the FAT and then to the data.

### 4. Indexed Allocation

All of a file's block pointers are gathered into one **index block**. Entry *i* of the index block points to logical block *i*.

```
Directory: jeep  index block = 19

   index block 19           data blocks
   +------+
   |   9  |  ---> block 9    (logical 0)
   |  16  |  ---> block 16   (logical 1)
   |   1  |  ---> block 1    (logical 2)
   |  10  |  ---> block 10   (logical 3)
   |  25  |  ---> block 25   (logical 4)
   |  -1  |  (unused)
   +------+
```

- **Advantages**: Direct access without external fragmentation. Finding logical block *i* costs one index lookup.
- **Disadvantages**: A whole index block is spent even on a 1-byte file. A single index block also caps the file size, so large files need one of these schemes:
  - **Linked scheme**: the last entry of an index block points to the next index block.
  - **Multilevel index**: a first-level index block points to second-level index blocks, which point to data. With 4 KiB blocks and 4-byte pointers, two levels address 1024 × 1024 = 1,048,576 blocks, a 4 GiB file.
  - **Combined scheme**: the Unix inode, described next.

### 5. The Unix Inode (Combined Scheme)

The inode holds a small array of direct pointers for small files plus single, double and triple indirect pointers for large ones. Silberschatz uses 12 direct pointers, which matches ext2/ext3; the original Unix V7 inode had 10. Always use the number given in the question.

```
            inode
   +----------------------+
   | mode, owner, size,   |
   | timestamps, links    |
   +----------------------+
   | direct 0             | -----------------------------------------> data
   | ...                  |
   | direct 11            | -----------------------------------------> data
   +----------------------+
   | single indirect      | ---> [ptr block] -------------------------> data
   +----------------------+
   | double indirect      | ---> [ptr block] ---> [ptr block] --------> data
   +----------------------+
   | triple indirect      | ---> [ptr] ---> [ptr] ---> [ptr] ---------> data
   +----------------------+
```

With block size B and pointer size p, one pointer block holds **n = B / p** pointers. Then:

```
Max file size = (D + n + n² + n³) × B
                 D = number of direct pointers
```

- Small files (the majority on most systems) are reached through direct pointers with no extra disk reads.
- Large files pay one extra read per indirection level, and the indirect blocks are usually cached.
- The formula is an upper bound from the pointers alone. Real file systems may cap files lower because of other on-disk fields; for example, ext2/ext3 with 4 KiB blocks limit a file to 2 TiB because the inode counts the file's blocks in a 32-bit field of 512-byte units.
- ext4 replaces this block map with an extent tree for new files, which describes large contiguous runs with far less metadata.

## 🆓 Free-Space Management

### 1. Bit Vector (Bitmap)

One bit per block. Silberschatz uses **1 = free, 0 = allocated**; ext2/3/4 use the opposite convention (1 = in use), so check which one a question uses.

```
Free blocks: 2, 3, 4, 5, 8, 9, 10, 11, 12, 13, 17, 18, 25, 26, 27

Block:  0         1         2
        0123456789012345678901234567
Bitmap: 0011110011111100011000000111   (1 = free)
```

- **Finding a free block**: scan for the first non-zero word, then the first 1-bit in it. Block number = (bits per word) × (number of all-zero words) + (offset of first 1-bit). Most CPUs have an instruction that finds the first set bit, which makes this fast.
- **Advantages**: Simple; easy to find runs of contiguous free blocks.
- **Disadvantage**: Fast only if the whole bitmap is in memory, and bitmaps grow with the disk (a 1 TiB disk with 4 KiB blocks needs a 32 MiB bitmap; see Problem 4).

### 2. Linked List (Free List)

The free blocks are chained together, each holding a pointer to the next free block. The OS caches a pointer to the first one.

- No space overhead beyond the free blocks themselves.
- Allocating one block is O(1), but walking the list requires one disk read per block, so finding contiguous runs is slow.
- FAT does not need a separate free list: its free entries already form the free-space map.

### 3. Grouping

The first free block stores the addresses of *n* free blocks. The first *n − 1* of those are free blocks; the last one is another block holding the next *n* addresses, and so on.

- The addresses of many free blocks can be found with a single disk read, unlike the one-block-at-a-time linked list.

### 4. Counting

Free space usually comes in runs, so store pairs of **(first free block, count)** instead of every address.

```
Same free blocks as above:  (2, 4)  (8, 6)  (17, 2)  (25, 3)
```

- Very compact when allocation is contiguous or extent-based.
- The pairs can be kept in a balanced tree instead of a list for fast lookup, insertion and merging (XFS, for example, keeps its free extents in B+ trees).

| Method | Space cost | Find one free block | Find contiguous free blocks | Notes |
|--------|-----------|---------------------|-----------------------------|-------|
| Bit vector | 1 bit per block | Fast if bitmap is cached | Easy | Used by ext2/3/4 and NTFS |
| Linked list | None extra | O(1) for the first | Slow (disk read per block) | Simple, rarely used alone |
| Grouping | Lives in free blocks | Many addresses per read | Moderate | Refinement of the linked list |
| Counting | One pair per run | Fast | Very easy | Pairs with extent-based allocation |

## ⚖️ Contiguous vs Linked vs Indexed Allocation

| Property | Contiguous | Linked | FAT | Indexed (inode) |
|----------|-----------|--------|-----|-----------------|
| Directory stores | Start, length | First (and last) block | First cluster | Index block / inode number |
| Sequential access | Excellent | Good | Good | Good |
| Direct access | Excellent: `start + i` | Poor: read *i* blocks | Good if FAT is cached | Good: 1 to 4 lookups |
| External fragmentation | Yes | No | No | No |
| File growth | Hard | Easy | Easy | Easy (up to max size) |
| Space overhead | Almost none | One pointer per block | One FAT entry per cluster | Index block(s) per file |
| Reliability | Good | One bad pointer loses the rest | FAT damage is serious (usually 2 copies kept) | Bad indirect block loses many blocks |
| Real-world use | CD-ROM (ISO 9660), extents | Rare in pure form | FAT32, exFAT on removable media | Unix UFS, ext2/ext3; ext4 uses extents |

## 🗄️ OS File Allocation vs DBMS File Organization

Databases also talk about "file organization", but they mean something different. The OS decides **which disk blocks** a file occupies; the DBMS decides **which records go in which page** of that file. A DBMS usually stores its tables in ordinary OS files and layers its own organization on top.

| DBMS organization | How records are placed | Good for | Bad for |
|-------------------|------------------------|----------|---------|
| **Heap (unordered)** | Wherever there is space, usually appended | Fast inserts, full scans | Lookups by key need a full scan |
| **Sorted (sequential)** | Ordered on a search key | Range queries, binary search | Inserts and deletes (need overflow pages or reorganization) |
| **Hashed** | Bucket chosen by hash of a key | Equality lookups, about one page read | Range queries, ordered output |

Indexes (B+ trees and others) are then built on top of these files. See the [DBMS guide](../DBMS/README.md), especially [Types of Indexes](../DBMS/types-of-indexes.md), for the database side.

## 🧮 Solved Problems

### Problem 1: Maximum File Size with an Inode (Triple Indirect)

**Given**: Block size 4 KiB, disk block address 4 bytes. The inode has 12 direct pointers, 1 single, 1 double and 1 triple indirect pointer. Find the maximum file size.

```
Pointers per block  n = 4096 / 4 = 1024

Direct:           12 × 4 KiB                 = 48 KiB
Single indirect:  1024 × 4 KiB               = 4 MiB
Double indirect:  1024² × 4 KiB = 1,048,576 × 4 KiB     = 4 GiB
Triple indirect:  1024³ × 4 KiB = 1,073,741,824 × 4 KiB = 4 TiB

Total blocks = 12 + 1,024 + 1,048,576 + 1,073,741,824 = 1,074,791,436
Max size     = 1,074,791,436 × 4,096 bytes = 4,402,345,721,856 bytes
             ≈ 4 TiB + 4 GiB + 4 MiB + 48 KiB  (≈ 4.004 TiB)
```

**Answer**: about **4 TiB**. The triple-indirect term dominates, so exam answers often round to 4 TiB.

### Problem 2: Maximum File Size (Smaller Blocks, Double Indirect Only)

**Given**: Block size 512 bytes, block address 4 bytes, 8 direct pointers, 1 single indirect and 1 double indirect pointer.

```
n = 512 / 4 = 128 pointers per block

Direct:           8           =      8 blocks
Single indirect:  128         =    128 blocks
Double indirect:  128 × 128   = 16,384 blocks
                                --------------
Total                           16,520 blocks

Max size = 16,520 × 512 = 8,458,240 bytes = 8,260 KiB ≈ 8.07 MiB
```

**Answer**: **8,458,240 bytes** (about 8.07 MiB).

### Problem 3: Disk Reads to Reach a Given Byte

**Given**: The inode from Problem 1 (4 KiB blocks, 1024 pointers per block, 12 direct). The inode is already in memory; nothing else is cached. How many disk reads are needed to read the byte at offset (a) 50,000 and (b) 5 MiB (5,242,880)?

```
Logical block ranges:
  Direct:          blocks 0 .. 11
  Single indirect: blocks 12 .. 12 + 1023         = 12 .. 1,035
  Double indirect: blocks 1,036 .. 1,036 + 1024² - 1 = 1,036 .. 1,049,611

(a) 50,000 / 4,096 = 12.2  -> logical block 12 -> first single-indirect entry
    Reads: single-indirect block + data block          = 2 disk reads

(b) 5,242,880 / 4,096 = 1,280 -> logical block 1,280 -> double-indirect range
    Position inside double range: 1,280 - 1,036 = 244
      -> entry 244 / 1024 = 0 of the double-indirect block
      -> entry 244 mod 1024 = 244 of that single-indirect block
    Reads: double-indirect block + single-indirect block + data block = 3 disk reads
```

**Answer**: (a) **2** reads, (b) **3** reads. Add 1 to each if the inode itself must be read from disk.

### Problem 4: Bitmap Size

**Given**: A 1 TiB disk with 4 KiB blocks. How large is the free-space bitmap?

```
Blocks = 2^40 / 2^12 = 2^28 = 268,435,456 blocks
Bitmap = 2^28 bits = 2^28 / 8 bytes = 2^25 bytes = 32 MiB
```

**Answer**: **32 MiB**. That is 0.003% of the disk, but still too large to keep entirely in memory on a small embedded system.

### Problem 5: FAT Size vs Bitmap Size

**Given**: A 32 GiB volume with 4 KiB clusters, FAT32 with 4-byte entries. Compare the FAT with a bitmap for the same volume.

```
Clusters = 32 GiB / 4 KiB = 2^35 / 2^12 = 2^23 = 8,388,608
FAT      = 2^23 entries × 4 bytes = 2^25 bytes = 32 MiB
Bitmap   = 2^23 bits / 8           = 2^20 bytes = 1 MiB
```

**Answer**: The FAT is **32 MiB**, the bitmap **1 MiB**. The FAT is 32 times larger because it stores a 32-bit next pointer per cluster, not just a free/used bit; in exchange it also records every file's block chain.

## 🎯 Interview Questions & Answers

### Q1: What is the difference between a file access method and a file allocation method?
**Answer:** An access method is how a program reads and writes a file (sequential, direct or indexed), while an allocation method is how the file system places the file's blocks on disk (contiguous, linked or indexed). The first is an interface; the second is an on-disk layout. They interact: a program can ask for direct access to block 5,000 of any file, but under linked allocation the file system must follow 5,000 pointers to find it, while contiguous or indexed allocation finds it with arithmetic or one lookup.

### Q2: Compare contiguous, linked and indexed allocation.
**Answer:** Contiguous allocation gives the fastest access but suffers external fragmentation and makes files hard to grow; linked allocation removes fragmentation but supports only sequential access efficiently; indexed allocation supports both direct access and growth at the cost of index-block overhead. Contiguous finds block *i* at `start + i`. Linked must follow *i* pointers, each a disk read, and one broken pointer loses the rest of the file. Indexed keeps all pointers in one place, so block *i* needs one lookup, but a tiny file still uses a whole index block. Unix inodes and FAT are the practical fixes for indexed and linked allocation respectively.

### Q3: Why does linked allocation not support direct access well, and how does FAT fix it?
**Answer:** Linked allocation stores each next pointer inside the data block, so reaching logical block *i* means reading the *i* blocks before it from disk. FAT moves all the next pointers into one table at the start of the volume. The table is small enough to cache in memory, so the chain can be followed with memory lookups and only the target data block is read from disk. The same table marks free clusters with 0, so it also serves as the free-space map.

### Q4: A file system uses 1 KiB blocks and 4-byte block addresses. The inode has 10 direct pointers and one single, one double and one triple indirect pointer. What is the maximum file size?
**Answer:** About 16 GiB. Steps:

```
n = 1024 / 4 = 256 pointers per block
Blocks = 10 + 256 + 256² + 256³ = 10 + 256 + 65,536 + 16,777,216 = 16,843,018
Size   = 16,843,018 × 1 KiB = 16,843,018 KiB ≈ 16.06 GiB
```

The triple-indirect term (256³ KiB = 16 GiB) dominates.

### Q5: Does indexed allocation eliminate fragmentation?
**Answer:** No; it eliminates external fragmentation but not internal fragmentation. Any free block can be used, so there are no unusable holes between files. But the last data block of every file is usually partly empty, and the index block itself is mostly empty for small files: a 100-byte file still uses one data block and one index block. Unix inodes reduce the index-block waste by keeping direct pointers inside the inode, so small files need no separate index block.

### Q6: Compare a bit vector and a linked free list for free-space management.
**Answer:** A bit vector uses one bit per block and makes it easy to find free blocks and contiguous runs, while a linked free list uses no extra space but must read a block from disk for every step along the list. The bitmap is fast only when it is cached in memory, and it grows with the disk (32 MiB for 1 TiB at 4 KiB blocks). The free list gives O(1) allocation of a single block but cannot find contiguous runs without a long traversal. Grouping and counting are refinements that make the list approach faster and more compact.

### Q7: When you delete a file, is its data erased from the disk?
**Answer:** Usually not; deleting a file only removes its directory entry and marks its blocks as free in the free-space structure. The old data stays on disk until the blocks are reused, which is why file-recovery tools work and why secure deletion requires overwriting. On SSDs the situation differs: the OS sends a TRIM (discard) command, and the drive may erase those cells later during garbage collection, so recovery is often impossible, but overwriting a file in place does not guarantee the old cells are erased either.

### Q8: Why does the Unix inode use direct pointers for the first blocks instead of a pure multilevel index?
**Answer:** Because most files are small, and direct pointers let the file system reach their blocks with no extra disk reads. A pure multilevel index would cost one or more index-block reads for every file, however small. The combined scheme gives small files direct access and still lets large files grow to terabytes through single, double and triple indirect blocks, where the extra indirection cost is small compared with the size of the transfer.

---
[← Back to Main Guide](./README.md) | [← Previous: Fragmentation](./fragmentation.md) | [Next: Directory Structures →](./directory-structures.md)

**Related Topics:**

- [Directory Structures](./directory-structures.md) - How directory entries point to the FCBs and inodes described here
- [Disk Scheduling Algorithms](./disk-scheduling.md) - Why contiguous layout reduces seek time
- [Fragmentation](./fragmentation.md) - External and internal fragmentation, which contiguous and indexed allocation trade between
- [RAID Levels](./raid-levels.md) - How blocks are spread across several disks below the file system
- [Types of Indexes](../DBMS/types-of-indexes.md) - Database indexes built on top of DBMS file organization
