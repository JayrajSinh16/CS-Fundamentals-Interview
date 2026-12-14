# Instruction Cycle

The instruction cycle is the sequence of steps a CPU repeats for every instruction: fetch it from memory, decode it, fetch an indirect address if needed, execute it, and check for interrupts before starting the next one. Interviewers and exams use it to test whether you know what the CPU registers (PC, IR, MAR, MDR, AC) do, can write the fetch cycle as register-transfer micro-operations, and can turn cycle counts into execution time.

## 🎯 Core Concepts

### Definitions

- **Instruction cycle**: All the processing needed for one instruction, from fetching it to being ready to fetch the next.
- **Fetch cycle**: Reads the instruction at the address in the PC into the IR and advances the PC.
- **Decode**: The control unit interprets the opcode and addressing-mode bits.
- **Indirect cycle**: An extra memory read that fetches the effective address of an operand, needed only for memory-indirect addressing.
- **Execute cycle**: Performs the operation: data transfer, arithmetic or logic, I/O, or a change of control flow.
- **Interrupt cycle**: If an interrupt is pending and enabled, saves the PC and loads the address of the interrupt service routine.
- **Micro-operation**: An elementary operation on registers, such as a transfer, increment or add, completed in one clock cycle.

### Register Transfer Notation (RTN)

- `MAR ← PC` copies the contents of PC into MAR.
- `M[MAR]` is the memory word whose address is in MAR.
- `IR(address)` is the address field of the instruction in IR.
- `t1:`, `t2:`, ... label clock cycles. Micro-operations separated by a comma on one line happen in the same clock cycle.

### Textbook Differences
Books split the same work into different phases:

| Textbook | Phases |
|----------|--------|
| Stallings | Fetch, indirect, execute, interrupt (decode is part of fetch/execute); calls the data register MBR |
| Mano (basic computer) | Fetch, decode, read effective address if indirect, execute; calls MAR "AR" and MDR "DR" and reads memory directly into IR |
| Hamacher | Two phases: fetch and execute |
| Patterson & Hennessy (MIPS) | IF, ID (and register read), EX, MEM, WB, the same steps used as pipeline stages |

Use the convention your exam or course uses; the micro-operations underneath are the same.

## 🗃️ Registers Involved

| Register | Full name | Role in the cycle |
|----------|-----------|-------------------|
| **PC** | Program Counter | Address of the next instruction; incremented during fetch; overwritten by branches, calls and interrupts |
| **IR** | Instruction Register | Holds the instruction being decoded and executed |
| **MAR** | Memory Address Register | Holds the address placed on the address bus |
| **MDR / MBR** | Memory Data Register / Memory Buffer Register | Holds the word just read from memory or about to be written |
| **AC (ACC)** | Accumulator | Implicit operand and result register in an accumulator machine |
| **PSW / flags** | Program Status Word | Condition codes (zero, sign, carry, overflow) and the interrupt-enable bit; saved on an interrupt |
| **SP** | Stack Pointer | Top of the stack; used by calls, returns and interrupts |
| **GPRs** | General-purpose registers | Operands and results in register-based machines |

```
              CPU                                     |        Memory
                                                      |
   PC ------> MAR ----------- address bus ----------->|---> address decoder
                                                      |
   IR <------ MDR <---------- data bus -------------->|<--> memory words
               ^ |                                    |
               | v                                    |
   AC <-----> ALU             control bus (Read/Write)|---> read/write logic
                                                      |
   Control Unit: decodes IR, sequences the            |
   micro-operations, drives the control bus           |
```

The memory unit sees only MAR (the address) and MDR (the data). Every transfer between the CPU and memory passes through these two registers.

## 🔄 Phases of the Instruction Cycle

```
            +------------------+
   +------->|   1. FETCH       |   instruction at M[PC] -> IR,  PC advances
   |        +--------+---------+
   |                 |
   |        +--------v---------+
   |        |   2. DECODE      |   control unit reads opcode and mode bits
   |        +--------+---------+
   |                 |
   |         indirect operand?
   |          yes |        | no
   |   +----------v----+   |
   |   | 3. INDIRECT   |   |   one memory read to get the effective address
   |   +----------+----+   |
   |              +---+----+
   |                  |
   |        +---------v--------+
   |        |   4. EXECUTE     |   read operand, ALU operation, store, or branch
   |        +---------+--------+
   |                  |
   |       interrupt pending and enabled?
   |          no |                 | yes
   |             |       +---------v---------+
   |             |       |   5. INTERRUPT    |   save PC (and PSW), PC <- ISR address
   |             |       +---------+---------+
   |             |                 |
   +-------------+-----------------+
```

1. **Fetch**: Copy PC to MAR, read the instruction into MDR, move it to IR, and advance the PC so it points to the next instruction.
2. **Decode**: The opcode selects what the control unit does next. In a hardwired control unit a decoder circuit does this; in a microprogrammed one the opcode selects the start of a microroutine (see [RISC vs CISC](./risc-vs-cisc.md)).
3. **Indirect** (only for memory-indirect operands): Read the memory word whose address is in the instruction; that word is the operand's effective address (see [Addressing Modes](./addressing-modes.md)).
4. **Execute**: Carry out the operation. A branch writes the target into PC, which is why the next fetch goes to a new place.
5. **Interrupt check**: At the end of every instruction the CPU tests for a pending, enabled interrupt. If there is one it runs the interrupt cycle; otherwise it fetches the next instruction (see [Interrupts](./interrupts.md)).

## ⚙️ Micro-Operations in Register Transfer Notation

### Fetch Cycle

```
t1: MAR ← PC
t2: MDR ← M[MAR],   PC ← PC + 1
t3: IR  ← MDR
```

- Each line is one clock cycle. `MDR ← M[MAR]` and `PC ← PC + 1` share t2 because they use different registers and hardware.
- The PC increment can be placed in t2 or t3; it only has to come after t1, once MAR has the old value.
- `PC ← PC + 1` assumes word-addressable memory and one-word instructions. A byte-addressable machine with 4-byte instructions uses `PC ← PC + 4`; Stallings writes `PC ← PC + I` for instruction length I.
- `IR ← M[PC]` in one step is not possible in this model, because memory takes its address only from MAR and returns data only through MDR. Mano's basic computer reads straight into IR: `T0: AR ← PC`, `T1: IR ← M[AR], PC ← PC + 1`.

### Indirect Cycle

```
t1: MAR          ← IR(address)
t2: MDR          ← M[MAR]
t3: IR(address)  ← MDR(address)
```

After the indirect cycle, the address field of IR holds the effective address, so the execute cycle is the same as for direct addressing.

### Execute Cycle Examples (Accumulator Machine, Direct Addressing)

```
LOAD X     AC ← M[X]                 ADD X      AC ← AC + M[X]
t1: MAR ← IR(address)                t1: MAR ← IR(address)
t2: MDR ← M[MAR]                     t2: MDR ← M[MAR]
t3: AC  ← MDR                        t3: AC  ← AC + MDR

STORE X    M[X] ← AC                 JUMP X     PC ← X
t1: MAR    ← IR(address)             t1: PC ← IR(address)
t2: MDR    ← AC
t3: M[MAR] ← MDR

ISZ X      increment M[X], skip next instruction if the result is zero
t1: MAR    ← IR(address)
t2: MDR    ← M[MAR]
t3: MDR    ← MDR + 1
t4: M[MAR] ← MDR,   if (MDR = 0) then PC ← PC + 1
```

For STORE, t1 and t2 could be merged into one cycle (`MAR ← IR(address), MDR ← AC`) because they use different registers. ISZ shows that the execute cycle can be longer than three steps and can change the PC.

### Interrupt Cycle

```
t1: MDR    ← PC
t2: MAR    ← save_address,   PC ← ISR_address
t3: M[MAR] ← MDR
```

`save_address` is where the return address is kept; real machines push it on the stack (`SP ← SP - 1`, `MAR ← SP`). The hardware also disables further interrupts and, on most machines, saves the PSW. The service routine ends with a return-from-interrupt instruction that restores the PC and PSW.

## 🔍 Step-by-Step Trace of a Tiny Program

**Machine**: 16-bit words, word-addressable, one accumulator. An instruction is a 4-bit opcode followed by a 12-bit address. Opcodes: `1` = LOAD, `2` = STORE, `5` = ADD, `F` = HALT. All numbers are hexadecimal.

```
Address   Contents   Meaning
  100       1200     LOAD  200    ; AC ← M[200]
  101       5201     ADD   201    ; AC ← AC + M[201]
  102       2202     STORE 202    ; M[202] ← AC
  103       F000     HALT
  200       0007     data
  201       0005     data
  202       0000     result goes here
```

Initially PC = 100 and AC = 0000. Each row shows the register values after the micro-operation (`-` means not yet loaded).

| Step | Instruction | Phase | Micro-operation | PC | MAR | MDR | IR | AC |
|------|-------------|-------|-----------------|----|-----|-----|----|----|
| 1 | LOAD 200 | Fetch t1 | MAR ← PC | 100 | 100 | - | - | 0000 |
| 2 | | Fetch t2 | MDR ← M[MAR], PC ← PC + 1 | 101 | 100 | 1200 | - | 0000 |
| 3 | | Fetch t3 | IR ← MDR | 101 | 100 | 1200 | 1200 | 0000 |
| 4 | | Execute t1 | MAR ← IR(address) | 101 | 200 | 1200 | 1200 | 0000 |
| 5 | | Execute t2 | MDR ← M[MAR] | 101 | 200 | 0007 | 1200 | 0000 |
| 6 | | Execute t3 | AC ← MDR | 101 | 200 | 0007 | 1200 | 0007 |
| 7 | ADD 201 | Fetch t1 | MAR ← PC | 101 | 101 | 0007 | 1200 | 0007 |
| 8 | | Fetch t2 | MDR ← M[MAR], PC ← PC + 1 | 102 | 101 | 5201 | 1200 | 0007 |
| 9 | | Fetch t3 | IR ← MDR | 102 | 101 | 5201 | 5201 | 0007 |
| 10 | | Execute t1 | MAR ← IR(address) | 102 | 201 | 5201 | 5201 | 0007 |
| 11 | | Execute t2 | MDR ← M[MAR] | 102 | 201 | 0005 | 5201 | 0007 |
| 12 | | Execute t3 | AC ← AC + MDR | 102 | 201 | 0005 | 5201 | 000C |
| 13 | STORE 202 | Fetch t1 | MAR ← PC | 102 | 102 | 0005 | 5201 | 000C |
| 14 | | Fetch t2 | MDR ← M[MAR], PC ← PC + 1 | 103 | 102 | 2202 | 5201 | 000C |
| 15 | | Fetch t3 | IR ← MDR | 103 | 102 | 2202 | 2202 | 000C |
| 16 | | Execute t1 | MAR ← IR(address) | 103 | 202 | 2202 | 2202 | 000C |
| 17 | | Execute t2 | MDR ← AC | 103 | 202 | 000C | 2202 | 000C |
| 18 | | Execute t3 | M[MAR] ← MDR, so M[202] = 000C | 103 | 202 | 000C | 2202 | 000C |
| 19 | HALT | Fetch t1 | MAR ← PC | 103 | 103 | 000C | 2202 | 000C |
| 20 | | Fetch t2 | MDR ← M[MAR], PC ← PC + 1 | 104 | 103 | F000 | 2202 | 000C |
| 21 | | Fetch t3 | IR ← MDR | 104 | 103 | F000 | F000 | 000C |
| 22 | | Execute | Opcode F: stop | 104 | 103 | F000 | F000 | 000C |

What the trace shows:

- **Result**: M[202] = 000C, that is 7 + 5 = 12.
- **The PC runs ahead**: during each execute phase the PC already points to the next instruction.
- **Memory accesses**: 4 instruction fetches + 3 operand accesses (two reads, one write) = 7.
- **Clock cycles**: with one cycle per micro-operation, LOAD, ADD and STORE take 6 cycles each and HALT takes 4, for 22 cycles in total.

## ⏱️ Clock Cycle vs Machine Cycle vs Instruction Cycle

- **Clock cycle (T-state)**: One period of the CPU clock, 1/f. The smallest unit of time; one micro-operation step.
- **Machine cycle**: The time for one basic bus operation, such as opcode fetch, memory read, memory write, I/O read or I/O write. It takes several clock cycles. The term comes from microprocessors such as the Intel 8085.
- **Instruction cycle**: All the machine cycles needed to fetch and execute one instruction.

```
Instruction cycle of LDA 2050H on the 8085 (4 machine cycles, 13 T-states)
|<------------------------------------------------------------------------>|
| Opcode fetch (M1) | Memory read (M2)  | Memory read (M3)  | Memory read (M4) |
| T1  T2  T3  T4    | T1  T2  T3        | T1  T2  T3        | T1  T2  T3       |
|  read opcode      |  address low byte |  address high byte|  data from 2050H |
```

| 8085 instruction | Machine cycles | T-states |
|------------------|----------------|----------|
| `MOV A, B` | Opcode fetch | 4 |
| `MVI A, 32H` | Opcode fetch, memory read | 4 + 3 = 7 |
| `ADD B` | Opcode fetch | 4 |
| `ADD M` | Opcode fetch, memory read | 4 + 3 = 7 |
| `LDA 2050H` | Opcode fetch, 3 memory reads | 4 + 3 + 3 + 3 = 13 |
| `STA 2050H` | Opcode fetch, 2 memory reads, memory write | 4 + 3 + 3 + 3 = 13 |

On the 8085 an opcode fetch normally takes 4 T-states and a memory read or write 3; a few instructions (such as `INX`, `PUSH` and `CALL`) use a 6-T-state opcode fetch.

So: instruction cycle ⊇ machine cycles ⊇ clock cycles.

## 🚀 The Instruction Cycle in Modern CPUs

```
Clock:      1      2      3      4      5      6      7
Instr 1:   IF     ID     EX     MEM    WB
Instr 2:          IF     ID     EX     MEM    WB
Instr 3:                 IF     ID     EX     MEM    WB
```

- **Pipelining** overlaps the phases of different instructions, so a new instruction can start every clock cycle even though each one still takes several cycles (see [Pipelining & Hazards](./pipelining-hazards.md)).
- **Superscalar, out-of-order cores** fetch and decode several instructions per cycle and execute them as soon as their operands are ready, but retire them in program order. CPI can drop below 1.
- **Precise interrupts**: Out-of-order cores still present the textbook model to software. When an interrupt is taken, every earlier instruction appears complete and no later one appears started.
- **Long instructions can be interrupted**: x86 `rep movsb` can take an interrupt between iterations; its progress is kept in RCX, RSI and RDI, so it resumes afterwards.
- **Exceptions inside an instruction**: A page fault is raised in the middle of an instruction. The OS handles it and the instruction is restarted from the beginning.

## 🧮 Solved Problems

### Problem 1: Execution Time of a Non-Pipelined CPU

A non-pipelined CPU runs at 500 MHz. Fetch takes 3 clock cycles and decode 1 cycle for every instruction. A memory-indirect operand adds an indirect cycle of 3 cycles. Execute takes 1 cycle for register ALU instructions and branches, and 4 cycles for loads and stores. The mix is 50% register ALU, 30% direct load/store, 10% indirect load, 10% branch. Find (a) the CPI, (b) the time for 1 million instructions and the MIPS rating, (c) the speedup if an instruction cache cuts fetch to 1 cycle.

```
Clock period = 1 / (500 x 10^6) = 2 ns

Cycles per class (fetch + decode + indirect + execute):
  Register ALU    : 3 + 1 + 0 + 1 =  5
  Direct ld/st    : 3 + 1 + 0 + 4 =  8
  Indirect load   : 3 + 1 + 3 + 4 = 11
  Branch          : 3 + 1 + 0 + 1 =  5

(a) CPI = 0.50 x 5 + 0.30 x 8 + 0.10 x 11 + 0.10 x 5
        = 2.5 + 2.4 + 1.1 + 0.5
        = 6.5

(b) Time per instruction = 6.5 x 2 ns = 13 ns
    Time for 10^6 instructions = 10^6 x 13 ns = 13 ms
    MIPS = 500 / 6.5 = 76.9

(c) Fetch drops from 3 to 1 cycle for every instruction:
    New CPI = 6.5 - 2 = 4.5
    Speedup = 6.5 / 4.5 = 1.44
```

### Problem 2: 8085 Program Timing

An 8085 runs at 3 MHz. How long does this sequence take?

```
Instruction      T-states
MVI A, 05H          7
MOV B, A            4
LDA 2050H          13
ADD B               4
STA 2051H          13
                  ----
Total              41 T-states

T-state = 1 / (3 x 10^6) s = 0.333 µs
Time    = 41 x 0.333 µs = 13.67 µs
```

### Problem 3: Memory References per Instruction

An accumulator machine has single-word instructions and no cache. 60% of instructions use a direct memory operand, 25% use only registers, and 15% use a memory-indirect operand. A memory access takes 50 ns. How many memory references does an average instruction make, and how much memory time does it need?

```
Direct operand   : 1 fetch + 1 operand              = 2 references
Register only    : 1 fetch                          = 1 reference
Indirect operand : 1 fetch + 1 address + 1 operand  = 3 references

Average = 0.60 x 2 + 0.25 x 1 + 0.15 x 3
        = 1.20 + 0.25 + 0.45
        = 1.9 references per instruction

Memory time = 1.9 x 50 ns = 95 ns per instruction
```

## 🎯 Interview Questions & Answers

### Q1: What are the phases of the instruction cycle?
**Answer:** The instruction cycle consists of fetch, decode, an optional indirect cycle, execute, and an interrupt check. Fetch reads the instruction at the address in the PC into the IR and advances the PC. Decode interprets the opcode and addressing mode. The indirect cycle, needed only for memory-indirect operands, reads the operand's effective address from memory. Execute performs the operation. Finally the CPU checks for a pending, enabled interrupt and, if there is one, saves the PC and jumps to the service routine. Textbooks group these differently, but the work is the same.

### Q2: What are the PC, IR, MAR and MDR used for?
**Answer:** The PC holds the address of the next instruction, the IR holds the instruction currently being executed, the MAR holds the address being sent to memory, and the MDR holds the data word being read from or written to memory. Memory communicates with the CPU only through MAR and MDR. During fetch, PC is copied to MAR, the instruction arrives in MDR and moves to IR, and the PC is incremented. During execute, MAR and MDR are reused for operand reads and writes. Stallings calls the MDR the MBR (memory buffer register).

### Q3: Write the micro-operations of the fetch cycle.
**Answer:** The fetch cycle takes three clock cycles:

```
t1: MAR ← PC
t2: MDR ← M[MAR],   PC ← PC + 1
t3: IR  ← MDR
```

The PC increment shares t2 with the memory read because they use different hardware; it may also go in t3, but not in t1, since MAR must first receive the old PC. On a byte-addressable machine with 4-byte instructions the increment is `PC ← PC + 4`.

### Q4: What is the difference between a clock cycle, a machine cycle and an instruction cycle?
**Answer:** A clock cycle is one period of the CPU clock, a machine cycle is one basic bus operation (opcode fetch, memory read, memory write, I/O read or write) made of several clock cycles, and an instruction cycle is all the machine cycles needed to fetch and execute one instruction. On the 8085, `LDA 2050H` has four machine cycles (an opcode fetch of 4 T-states and three memory reads of 3 T-states each), giving an instruction cycle of 13 clock cycles. In pipelined CPUs the distinction blurs because several instruction cycles overlap.

### Q5: When is the PC incremented, and what does a PC-relative branch offset get added to?
**Answer:** The PC is incremented during the fetch cycle, so while an instruction executes the PC already points to the next instruction. That is why many ISAs compute relative branches from the updated PC: x86 adds the offset to the address of the next instruction, and MIPS adds it to PC + 4. Not all do: RISC-V adds the offset to the address of the branch instruction itself, and 32-bit ARM reads the PC as the current instruction's address plus 8, a leftover of its original three-stage pipeline. In exam problems, use the convention the question states; if none is given, the textbook default is the updated PC.

### Q6: When does the CPU check for interrupts, and why not in the middle of an instruction?
**Answer:** The CPU checks for interrupts at the end of each instruction cycle, after execute and before the next fetch. At that point the machine state is clean: the instruction has completed, the PC points to the next one, and saving the PC and PSW is enough to resume correctly later. Stopping mid-instruction would leave partial results in internal registers that the ISA does not expose. Exceptions are handled differently: a page fault interrupts an instruction mid-way, and the instruction is restarted from the beginning, while long x86 string instructions are designed to be interruptible between iterations.

### Q7: A non-pipelined CPU at 1 GHz takes 4 cycles to fetch, 1 to decode and an average of 3 to execute. 20% of instructions use indirect addressing, which adds 4 cycles. How long do 2 million instructions take?
**Answer:** They take 17.6 ms.

```
Clock period = 1 / 10^9 = 1 ns
CPI = 4 + 1 + 3 + 0.20 x 4 = 8 + 0.8 = 8.8 cycles
Time per instruction = 8.8 x 1 ns = 8.8 ns
Total = 2 x 10^6 x 8.8 ns = 17.6 x 10^6 ns = 17.6 ms
```

### Q8: How many memory references does `ADD @X` (memory-indirect) make on an accumulator machine with single-word instructions?
**Answer:** It makes three memory references: one to fetch the instruction, one in the indirect cycle to read the effective address stored at X, and one to read the operand at that address. The result goes into the accumulator, so there is no write. With direct addressing (`ADD X`) the count is two, and with an immediate operand it is one, the instruction fetch only. If the instruction also wrote its result back to the operand's memory location, a fourth reference (the write) would be needed.

---
[← Back to Main Guide](./README.md) | [← Previous: Endianness](./endianness.md) | [Next: Cache Memory & Mapping Techniques →](./cache-memory.md)

**Related Topics:**

- [Addressing Modes](./addressing-modes.md) - How the effective address is formed and how many memory accesses it costs
- [Interrupts](./interrupts.md) - What happens in the interrupt cycle and the service routine
- [Pipelining & Hazards](./pipelining-hazards.md) - Overlapping the phases of many instructions
- [RISC vs CISC](./risc-vs-cisc.md) - Hardwired vs microprogrammed control and CPU time
- [Von Neumann vs Harvard Architecture](./von-neumann-vs-harvard.md) - Why instruction fetch and data access compete for memory
- [Cache Memory & Mapping Techniques](./cache-memory.md) - How caches shorten the fetch and operand cycles
