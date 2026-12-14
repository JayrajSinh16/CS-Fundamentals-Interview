# I/O Techniques

I/O techniques are the ways data moves between a device and main memory: the CPU can copy every word itself while it waits (programmed I/O), copy every word when the device interrupts (interrupt-driven I/O), or hand the whole transfer to a DMA controller or I/O processor. Interviewers ask about them because the choice decides how much CPU time I/O costs, and the overhead numericals (polling, interrupt, DMA cycle stealing) are common in GATE-style exams.

## 🎯 Core Concepts

### The Pieces Involved

- **Device controller (I/O module)**: The hardware that sits between the device and the system bus. It has a small set of **registers** the CPU can read and write.
- **Device registers**:
  - **Status**: is the device busy, ready, or in error?
  - **Control (command)**: what the device should do next.
  - **Data-in / data-out**: the data being transferred.
- **Device driver**: The OS code that knows a particular controller's registers and hides them behind a common interface.
- **Port**: The address (in memory space or I/O space) at which a register is reached.

### Two Independent Questions

```
1. How does the CPU REACH the device registers?
      memory-mapped I/O   vs   isolated (port-mapped) I/O

2. Who MOVES the data, and how does the CPU learn the device is ready?
      programmed I/O (polling)  ->  interrupt-driven I/O  ->  DMA  ->  I/O channel / processor
      (CPU does everything)                                           (CPU does almost nothing)
```

Every combination is possible: an x86 machine can poll a port-mapped device, and an ARM machine can do DMA to a memory-mapped one.

## 🔁 Programmed I/O (Polling)

The CPU issues a command and then repeatedly reads the status register until the device is ready, transferring each word itself.

```
CPU                                   Device controller
 |-- write command ---------------------->|
 |-- read status: busy? ----------------->|
 |<------------------------- yes, busy ---|
 |-- read status: busy? ----------------->|     (busy-wait loop:
 |<------------------------- yes, busy ---|      the CPU does no
 |-- read status: busy? ----------------->|      useful work)
 |<------------------------------ ready --|
 |-- read data register ----------------->|
 |<----------------------------- 1 word --|
 |-- store word in memory                 |
   repeat for every word
```

A C version for a memory-mapped serial port (UART). It compiles with any C11 compiler; on real hardware `uart` would point at the register address given in the board's datasheet.

```c
#include <stdint.h>

#define UART_TX_READY 0x1u

typedef struct {
    volatile uint32_t status;   /* bit 0 = 1 when the transmitter can take a byte */
    volatile uint32_t data;     /* writing a byte here sends it                    */
} uart_regs;

/* Programmed I/O: busy-wait until the device is ready, then write one byte. */
void uart_putc(uart_regs *uart, char c)
{
    while ((uart->status & UART_TX_READY) == 0)
        ;                       /* polling loop: the CPU does no useful work here */
    uart->data = (uint32_t)(unsigned char)c;
}

void uart_puts(uart_regs *uart, const char *s)
{
    while (*s)
        uart_putc(uart, *s++);
}
```

`volatile` matters: without it the compiler may read `status` once, keep it in a register and spin forever, or drop "redundant" writes to `data`.

- **Advantages**: Simplest hardware and software. Lowest latency when the device is very fast, because there is no interrupt entry and exit.
- **Disadvantages**: Wastes CPU cycles while waiting. If the CPU goes off to do something else, data from a fast device can be lost.
- **Still used**: during early boot, in simple microcontrollers, and deliberately in high-performance I/O (see Q6).

## ⚡ Interrupt-Driven I/O

The CPU issues a command and goes back to other work. When the device is ready it raises an **interrupt**; the CPU saves its state, runs the driver's interrupt handler, which transfers the word, then resumes.

```
CPU:     [issue cmd][ run other process .............. ][ISR: move 1 word][ other work ...
Device:             [ device works on the request ......]^
                                                  interrupt raised
```

- **Advantages**: No busy waiting. The CPU overlaps computation with device activity.
- **Disadvantages**: Every interrupt costs a context save, handler dispatch and restore. If the device interrupts **once per word**, a fast device can generate so many interrupts that the CPU spends most of its time handling them.
- Interrupt-driven I/O is the right choice for slow, unpredictable devices such as keyboards, mice and serial lines.

Interrupt mechanics (vectors, priorities, masking, nested interrupts) are covered on the [Interrupts](./interrupts.md) page.

## 🚚 Direct Memory Access (DMA)

With DMA, the CPU programs a **DMA controller** with the memory address, the byte count and the direction, and the controller moves the whole block between device and memory on its own. The CPU is interrupted **once, at the end** of the block, instead of once per word.

### How a DMA Transfer Works

```
           +-------+          system bus           +---------------+
           |  CPU  |===============================|  Main memory  |
           +-------+              ||               +---------------+
               |  1. program      ||  4. DMA moves words directly
               |     address,     ||     device <-> memory
               |     count, dir   ||
               v                  ||
        +----------------+   +---------------------+
        | DMA controller |---| Device controller   |
        | addr  register |   | (disk, NIC, ...)    |
        | count register |   +---------------------+
        +----------------+
               |
               +--> 5. interrupt CPU when count reaches 0
```

1. The driver allocates a buffer and writes its address, the byte count and the direction into the DMA controller's registers.
2. The driver tells the device controller to start.
3. The DMA controller requests the bus (on Intel 8085/8086 systems with the 8237 controller, through the CPU's HOLD and HLDA pins).
4. For each word, the device signals **DMA request**, the controller places the address on the bus and moves the word, then increments the address and decrements the count.
5. When the count reaches 0, the DMA controller raises one interrupt.

### DMA Transfer Modes

| Mode | How the bus is shared | CPU impact | Transfer speed |
|------|-----------------------|------------|----------------|
| **Burst (block) mode** | DMA keeps the bus until the whole block is moved | CPU blocked from the bus for the entire block | Fastest |
| **Cycle stealing** | DMA takes the bus for one word at a time, then gives it back | CPU delayed by one bus cycle per word, spread over time | Medium |
| **Transparent (hidden) mode** | DMA uses the bus only in cycles when the CPU is not using it | No slowdown for the CPU | Slowest; needs logic to detect free bus cycles |

```
Burst:          CPU  [====]                                  [========]
                DMA        [ w1 w2 w3 w4 w5 w6 w7 w8 ... wn ]

Cycle stealing: CPU  [===]  [===]  [===]  [===]  [===]  [===]
                DMA      w1     w2     w3     w4     w5     w6

Transparent:    CPU  [=decode=][=execute=][=decode=][=execute=]
                DMA          w1                  w2      (only in cycles the CPU leaves the bus idle)
```

"Blocked" means the CPU cannot use the **bus**. It can keep executing as long as its caches supply the instructions and data it needs.

### Practical Details

- **First-party vs third-party DMA**: early PCs used a central DMA controller (the 8237). Modern PCIe devices are **bus masters** with their own DMA engines; NICs and NVMe SSDs read and write rings of descriptors in main memory.
- **Scatter-gather**: one DMA operation can move data to or from many non-contiguous memory buffers, described by a list, which avoids copying into one contiguous buffer.
- **Cache coherence**: DMA writes memory behind the CPU cache's back. Either the hardware snoops the bus and keeps caches coherent (as on x86), or the driver must flush the cache before a device reads a buffer and invalidate it before the CPU reads data the device wrote (common on embedded ARM). The Linux DMA mapping API hides this difference from drivers.
- **IOMMU**: translates device addresses and limits which memory a device may access (Intel VT-d, AMD-Vi), protecting the system from a faulty or malicious device.

## 🧠 I/O Channels and I/O Processors

An I/O channel is a small processor dedicated to I/O. The CPU builds a **channel program** (a list of I/O commands) in memory and starts the channel; the channel fetches and executes those commands itself, controlling several devices and interrupting the CPU only when the whole program completes.

- Introduced on IBM mainframes (System/360), where channel programs are lists of **Channel Command Words (CCWs)**.
- **Selector channel**: serves one high-speed device at a time (for example, a disk).
- **Multiplexer channel**: interleaves many devices. A byte multiplexer interleaves slow devices a byte at a time; a block multiplexer interleaves blocks from faster devices.
- An **I/O processor (IOP)** goes one step further with its own local memory, so it can run more complex I/O control (buffering, error recovery, code conversion) with almost no CPU involvement.

Stallings describes the evolution as: CPU controls the device directly → controller with programmed I/O → interrupts → DMA → I/O channel that executes its own I/O instructions → I/O processor with local memory. Each step takes more work away from the CPU.

| | DMA controller | I/O channel / I/O processor |
|-|----------------|-----------------------------|
| Programmed with | Address, count, direction for one block | A program of many I/O commands |
| Instruction fetch | None | Fetches and executes channel commands |
| Devices handled | Usually one transfer per channel at a time | Several devices, possibly interleaved |
| CPU involvement | Set up each block, handle one interrupt per block | Set up a whole program, one interrupt at the end |
| Typical systems | PCs, microcontrollers, every PCIe device | Mainframes |

## 🗺️ Memory-Mapped vs Isolated (Port-Mapped) I/O

### Memory-Mapped I/O

Device registers occupy addresses in the **same physical address space as memory**. Ordinary load and store instructions access them; the address decoder routes those addresses to the device instead of RAM.

```
Physical address space (illustrative)
+---------------------------+ high
|  device registers (MMIO)  |  <- UART, timers, PCIe BARs
+---------------------------+
|                           |
|         RAM               |
|                           |
+---------------------------+ 0
```

- ARM and RISC-V have no separate I/O instructions, so all their devices are memory-mapped.
- x86 also uses MMIO heavily: PCIe devices expose their registers through Base Address Registers (BARs) mapped into memory space.
- MMIO pages must be **uncacheable**, or a read could return a stale cached copy of a status register.

### Isolated (Port-Mapped) I/O

Devices have a **separate I/O address space**, reached only by special instructions. On x86 it holds 65,536 8-bit ports (0x0000 to 0xFFFF), accessed with `IN` and `OUT`. Legacy PC devices still live there, such as the first serial port (COM1) at port 0x3F8: with `DX` = 0x3F8 and `AL` = `'A'`, the instruction `out dx, al` sends the character A.

On Linux, `/proc/ioports` lists port ranges in use and `/proc/iomem` lists memory-mapped regions.

### ⚖️ Comparison

| Aspect | Memory-mapped I/O | Isolated (port-mapped) I/O |
|--------|-------------------|----------------------------|
| Address space | Shared with memory | Separate I/O space |
| Instructions | Any load/store (`MOV`, `LDR`, `STR`) | Special ones (`IN`, `OUT` on x86) |
| Addressing modes | All memory addressing modes and registers | Limited (x86: port in `DX` or an 8-bit constant; data in `AL`/`AX`/`EAX`) |
| Uses memory addresses | Yes, devices take part of the address space | No |
| Hardware signal | Same as memory; decoder selects device | Extra control signal says "I/O, not memory" (`IO/M` on the 8085) |
| Protection | Page tables (can map a device into a user process) | x86 I/O privilege level and I/O permission bitmap |
| Caching | Must be marked uncacheable | Never cached |
| Examples | ARM, RISC-V, PCIe BARs on every platform | x86 legacy devices |

## ⚖️ Programmed vs Interrupt-Driven vs DMA

| Property | Programmed I/O | Interrupt-driven I/O | DMA |
|----------|----------------|----------------------|-----|
| Who moves data | CPU | CPU (in the interrupt handler) | DMA controller |
| How CPU learns device is ready | Polls status register | Interrupt per word or small unit | One interrupt per block |
| CPU busy waiting | Yes | No | No |
| CPU cost per word | Entire wait time | One interrupt (save, handle, restore) | Nearly zero (one bus cycle if cycle stealing) |
| Extra hardware | None | Interrupt controller | DMA controller or bus-master device |
| Best for | Very simple systems, very fast devices | Slow, sporadic devices (keyboard, mouse) | Bulk transfers (disk, network, audio, GPU) |

## 🧮 Solved Problems

Units: in these problems KB and MB are decimal (10³ and 10⁶ bytes), as device data rates usually are; Problem 6 uses binary KiB for memory sizes.

### Problem 1: Polling Overhead

**Given**: A 1 GHz CPU; one poll (including the transfer, when there is data) costs 400 cycles. Find the fraction of CPU time spent polling (a) a mouse polled 30 times per second, (b) a disk that transfers 16-byte units at 8 MB/s and must be polled once per unit so no data is lost.

```
(a) Mouse: 30 × 400 = 12,000 cycles/s
           12,000 / 10^9 = 0.0012 % of the CPU

(b) Disk:  polls/s = 8,000,000 / 16 = 500,000
           cycles  = 500,000 × 400 = 200,000,000 cycles/s
           200,000,000 / 10^9 = 20 % of the CPU
```

**Answer**: (a) **0.0012%** (negligible), (b) **20%** (too expensive). Polling is fine for slow devices and wasteful for fast ones.

### Problem 2: Interrupt-Driven I/O for the Same Disk

**Given**: The same disk, but now it interrupts once per 16-byte unit, and each interrupt costs 500 cycles. Find the overhead (a) while the disk is transferring and (b) averaged over time if the disk is transferring only 10% of the time.

```
(a) 500,000 interrupts/s × 500 cycles = 250,000,000 cycles/s = 25 % of the CPU
(b) 10 % × 25 %                                             = 2.5 % of the CPU
```

**Answer**: (a) **25%**, (b) **2.5%**. While the disk is busy, interrupts are *more* expensive than polling (25% vs 20%), because each interrupt costs more than a poll. Interrupts win only because they cost nothing when the device is idle, while a polling loop that cannot know when data will arrive has to keep polling at the full rate.

### Problem 3: DMA Overhead for the Same Disk

**Given**: The same disk with DMA: 16 KB blocks, 1,000 cycles to set up each transfer and 500 cycles to handle the completion interrupt. Find the overhead with the disk transferring continuously.

```
Time per block   = 16,000 bytes / 8,000,000 bytes/s = 2 ms
Blocks per sec   = 1 / 0.002 = 500
CPU cycles/s     = 500 × (1,000 + 500) = 750,000
Fraction of CPU  = 750,000 / 10^9 = 0.075 %
```

**Answer**: **0.075%**, compared with 20% for polling and 25% for per-unit interrupts. This ignores the bus cycles DMA takes from the CPU (Problem 5).

### Problem 4: Gain of Interrupt-Driven over Programmed I/O

**Given**: A device delivers data byte by byte at 20 KB/s. Interrupt overhead is 5 µs per byte; the time to move a byte between the device register and memory is negligible. How many times better is interrupt mode than programmed (busy-wait) mode?

```
Time between bytes = 1 / 20,000 s = 50 µs
Programmed I/O:  CPU busy-waits the whole 50 µs for each byte
Interrupt mode:  CPU spends only 5 µs per byte
Gain = 50 / 5 = 10
```

**Answer**: **10 times**. The general form is gain = (time per byte) ÷ (interrupt overhead per byte).

### Problem 5: Cycle Stealing vs Burst Mode

**Given**: A device produces data at 4 MB/s in 4-byte words. Moving one word over the bus takes 50 ns. Find the percentage of time the CPU is blocked from the bus (a) with cycle stealing, (b) with burst mode, if the device fills a 1,000-word buffer and then DMA transfers it, and the device cannot prepare data during the transfer.

```
Time to prepare one word  X = 4 bytes / 4,000,000 bytes/s = 1 µs
Time to transfer one word Y = 50 ns

(a) Cycle stealing: one stolen cycle per word
    blocked = Y / X = 50 ns / 1,000 ns = 5 %

(b) Burst mode: prepare 1,000 words, then transfer them in one burst
    prepare  = 1,000 × 1 µs  = 1,000 µs
    transfer = 1,000 × 50 ns =    50 µs
    blocked  = 50 / (1,000 + 50) = 4.76 %
```

**Answer**: (a) **5%**, (b) **4.76%**. The totals are similar; the difference is that burst mode blocks the CPU for 50 µs at a stretch, while cycle stealing delays it for at most 50 ns at a time. Exam keys commonly use **Y / X** for cycle stealing and **Y / (X + Y)** for burst mode; state the assumption about whether preparation and transfer overlap.

### Problem 6: DMA Count Register Size

**Given**: A DMA controller's count register is 16 bits, memory is byte-addressable, and a 10,000 KiB file must be read from disk into memory. What is the minimum number of times the DMA controller must acquire the bus (one acquisition per block, burst mode)?

```
Largest transfer per programming = 2^16 bytes = 65,536 bytes = 64 KiB
Transfers needed = ⌈10,000 KiB / 64 KiB⌉ = ⌈156.25⌉ = 157
```

**Answer**: **157**. The last transfer moves only 0.25 × 64 KiB = 16 KiB.

## 🎯 Interview Questions & Answers

### Q1: What is the difference between programmed I/O, interrupt-driven I/O and DMA?
**Answer:** They differ in who moves the data and how the CPU learns that the device is ready. In programmed I/O the CPU polls the status register and copies every word itself, wasting cycles while it waits. In interrupt-driven I/O the CPU does other work and the device interrupts when ready, but the CPU still copies each word in the handler. With DMA, a controller copies a whole block directly between device and memory and interrupts the CPU once at the end, so the CPU only sets up the transfer and handles one completion.

### Q2: Why is DMA needed if interrupt-driven I/O already avoids busy waiting?
**Answer:** Because interrupt-driven I/O still costs one interrupt per word or small unit, and for fast devices that overhead becomes huge. A disk moving 16-byte units at 8 MB/s raises 500,000 interrupts per second; at 500 cycles each that is 25% of a 1 GHz CPU. With DMA and 16 KB blocks the same disk needs 500 setups and interrupts per second, about 0.075% of the CPU. DMA turns per-word CPU work into per-block CPU work.

### Q3: Is the CPU completely free during a DMA transfer?
**Answer:** No; the CPU still sets up each transfer, handles the completion interrupt, and competes with the DMA controller for the bus. In burst mode it cannot use the bus at all until the block is done; in cycle-stealing mode it loses one bus cycle per word. It can keep running only while its caches supply what it needs. Software may also have to keep caches coherent with memory that the device changed. Only transparent mode avoids slowing the CPU, at the cost of a slower transfer.

### Q4: Compare burst mode, cycle stealing and transparent DMA.
**Answer:** Burst mode transfers the whole block while holding the bus, cycle stealing takes the bus one word at a time, and transparent mode uses only the bus cycles the CPU leaves idle. Burst mode is fastest but stalls the CPU's memory access for the whole block, which is acceptable for disks and bad for latency-sensitive systems. Cycle stealing spreads the cost as small delays, so the CPU stays responsive. Transparent mode never slows the CPU but is the slowest and needs extra logic to know when the bus is free.

### Q5: What is the difference between memory-mapped I/O and isolated I/O, and why must MMIO pointers be `volatile` in C?
**Answer:** Memory-mapped I/O puts device registers in the memory address space and uses ordinary loads and stores, while isolated I/O gives devices a separate address space reached with special instructions such as x86 `IN` and `OUT`. MMIO allows any instruction and addressing mode to touch a device but uses up memory addresses; port I/O saves address space but is limited to a few instructions. `volatile` is required because a device register can change, or have side effects, without the program writing it: without `volatile`, the compiler may cache a status read in a register and loop forever, or remove writes it thinks are redundant.

### Q6: Are interrupts always better than polling?
**Answer:** No; polling is better when the device is fast and nearly always has data ready, because a poll costs less than an interrupt. Interrupts win when events are rare or unpredictable, since they cost nothing while the device is idle. At high load the balance flips, which is why Linux network drivers use NAPI: they take an interrupt, disable further interrupts, and poll the NIC while packets keep arriving. Very fast storage stacks also offer polled completion (for example, polled NVMe I/O through io_uring), because a microsecond-scale interrupt is a large fraction of a microsecond-scale I/O.

### Q7: A 1 GHz CPU polls a device that transfers 16-byte units at 4 MB/s, and each poll costs 400 cycles. What fraction of CPU time does polling take, and what would DMA change?
**Answer:** Polling takes 10% of the CPU:

```
Polls/s = 4,000,000 / 16 = 250,000
Cycles  = 250,000 × 400  = 100,000,000 per second
Share   = 10^8 / 10^9    = 10 %
```

With DMA, the CPU pays only per block. For 16 KB blocks there are 4,000,000 / 16,000 = 250 blocks per second; at 1,500 cycles of setup and completion each, that is 375,000 cycles per second, or 0.0375% of the CPU.

### Q8: What is an I/O channel, and how does it differ from a DMA controller?
**Answer:** An I/O channel is a dedicated I/O processor that fetches and executes a program of I/O commands from memory, while a DMA controller only moves one block of data with a given address, count and direction. With a channel, the CPU writes a channel program (on IBM mainframes, a list of Channel Command Words), starts it, and is interrupted only when the whole sequence finishes, possibly after many devices and transfers. With DMA, the CPU must program each block transfer itself. Channels take the evolution of I/O one step further: from per-word CPU work (polling, interrupts) to per-block (DMA) to per-program (channels).

---
[← Back to Main Guide](./README.md) | [← Previous: Interrupts](./interrupts.md) | [Next: RAID Levels →](./raid-levels.md)

**Related Topics:**

- [Interrupts](./interrupts.md) - Interrupt handling, vectors and priorities used by interrupt-driven I/O and DMA completion
- [Disk Scheduling Algorithms](./disk-scheduling.md) - Ordering the disk requests that DMA then carries out
- [Cache Memory](./cache-memory.md) - Why DMA can leave stale data in CPU caches
- [Memory Types](./memory-types.md) - The RAM and ROM regions that share the address space with memory-mapped devices
- [RAID Levels](./raid-levels.md) - Storage built from many disks behind one controller
