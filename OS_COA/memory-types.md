# Memory Types (RAM & ROM)

A computer uses several memory technologies, each trading speed against density, cost per bit and whether data survives power loss. SRAM builds caches, DRAM builds main memory, and the ROM family (today mostly flash) holds firmware and files. Interviews ask why SRAM and DRAM are used where they are and why DRAM needs refreshing; GATE adds chip organization numericals on address lines, chip counts and decoders.

## 🎯 Core Concepts

- **Volatile memory** loses its contents when power is removed (SRAM, DRAM).
- **Non-volatile memory** keeps its contents without power (ROM, flash, magnetic disk).
- **RAM (random-access memory)**: read/write memory in which any location can be reached in the same time, regardless of its position. The name is historical: ROM is random-access too. The contrast is with *sequential access* (tape) and *direct access* (disk, where time depends on head position).
- **ROM (read-only memory)**: memory that is written once or rarely, and read in normal operation.
- **Access time**: time from presenting an address to the data being available.
- **Cycle time**: minimum time between the starts of two successive accesses. For DRAM it is longer than the access time, because the row must be restored and the bit lines precharged.
- **N × M organization**: N addressable words of M bits each. A 1K × 8 chip holds 1024 bytes.

## 🏔️ The Memory Hierarchy

```
          faster, smaller, more expensive per bit
                          ^
   Registers              |   flip-flops / register file in the core
   L1, L2, L3 caches      |   SRAM
   Main memory            |   DRAM (DDR4, DDR5, LPDDR)
   ---------------------- | ------------------ volatile above, non-volatile below
   Solid-state drive      |   NAND flash
   Hard disk              |   magnetic platters
   Tape                   |   magnetic tape (archival)
                          v
          slower, larger, cheaper per bit
```

| Level | Technology | Typical access time (order of magnitude) | Volatile? |
|---|---|---|---|
| Registers | Flip-flops, register file | Under 1 ns | Yes |
| Caches | SRAM | About 1 ns (L1) to tens of ns (L3) | Yes |
| Main memory | DRAM | 50–100 ns | Yes |
| SSD | NAND flash | Tens of microseconds | No |
| Hard disk | Magnetic | Milliseconds | No |
| Tape | Magnetic | Seconds or more to position | No |

The hierarchy works because of locality: most accesses hit the small, fast levels. See [Cache Performance](./cache-performance.md) for the numbers.

## ⚡ SRAM vs DRAM

### The cells

```
 SRAM cell: 6 transistors (6T)

            WL                                   WL
            |                                    |
 BL -------[T5]------ Q ---[ INV1 > ]--- Q' ----[T6]------- BL'
                      |                  |
                      +----[ < INV2 ]----+

 Two cross-coupled inverters (4 transistors) form a latch that holds Q.
 T5 and T6 connect the latch to the bit lines when the word line WL is on.


 DRAM cell: 1 transistor + 1 capacitor (1T1C)

            WL
            |
 BL -------[T]------+
                    |
                  ===== C     the bit is the charge on C
                    |
                   GND
```

**SRAM** stores a bit in a bistable latch. As long as power is on, the latch holds its value, so no refresh is needed and reads do not disturb the data.

**DRAM** stores a bit as charge on a tiny capacitor. The charge leaks away through the transistor, so every cell must be refreshed periodically. A read is destructive: when the word line opens the transistor, the capacitor shares its charge with the precharged bit line, and a sense amplifier detects the small voltage change. That drains the cell, so the sense amplifier writes the value back as part of every read.

### How a DRAM chip is accessed

```
              row address (RAS)              column address (CAS)
                     |                               |
                     v                               v
             +---------------+   +-----------------------------+
             |  row decoder  |-->|  cell array (rows x columns) |
             +---------------+   +-----------------------------+
                                 |  sense amplifiers           |
                                 |  (row buffer)               |--> column mux --> data
                                 +-----------------------------+
```

1. **Activate (RAS)**: the row address opens one row, and the whole row is copied into the sense amplifiers (the row buffer).
2. **Read or write (CAS)**: the column address selects bits from the row buffer.
3. **Precharge**: the row is closed and the bit lines are reset for the next activation.

Row and column addresses share the same address pins, sent one after the other with the RAS and CAS signals. This **address multiplexing** halves the number of address pins. An access to the row already open in the row buffer (a row hit) skips steps 1 and 3 and is much faster. DRAM module timings such as "CL-tRCD-tRP" give the CAS latency, the row-to-column delay and the precharge time in clock cycles.

### Comparison

| Property | SRAM | DRAM |
|---|---|---|
| Cell | 6 transistors (cross-coupled inverters) | 1 transistor + 1 capacitor |
| Bit stored as | State of a latch | Charge on a capacitor |
| Refresh | Not needed | Needed (DDR3/DDR4: every row within 64 ms at normal temperature) |
| Read | Non-destructive | Destructive; the sense amplifier restores the row |
| Speed | Faster | Slower (activate, CAS latency, precharge) |
| Density | Low (about six transistors per bit) | High |
| Cost per bit | High | Low |
| Power | No refresh power, but every cell leaks | Refresh power even when idle |
| Address pins | Full address at once | Row and column multiplexed (RAS/CAS) |
| Manufacturing | Same logic process as the CPU, so it sits on the processor die | A specialized DRAM process; separate chips |
| Used for | Caches, TLBs, register files, on-chip buffers | Main memory, graphics memory (GDDR, HBM) |

## 🔄 DRAM Refresh

Refreshing a row means activating it: the row is read into the sense amplifiers and written back at full charge. The memory controller (or the chip itself) must refresh every row within the retention window. For DDR3 and DDR4 the JEDEC window is 64 ms at normal operating temperature, covered by 8192 refresh commands, one about every 7.8 µs. At high temperature the cells leak faster and the refresh rate doubles.

| Method | How it works | Effect |
|---|---|---|
| **Burst refresh** | All rows refreshed one after another, then none until the next period | Memory unavailable for one long stretch |
| **Distributed refresh** | One row (or group) refreshed at regular intervals spread over the period | Short, regular pauses; the usual choice |
| **RAS-only refresh** | Controller supplies the row address and pulses RAS | Controller must keep a row counter |
| **CAS-before-RAS / auto-refresh** | Chip uses an internal row counter; SDRAM issues a REF command | Controller only schedules the refreshes |
| **Self-refresh** | Chip refreshes itself with an internal timer while the rest of the system sleeps | Used in low-power standby (suspend to RAM) |

Refresh overhead grows with chip capacity (more rows) and temperature. During a refresh the bank cannot serve requests, which is one reason DRAM latency varies.

### SDRAM and the DDR generations

Early DRAM was *asynchronous*: it responded to control signals with no clock. **SDRAM (synchronous DRAM)** runs from the memory bus clock, accepts pipelined commands and has several internal banks that can work in parallel. **DDR (double data rate) SDRAM** transfers data on both the rising and falling clock edges. Each generation raises the data rate mainly through a wider internal *prefetch* (more bits read from the array per access, sent out over several transfers) and lowers the supply voltage.

| Generation | Data transfers per I/O clock | Prefetch | Supply voltage | Notable change |
|---|---|---|---|---|
| SDR SDRAM | 1 | 1n | 3.3 V | Synchronous interface, multiple banks |
| DDR | 2 | 2n | 2.5 V | Transfers on both clock edges |
| DDR2 | 2 | 4n | 1.8 V | On-die termination |
| DDR3 | 2 | 8n | 1.5 V (1.35 V for DDR3L) | Fly-by command/address routing |
| DDR4 | 2 | 8n | 1.2 V | Bank groups |
| DDR5 | 2 | 16n | 1.1 V | Two independent 32-bit subchannels per module, on-module power management, on-die ECC |

Speeds are quoted in transfers per second: DDR4-3200 means 3200 MT/s on an I/O clock of 1600 MHz. Peak bandwidth = transfer rate × bus width. Variants include **LPDDR** (low power, for phones and laptops), **GDDR** (graphics cards) and **HBM** (stacks of DRAM dies with a very wide interface, placed next to GPUs and accelerators).

## 💾 The ROM Family

| Type | How it is written | How it is erased | Erase unit | Typical use |
|---|---|---|---|---|
| **Mask ROM** | By the manufacturer, through the photomask | Cannot be erased | — | High-volume fixed code and tables |
| **PROM (OTP)** | Once by the user, by blowing fuses (or antifuses) | Cannot be erased | — | Small-volume fixed code, one-time-programmable microcontrollers |
| **EPROM** | Electrically, in a programmer | Ultraviolet light through a quartz window, taking minutes | Whole chip | Firmware development (now historic) |
| **EEPROM** | Electrically, in the circuit | Electrically | Byte | Small configuration and calibration data |
| **Flash** | Electrically, in the circuit | Electrically | Block | Firmware (NOR), SSDs and memory cards (NAND) |

EPROM, EEPROM and flash all store a bit as charge trapped on a floating gate (modern 3D NAND mostly uses a charge-trap layer instead), which shifts the transistor's threshold voltage. EEPROM adds circuitry to erase single bytes, which costs area. Flash erases a whole block at once, which makes the cells smaller and the chips denser and cheaper. Every program/erase cycle wears the insulating oxide, so EEPROM and flash survive a limited number of erase cycles.

### Flash: NOR vs NAND

| Property | NOR flash | NAND flash |
|---|---|---|
| Cell connection | Each cell connects directly to the bit line (in parallel) | Cells connected in series strings |
| Random reads | Fast, byte or word addressable, memory-mapped | Page-oriented (pages of a few KB); slow random access |
| Execute in place (XIP) | Yes, the CPU can run code straight from it | No, code is copied to RAM first |
| Program and erase | Slow | Faster |
| Density and cost per bit | Lower density, higher cost | Higher density, lower cost |
| Error handling | Low bit-error rate, simpler error handling | Needs ECC and bad-block management |
| Typical use | Boot code, BIOS/UEFI firmware chips, microcontroller code | SSDs, USB drives, SD cards, phone storage |

NAND flash rules shape how SSDs work:

- **Erase before write**: a page can be programmed only after its block has been erased, and the block is much larger than the page.
- **Flash translation layer (FTL)**: the controller writes updated data to a fresh page and remaps the logical address, instead of overwriting in place.
- **Garbage collection** copies the valid pages out of a block so the block can be erased; the TRIM command tells the drive which pages the file system no longer needs.
- **Wear leveling** spreads erases over all blocks so no block wears out early.
- **Bits per cell**: SLC (1), MLC (2), TLC (3), QLC (4). More bits per cell gives higher density and lower cost, but slower writes and fewer program/erase cycles.

## ⚖️ Volatile vs Non-Volatile Memory

| Aspect | Volatile | Non-volatile |
|---|---|---|
| Without power | Contents lost | Contents kept |
| Examples | SRAM, DRAM | Mask ROM, PROM, EPROM, EEPROM, flash, magnetic disk |
| Write speed | Fast, symmetric with reads | Often much slower than reads (flash program and erase) |
| Write endurance | Practically unlimited | Limited for EEPROM and flash |
| Role | Working storage: caches, main memory | Firmware, files, long-term storage |

SRAM needs no refresh but is still volatile. "No refresh" and "non-volatile" are different properties.

## 🧩 Memory Chip Organization

### A single chip

An **N × M chip** stores N words of M bits:

```
Address lines = log2(N)          (N a power of 2)
Data lines    = M
Capacity      = N × M bits
```

A 1K × 8 chip has 10 address lines (2^10 = 1024) and 8 data lines. It also has control pins: chip select (CS, or chip enable CE), read/write or write enable (WE), often output enable (OE), plus power and ground. A DRAM with multiplexed addresses needs only half the address pins, because the row and column halves are sent one after the other.

### Building a larger memory from chips

To build a W × B memory from N × M chips:

```
Chips per row (width expansion)       = B / M
Rows of chips (depth expansion)       = W / N
Total chips                           = (W / N) × (B / M)
Total address lines                   = log2(W)
Address lines to every chip           = log2(N)      (low-order bits)
Address lines to the decoder          = log2(W / N)  (high-order bits)
Decoder size                          = log2(W / N)-to-(W / N)
```

- **Width (bit) expansion**: chips in the same row share all address lines and the same chip-select; each supplies a different slice of the data bus.
- **Depth (word) expansion**: each row covers a different address range. A decoder driven by the high-order address bits enables exactly one row.

Example: a 4K × 8 memory from 1K × 4 chips needs 2 chips per row, 4 rows, 8 chips, and a 2-to-4 decoder.

```
                 A9-A0 go to every chip
                          |
  A11 A10    +---------+  |
   |   |     |         |--Y0--> CS row 0: [1K x 4: D7-D4] [1K x 4: D3-D0]   0x000-0x3FF
   +---+---->| 2-to-4  |--Y1--> CS row 1: [1K x 4: D7-D4] [1K x 4: D3-D0]   0x400-0x7FF
             | decoder |--Y2--> CS row 2: [1K x 4: D7-D4] [1K x 4: D3-D0]   0x800-0xBFF
             |         |--Y3--> CS row 3: [1K x 4: D7-D4] [1K x 4: D3-D0]   0xC00-0xFFF
             +---------+
```

Using the high-order bits to pick the chip row gives each row a contiguous address range. **Low-order interleaving** uses the low-order bits instead, so consecutive words sit in different modules and can be accessed in an overlapped way. That raises bandwidth for sequential access such as cache block fills (see Problem 6 in [Cache Performance](./cache-performance.md)).

## 🧮 Solved Problems

### Problem 1: Pins on a chip

How many address and data lines does a 2K × 8 chip have? How many pins in total if it also has one chip select, one read/write line, power and ground?

```
Address lines = log2(2048) = 11
Data lines    = 8
Pins          = 11 + 8 + 1 (CS) + 1 (R/W) + 2 (Vcc, GND) = 23
```

**Answer:** 11 address lines, 8 data lines, 23 pins.

### Problem 2: Address decoding

In the 4K × 8 memory above (built from 1K × 4 chips), which row of chips responds to address 0x9A5, and at what address inside the chips?

```
0x9A5 = 1001 1010 0101 (12 bits)
A11 A10 = 10  ->  decoder output Y2  ->  row 2 (0x800-0xBFF)
A9-A0   = 01 1010 0101 = 0x1A5 = 421
```

**Answer:** row 2 responds, at location 0x1A5 (421) in both of its chips; one chip supplies D7–D4 and the other D3–D0.

### Problem 3: Chips and decoder for a 32K × 16 memory

How many 2K × 8 chips are needed for a 32K × 16 memory, and what decoder is required?

```
Chips per row = 16 / 8   = 2
Rows          = 32K / 2K = 16
Total chips   = 16 × 2   = 32

Address lines = log2(32K) = 15
To each chip  = log2(2K)  = 11   (A10-A0)
To decoder    = 15 − 11   = 4    (A14-A11)  ->  4-to-16 decoder
```

**Answer:** 32 chips in 16 rows of 2, with a 4-to-16 decoder.

### Problem 4: One-bit-wide chips

How many 128K × 1 chips are needed for a 1 MB byte-addressable memory?

```
Target        = 1M × 8
Chips per row = 8 / 1      = 8
Rows          = 1M / 128K  = 8
Total chips   = 8 × 8      = 64

Address lines = log2(1M) = 20
To each chip  = log2(128K) = 17
To decoder    = 3  ->  3-to-8 decoder
```

**Answer:** 64 chips in 8 rows of 8, with a 3-to-8 decoder.

### Problem 5: Multiplexed DRAM address pins

A 16M × 4 DRAM uses row/column address multiplexing with equal-width row and column addresses. How many address pins does it need?

```
Address bits  = log2(16M) = 24
Row address   = 12 bits, column address = 12 bits, sent one after the other
Address pins  = 24 / 2 = 12
```

**Answer:** 12 address pins (a non-multiplexed design would need 24).

### Problem 6: Refresh overhead

A DRAM has 8192 rows. Refreshing one row takes 50 ns, and every row must be refreshed every 64 ms. What fraction of time goes to refresh, and how often must a row be refreshed with distributed refresh?

```
Time to refresh all rows = 8192 × 50 ns = 409,600 ns = 409.6 µs
Overhead                 = 409.6 µs / 64 ms = 0.0064 = 0.64%

Distributed refresh interval = 64 ms / 8192 = 7.8125 µs
```

**Answer:** 0.64% of the time; one row about every 7.8 µs. With burst refresh, the same 409.6 µs would be one block every 64 ms.

### Problem 7: Peak bandwidth

What is the peak bandwidth of one DDR4-3200 channel with a 64-bit data bus? Of two channels?

```
Peak bandwidth = 3200 × 10^6 transfers/s × 8 bytes = 25.6 × 10^9 bytes/s = 25.6 GB/s
Dual channel   = 2 × 25.6 = 51.2 GB/s
```

**Answer:** 25.6 GB/s per channel, 51.2 GB/s for two. Sustained bandwidth is lower because of refresh, row misses and bus turnarounds.

## 🎯 Interview Questions & Answers

### Q1: Why is SRAM used for caches and DRAM for main memory?
**Answer:** Because SRAM is fast but expensive per bit, and DRAM is dense and cheap but slower. An SRAM cell needs six transistors, while a DRAM cell needs one transistor and one capacitor, so DRAM fits several times more bits in the same area. SRAM can also be built in the same logic process as the processor, so caches sit on the CPU die. Caches are small and on the critical path, so speed matters most; main memory must hold gigabytes, so cost per bit matters most.

### Q2: Why does DRAM need refresh, and what does a refresh actually do?
**Answer:** DRAM needs refresh because each bit is charge on a tiny capacitor that leaks away; the charge is only guaranteed to last tens of milliseconds. A refresh activates a row: the row is read into the sense amplifiers and written back at full charge, then the row is closed. Every row must be refreshed within the retention window (64 ms for DDR3/DDR4 at normal temperature). Reads alone do not replace refresh, because rows that are never read would still decay.

### Q3: SRAM does not need refresh. Does that make it non-volatile?
**Answer:** No. SRAM does not need refresh because its latch holds the bit as long as power is applied, but it loses everything when power is removed, so it is volatile. Refresh and volatility are separate properties: DRAM is volatile and needs refresh, SRAM is volatile and does not, and flash is non-volatile.

### Q4: Is ROM random-access? What does "RAM" really mean?
**Answer:** Yes, ROM is random-access: any location can be read in the same time, just as in RAM. "Random access" means access time does not depend on the location, as opposed to tape (sequential) or disk (direct access). The name RAM is historical and in practice means read/write memory, usually volatile semiconductor memory. The real differences between "RAM" and "ROM" are whether normal operation writes to it and whether it keeps data without power.

### Q5: How do EPROM, EEPROM and flash differ?
**Answer:** They differ in how they are erased. EPROM is erased by ultraviolet light through a quartz window, the whole chip at once, outside the circuit. EEPROM is erased electrically, one byte at a time, in the circuit, which costs extra area per bit. Flash is erased electrically in whole blocks, which keeps cells small and chips dense and cheap. All three store bits as trapped charge and wear out after a limited number of erase cycles. Today EEPROM holds small configuration data and flash holds everything larger.

### Q6: What is the difference between NOR and NAND flash, and where is each used?
**Answer:** NOR flash allows fast random reads of any byte, while NAND flash is read and written in pages and is denser and cheaper. In NOR each cell connects directly to the bit line, so the CPU can execute code directly from it (execute in place), which suits boot firmware and microcontroller code. In NAND the cells are in series strings, which saves area but makes random reads slow. NAND programs and erases faster per byte and needs ECC and bad-block management, and it is used for SSDs, USB drives, SD cards and phone storage.

### Q7: How many 512 × 4 chips are needed to build an 8K × 8 memory? How many address lines go to each chip and to the decoder?
**Answer:** 32 chips: 16 rows of 2 chips, with a 4-to-16 decoder.

```
Chips per row = 8 / 4      = 2
Rows          = 8K / 512   = 16
Total chips   = 16 × 2     = 32
Address lines = log2(8K)   = 13
To each chip  = log2(512)  = 9
To decoder    = 13 − 9     = 4   ->  4-to-16 decoder
```

### Q8: Is SDRAM a kind of SRAM, and does DDR4-3200 run at 3200 MHz?
**Answer:** No to both. SDRAM is synchronous DRAM: one-transistor, capacitor-based memory that needs refresh, with an interface driven by a clock. SRAM is a different cell type. DDR4-3200 transfers data 3200 million times per second, but because DDR transfers on both clock edges, its I/O clock is 1600 MHz, and the DRAM array inside runs slower still, with the prefetch making up the difference. The correct unit for the "3200" is MT/s, not MHz.

---
[← Back to Main Guide](./README.md) | [← Previous: Cache Performance](./cache-performance.md) | [Next: Pipelining & Hazards →](./pipelining-hazards.md)

**Related Topics:**

- [Cache Memory & Mapping Techniques](./cache-memory.md) - How SRAM caches are organized
- [Cache Performance](./cache-performance.md) - AMAT, miss penalty and memory interleaving numericals
- [Virtual Memory & Page Replacement](./virtual-memory.md) - How the OS uses DRAM and storage together
- [I/O Techniques](./io-techniques.md) - How data moves between memory and devices
- [RAID Levels](./raid-levels.md) - Combining drives for capacity and fault tolerance
