# RISC vs CISC

RISC (Reduced Instruction Set Computer) and CISC (Complex Instruction Set Computer) are two philosophies for designing an instruction set. CISC gives each instruction more work to do, so programs need fewer instructions; RISC keeps every instruction simple and uniform, so the hardware can run them fast and pipeline them well. Interviewers ask about it to test whether you understand the CPU performance equation, pipelining, and how real processors such as x86, ARM and RISC-V work today.

## 🎯 Core Concepts

### ISA vs Microarchitecture

- **Instruction Set Architecture (ISA)**: The contract between software and hardware: the instructions, registers, data types, addressing modes, memory model and binary encoding. x86-64, AArch64 and RISC-V are ISAs.
- **Microarchitecture**: How one particular chip implements an ISA: pipeline depth, caches, branch predictor, out-of-order engine. Intel and AMD build very different microarchitectures for the same x86-64 ISA.

RISC vs CISC is a property of the ISA, but it was motivated by what made implementations fast.

### Basic Terminology

- **CISC**: Many instructions, some doing multi-step work; variable-length encoding; many addressing modes; arithmetic instructions can read or write memory directly.
- **RISC**: Simple instructions of fixed length; few addressing modes; only load and store instructions touch memory; many general-purpose registers.
- **Load/store architecture**: Arithmetic and logic instructions work only on registers; memory is accessed only by explicit load and store instructions.
- **Hardwired control**: The control unit is a fixed logic circuit that generates control signals directly from the opcode.
- **Microprogrammed control (microcode)**: The control unit runs a small internal program (microinstructions in a control store) for each machine instruction.
- **Micro-operation (µop)**: A simple internal operation that a processor's decoder produces from an ISA instruction; modern x86 cores execute µops, not x86 instructions directly.

## 🧭 Two Design Philosophies

### CISC: Make Each Instruction Do More
In the 1960s and 1970s memory was small, slow and expensive, compilers were simple and much code was written by hand in assembly. Designers responded with:

- **Dense code**: Variable-length instructions, so common ones are short and memory is saved.
- **Closing the "semantic gap"**: Instructions close to high-level language operations, such as string copy, procedure call with stack frame setup, and polynomial evaluation (`POLY` on the VAX).
- **Microcode**: Adding a complex instruction meant writing a new microprogram, not designing new logic.

Examples: IBM System/360 and its descendants (z/Architecture), DEC VAX, Motorola 68000, Intel x86.

### RISC: Make the Common Case Fast
In the late 1970s and early 1980s, the IBM 801 project (John Cocke), Berkeley RISC (David Patterson) and Stanford MIPS (John Hennessy) observed that:

- Compilers used only a small subset of the available instructions and addressing modes.
- Complex instructions were often slower than an equivalent sequence of simple ones.
- Interpreting every instruction through microcode cost cycles even for simple operations.

Their answer: simple, fixed-length instructions designed to complete one per cycle in a pipeline; load/store access to memory; many registers; hardwired control; and an optimizing compiler that does register allocation and instruction scheduling. Examples: MIPS, SPARC, PowerPC/POWER, ARM, RISC-V.

### The Trade-off in One Equation

```
CPU time = Instruction Count  x  CPI  x  Clock period
           (instructions/prog)  (cycles/instr)  (seconds/cycle)

CISC aims to lower:  Instruction Count   (pays with higher CPI, often longer cycle)
RISC aims to lower:  CPI and Clock period (pays with higher Instruction Count)
```

Neither side wins by definition; the product decides. The solved problems below work through it.

## 📏 Fixed vs Variable Instruction Length

```
RISC-V R-type: every base instruction is exactly 32 bits
 31        25 24    20 19    15 14  12 11     7 6        0
+------------+--------+--------+------+--------+----------+
|   funct7   |  rs2   |  rs1   |funct3|   rd   |  opcode  |
+------------+--------+--------+------+--------+----------+
    7 bits     5 bits   5 bits  3 bits  5 bits    7 bits

x86: 1 to 15 bytes (simplified; VEX/EVEX vector prefixes not shown)
+----------+-----+---------+--------+-----+--------------+-----------+
| prefixes | REX | opcode  | ModR/M | SIB | displacement | immediate |
| optional | 0-1 | 1-3     | 0-1    | 0-1 | 0,1,2,4      | 0,1,2,4,8 |
+----------+-----+---------+--------+-----+--------------+-----------+
```

Real x86-64 encodings show the range:

| Instruction | Bytes | Length |
|-------------|-------|--------|
| `nop` | `90` | 1 |
| `add eax, ebx` | `01 D8` | 2 |
| `add eax, [rbx+8]` | `03 43 08` | 3 |
| `mov rax, 0x1122334455667788` | `48 B8 88 77 66 55 44 33 22 11` | 10 |
| `mov dword [rbx+rsi*4+0x1000], 0x12345678` | `C7 84 B3 00 10 00 00 78 56 34 12` | 11 |

Why fixed length helps the hardware:

- The next instruction is always at PC + 4, known before the current one is decoded.
- Several instructions can be decoded in parallel because their boundaries are known.
- Register fields sit at fixed bit positions, so the register file can be read while the opcode is still being decoded.
- An aligned instruction never straddles a cache line or a page.

Variable length costs x86 a length-decoding step that is hard to parallelise; x86 cores use pre-decode bits and caches of already-decoded µops to soften it. Its benefit is code density, which means better use of the instruction cache. RISC ISAs recovered some density with optional 16-bit encodings: ARM Thumb-2 (mixed 16/32-bit) and the RISC-V "C" compressed extension. AArch64 has only fixed 32-bit instructions.

## 📦 Load/Store Architecture

Consider `a = b + c;` with all three variables in memory:

```
VAX (memory-to-memory, CISC): 1 instruction
    ADDL3  B, C, A        ; A <- B + C, three memory operands

x86-64 (register-memory, CISC): 3 instructions
    mov    eax, [b]       ; load b
    add    eax, [c]       ; add with a memory operand
    mov    [a], eax       ; store

RISC-V (load/store, RISC): 4 instructions
    lw     t0, 0(a0)      ; t0 <- b   (a0 holds the address of b)
    lw     t1, 4(a0)      ; t1 <- c
    add    t2, t0, t1     ; register-register add
    sw     t2, 8(a0)      ; a  <- t2
```

The RISC version has more instructions, but each does exactly one simple thing and at most one memory access, which fits neatly into one pass through a pipeline. Once values are in registers, later uses cost no memory access at all.

| ISA class | Where ALU operands come from | Examples |
|-----------|------------------------------|----------|
| Stack | Top of an operand stack | JVM bytecode, x87 FPU |
| Accumulator | One implicit accumulator plus memory | Early machines, 8085 |
| Register-memory | Registers, and one operand may be in memory | x86, IBM 360 |
| Memory-memory | Any operand may be in memory | VAX |
| Load/store (register-register) | Registers only | MIPS, ARM, RISC-V, SPARC, POWER |

## 🗃️ Registers

Because a load/store ISA cannot use memory operands in arithmetic, it needs more registers to keep working values on chip.

| ISA | General-purpose integer registers |
|-----|-----------------------------------|
| IA-32 (32-bit x86) | 8 |
| x86-64 | 16 |
| MIPS32 | 32 (`$zero` always reads 0) |
| AArch64 | 31 (`x0`-`x30`), plus a zero register / stack pointer encoding |
| RISC-V (RV32I/RV64I) | 32 (`x0` always reads 0) |

A hardwired zero register is a RISC habit: it turns many operations into special cases of one instruction (`mv rd, rs` is `addi rd, rs, 0`; a compare with zero needs no constant). SPARC went further with register windows, which give each procedure call a fresh set of registers without saving them to memory.

## 🔁 Why RISC Is Pipelining-Friendly

A pipeline needs every instruction to move through the same stages in the same number of cycles (see [Pipelining & Hazards](./pipelining-hazards.md)).

| RISC feature | Pipeline benefit |
|--------------|------------------|
| Fixed length, few formats | Fetch and decode take one cycle each, every time |
| Load/store | At most one memory access, always in the MEM stage |
| Simple addressing (base + offset) | Address computed in one EX cycle |
| No side effects in odd stages | Easier to stall, flush and handle exceptions precisely |
| Many registers | Compiler can schedule instructions to hide load latency |
| Few or no condition codes (MIPS, RISC-V) | Fewer hidden dependencies between instructions |

CISC instructions such as `add [mem], reg` (read, compute, write memory), `rep movsb` (a loop in one instruction) or memory-indirect addressing need a variable number of cycles and memory accesses, so they do not fit a simple pipeline. Modern x86 cores solve this by breaking them into µops first.

## 🧠 Microcode: Hardwired vs Microprogrammed Control

| Aspect | Hardwired control | Microprogrammed control |
|--------|-------------------|-------------------------|
| **How control signals are made** | Combinational and sequential logic | Microinstructions read from a control store (ROM) |
| **Speed** | Faster | Slower (control-store access per step) |
| **Changing or adding instructions** | Redesign the logic | Change the microprogram |
| **Design effort for a large ISA** | High | Lower, more systematic |
| **Traditional fit** | RISC | CISC |

Modern x86 processors use both. Common instructions are translated by hardwired decoders into one or a few µops. Complex or rare instructions (string operations, `cpuid`, many system instructions) are sequenced from a microcode ROM. The microcode can be patched by updates loaded by the firmware or the OS at boot; Intel and AMD have used such updates to fix errata and, in 2018, to add Spectre mitigations.

## 🌐 Modern Reality: The Line Has Blurred

```
x86 core (simplified):

x86 bytes ---> length decode ---> decoders ---> µops ---> out-of-order core
(1-15 bytes)                          |          ^        (RISC-like execution)
                                      v          |
                               microcode ROM ----+  (complex instructions)
                         (µop cache skips decoding for recently seen code)
```

- **x86 is a CISC ISA on a RISC-like core.** Since the Pentium Pro (1995), Intel processors decode x86 instructions into RISC-like µops that an out-of-order engine schedules; AMD processors do the same. The decoder also fuses some pairs, for example a `cmp` followed by a conditional jump into one µop (macro-fusion).
- **ARM is RISC, but not minimal.** AArch64 is a load/store ISA with fixed 32-bit instructions, yet it has load/store-pair (`ldp`/`stp`), pre- and post-indexed addressing, conditional select and large SIMD and crypto extensions. High-performance ARM cores also split some instructions into several µops and fuse others. ARM is used in nearly all smartphones, in Apple's M-series Macs and in servers such as AWS Graviton.
- **RISC-V** is an open, royalty-free ISA from UC Berkeley. It has a small base integer ISA (RV32I, RV64I) and optional standard extensions: M (multiply/divide), A (atomics), F and D (floating point), C (compressed 16-bit instructions) and V (vectors).
- **What still differs**: decode cost and power (variable vs fixed length), the number of architectural registers, memory operands in ALU instructions, and how strong the memory-ordering model is.

A 2013 study comparing ARM and x86 implementations (Blem, Menon and Sankaralingam, "Power Struggles", HPCA 2013) concluded that whether an ISA is RISC or CISC made little difference to performance or energy; the microarchitecture did. That is the accepted modern view.

## ⚖️ RISC vs CISC

| Aspect | RISC | CISC |
|--------|------|------|
| **Instruction complexity** | Simple, one basic operation each | Some do multi-step work |
| **Instruction length** | Fixed (32-bit), optional 16-bit compressed forms | Variable (x86: 1 to 15 bytes) |
| **Instruction formats** | Few, regular | Many |
| **Addressing modes** | Few (base + offset, PC-relative) | Many (including memory indirect, scaled index) |
| **Memory access** | Load/store only | ALU instructions can use memory operands |
| **Registers** | Many (typically 32) | Fewer (8 in IA-32, 16 in x86-64) |
| **CPI** | Close to 1 in a pipeline | Higher and variable per instruction |
| **Instructions per program** | More | Fewer |
| **Code size** | Larger | Smaller (denser encoding) |
| **Control unit** | Hardwired | Traditionally microprogrammed |
| **Pipelining** | Natural | Hard without cracking into µops |
| **Where complexity lives** | Compiler (software) | Hardware |
| **Examples** | MIPS, ARM, RISC-V, SPARC, POWER | x86, VAX, IBM z, Motorola 68000 |

## 🧮 Solved Problems

### Problem 1: Same Program on a RISC and a CISC Machine

A program compiles to 40 million instructions for a CISC machine with an average CPI of 3.0 at 2 GHz. For a RISC machine it compiles to 60 million instructions (1.5x as many) running at 2.5 GHz with this mix:

| Class | Frequency | CPI |
|-------|-----------|-----|
| ALU | 50% | 1 |
| Load | 25% | 2 |
| Store | 10% | 1 |
| Branch | 15% | 2 |

```
CISC:
  CPU time = IC x CPI / f
           = 40 x 10^6 x 3.0 / (2 x 10^9)
           = 120 x 10^6 / 2 x 10^9
           = 0.060 s = 60 ms

RISC:
  CPI = 0.50 x 1 + 0.25 x 2 + 0.10 x 1 + 0.15 x 2
      = 0.50 + 0.50 + 0.10 + 0.30
      = 1.40
  CPU time = 60 x 10^6 x 1.40 / (2.5 x 10^9)
           = 84 x 10^6 / 2.5 x 10^9
           = 0.0336 s = 33.6 ms

Speedup of RISC over CISC = 60 / 33.6 = 1.79
```

Even at the same 2 GHz clock the RISC version takes 60 x 10^6 x 1.40 / (2 x 10^9) = 42 ms, still faster than 60 ms: its lower CPI more than pays for 50% more instructions.

### Problem 2: Break-Even Points

Using Problem 1:

```
(a) What CISC CPI would match the RISC time of 33.6 ms?
    40 x 10^6 x CPI / (2 x 10^9) = 0.0336
    CPI = 0.0336 x 2 x 10^9 / (40 x 10^6) = 1.68

(b) How many instructions could the RISC version execute before it
    became slower than the CISC version (60 ms)?
    IC x 1.40 / (2.5 x 10^9) = 0.060
    IC = 0.060 x 2.5 x 10^9 / 1.40 = 107.1 million
```

So RISC stays ahead as long as its program has fewer than about 2.68 times as many instructions as the CISC program (107.1 / 40).

### Problem 3: Why MIPS Ratings Mislead

MIPS (millions of instructions per second) = f / (CPI x 10^6).

```
CISC: 2000 MHz / 3.0  =  666.7 MIPS
RISC: 2500 MHz / 1.4  = 1785.7 MIPS
```

Now suppose a poor RISC compiler produces 120 million instructions instead of 60 million:

```
RISC time = 120 x 10^6 x 1.40 / (2.5 x 10^9) = 0.0672 s = 67.2 ms
CISC time = 60 ms
```

The RISC machine still reports 1785.7 MIPS, 2.7 times the CISC rating, yet it is slower. MIPS ignores how much work each instruction does, so it cannot compare machines with different ISAs. Compare execution time instead.

## 🎯 Interview Questions & Answers

### Q1: What are the main differences between RISC and CISC?
**Answer:** RISC uses a small set of simple, fixed-length instructions with load/store memory access and many registers, while CISC uses many variable-length instructions, some of which do multi-step work and operate directly on memory. RISC aims for a CPI near 1 in a pipeline and relies on the compiler; CISC aims for fewer instructions per program and puts the complexity in hardware, traditionally microcode. RISC programs have more instructions and larger code; CISC programs are denser but harder to decode and pipeline. x86 is the main CISC ISA in use; ARM and RISC-V are the main RISC ISAs.

### Q2: What is a load/store architecture, and why do RISC designs use it?
**Answer:** A load/store architecture is one in which only load and store instructions access memory, and all arithmetic and logic instructions operate on registers. RISC designs use it because it gives each instruction at most one memory access in a fixed pipeline stage, makes instruction timing uniform, and keeps the encoding simple (no memory operand fields in ALU instructions). The cost is more instructions per program and the need for many registers, which is why RISC ISAs typically have 32.

### Q3: Why is RISC easier to pipeline than CISC?
**Answer:** RISC is easier to pipeline because every instruction has the same length, a few regular formats and at most one memory access, so each one passes through the same stages in the same time. Fixed length lets the next fetch start at PC + 4 before decoding finishes; fixed register fields let the register file be read during decode; load/store confines memory access to the MEM stage. CISC instructions vary in length, number of memory accesses and execution time, so they need multi-cycle sequencing, unless the processor first cracks them into simple µops, as modern x86 cores do.

### Q4: Is x86 RISC or CISC today?
**Answer:** x86 is a CISC instruction set, but modern x86 processors execute it on a RISC-like core. Since the Pentium Pro, the front end decodes each x86 instruction into one or more simple µops (complex ones come from microcode), and an out-of-order engine executes those µops. The ISA visible to software (variable-length instructions, memory operands, 16 registers) is still CISC. So "CISC outside, RISC-like inside" is the accurate answer; "x86 is RISC now" is wrong.

### Q5: Does "Reduced" in RISC mean the ISA has fewer instructions?
**Answer:** Not necessarily; "reduced" refers mainly to the complexity of each instruction, not to the size of the instruction set. A RISC instruction does one simple operation, has a fixed format and does not mix computation with memory access. Real RISC ISAs can be large: AArch64 with its SIMD, floating-point and crypto extensions has hundreds of instructions, as does POWER. The defining traits are fixed-length encoding, load/store access, simple addressing modes and many registers, not a small count.

### Q6: What is microcode, and why did CISC processors use it?
**Answer:** Microcode is a layer of internal firmware in which each machine instruction is carried out by a sequence of microinstructions stored in a control store inside the CPU. CISC processors used it because implementing hundreds of complex, multi-step instructions in hardwired logic was impractical; with microcode, a complex instruction is just a longer microprogram, and design bugs can be fixed by changing it. The cost is speed, since each step reads the control store. Modern x86 keeps microcode only for complex or rare instructions, and it can be updated at boot to fix errata.

### Q7: A program needs 1.0 billion instructions on a CISC machine (CPI 2.5) and 1.4 billion on a RISC machine (CPI 1.2). Both run at 3 GHz. Which is faster, and by how much?
**Answer:** The RISC machine is faster, by a factor of about 1.49.

```
CISC time = 1.0 x 10^9 x 2.5 / (3 x 10^9) = 2.5 / 3   = 0.833 s
RISC time = 1.4 x 10^9 x 1.2 / (3 x 10^9) = 1.68 / 3  = 0.560 s
Speedup   = 0.833 / 0.560 = 2.5 / 1.68 = 1.49
```

With equal clocks, compare IC x CPI: 2.5 x 10^9 cycles vs 1.68 x 10^9 cycles.

### Q8: Machine A has a higher MIPS rating than machine B. Is A faster?
**Answer:** Not necessarily, because MIPS counts instructions per second without regard to how much work each instruction does. A RISC machine may need many more instructions for the same program, so it can post a higher MIPS rating and still take longer. Even on the same ISA, a compiler that emits more simple instructions can raise MIPS while slowing the program. The only reliable comparison is execution time for the same program, which is IC x CPI x clock period. MIPS is meaningful only for the same ISA, same compiler and same program.

---
[← Back to Main Guide](./README.md) | [← Previous: Von Neumann vs Harvard Architecture](./von-neumann-vs-harvard.md) | [Next: Endianness →](./endianness.md)

**Related Topics:**

- [Von Neumann vs Harvard Architecture](./von-neumann-vs-harvard.md) - How instructions and data reach the CPU
- [Pipelining & Hazards](./pipelining-hazards.md) - Why simple, uniform instructions pipeline well
- [Addressing Modes](./addressing-modes.md) - The many modes of CISC and the few of RISC
- [Instruction Cycle](./instruction-cycle.md) - Fetch, decode and execute at the register-transfer level
- [Endianness](./endianness.md) - Byte order differences between ISAs
- [Cache Performance](./cache-performance.md) - Code density and instruction-cache behaviour
