# Pipelining & Hazards

Pipelining overlaps the execution of instructions like an assembly line: while one instruction executes, the next is being decoded and the one after that fetched. It raises throughput, ideally to one instruction per cycle, without making any single instruction faster. Hazards are the situations that stop the next instruction from proceeding on time. Interviews ask about hazard types and their fixes; GATE asks speedup, stall and CPI numericals.

## 🎯 Core Concepts

- **Stage**: one step of instruction processing, taking one clock cycle.
- **Pipeline register (latch)**: storage between stages that holds an instruction's intermediate results. Its setup and propagation delay add to every cycle.
- **Pipeline depth (k)**: number of stages.
- **Cycle time**: the delay of the slowest stage plus the latch overhead.
- **Latency**: time for one instruction to pass through all stages. Pipelining does not reduce it.
- **Throughput**: instructions completed per unit time. Ideally one per cycle once the pipeline is full.
- **Hazard**: a condition that prevents the next instruction from executing in its scheduled cycle.
- **Stall (bubble)**: a cycle in which a stage does no useful work because an instruction is held back.
- **Flush (squash)**: discarding instructions already in the pipeline, for example after a mispredicted branch.

## 🏭 The Classic 5-Stage Pipeline

The textbook RISC pipeline (MIPS in Patterson and Hennessy) has five stages:

| Stage | Name | Work done |
|---|---|---|
| **IF** | Instruction fetch | Read the instruction at PC from the instruction cache; PC ← PC + 4 |
| **ID** | Instruction decode | Decode, read source registers, sign-extend the immediate |
| **EX** | Execute | ALU operation, or effective address for a load/store, or branch comparison |
| **MEM** | Memory access | Loads read the data cache; stores write it |
| **WB** | Write back | Write the result into the destination register |

Convention used below (as in Patterson and Hennessy): the register file is written in the first half of a cycle and read in the second half, so an instruction in ID can read a value written by an instruction in WB in the same cycle.

### Space-time diagram

Each row is an instruction; each column is a clock cycle.

```
Cycle:  1    2    3    4    5    6    7    8    9
I1      IF   ID   EX   MEM  WB
I2           IF   ID   EX   MEM  WB
I3                IF   ID   EX   MEM  WB
I4                     IF   ID   EX   MEM  WB
I5                          IF   ID   EX   MEM  WB
```

Many textbooks draw it the other way round, with stages as rows and instructions in the cells:

```
Cycle:  1    2    3    4    5    6    7    8    9
IF      I1   I2   I3   I4   I5
ID           I1   I2   I3   I4   I5
EX                I1   I2   I3   I4   I5
MEM                    I1   I2   I3   I4   I5
WB                          I1   I2   I3   I4   I5
```

The first instruction finishes after k = 5 cycles (filling the pipeline), and one more finishes every cycle after that: 5 instructions take 5 + 4 = 9 cycles instead of 25.

## 📐 Performance Formulas

For k stages, n instructions and cycle time tp, with no stalls:

```
Pipelined time        T_pipe = (k + n − 1) × tp

Non-pipelined time    T_seq  = n × tn         (tn = time for one instruction without pipelining)

Speedup               S = T_seq / T_pipe = n × tn / ((k + n − 1) × tp)

If tn = k × tp:       S = n·k / (k + n − 1)   ->  approaches k as n -> ∞

Efficiency            E = S / k = n / (k + n − 1)

Throughput            = n / ((k + n − 1) × tp)   ->  approaches 1 / tp
```

### Unequal stages and latch overhead

Real stages are not balanced, and each pipeline register adds a delay tl:

```
tp     = max(stage delays) + tl
tn     = sum of stage delays            (no latches in the non-pipelined design)
S_max  = tn / tp                        (as n -> ∞)
```

The slowest stage sets the clock for every stage. Speedup is therefore below k for four reasons: unbalanced stages, latch overhead, the k − 1 cycles to fill the pipeline, and hazards. Exam problems differ on whether the non-pipelined time is n × k × tp or n × (sum of stage delays), and on whether latch delay applies to it; use what the question states.

### With stalls

```
CPI_pipelined = Ideal CPI + Stall cycles per instruction = 1 + stalls per instruction

Speedup = (CPI_unpipelined × Cycle_unpipelined) / (CPI_pipelined × Cycle_pipelined)

If the stages are balanced, latch overhead is ignored and the unpipelined CPI is 1:
Speedup = Pipeline depth / (1 + Stall cycles per instruction)
```

## ⚠️ Pipeline Hazards

There are three kinds of hazard.

### 1. Structural hazards

Two instructions need the same hardware resource in the same cycle.

Example: with a single memory port, a load in MEM and a fetch in IF both need memory in the same cycle. One of them must wait.

Fixes:

- Separate instruction and data caches (a modified Harvard design; see [Von Neumann vs Harvard Architecture](./von-neumann-vs-harvard.md)).
- Duplicate or multi-port resources, such as a register file with two read ports and one write port.
- Pipeline a slow functional unit so it can accept a new operation every cycle.
- Otherwise, stall.

### 2. Data hazards

An instruction depends on the result of an earlier instruction that is still in the pipeline.

```
RAW (read after write) - true dependence
  I1: ADD R1, R2, R3      ; writes R1
  I2: SUB R4, R1, R5      ; reads R1, must see I1's result

WAR (write after read) - anti-dependence
  I1: SUB R4, R1, R5      ; reads R1
  I2: ADD R1, R2, R3      ; writes R1, must not overwrite it before I1 reads it

WAW (write after write) - output dependence
  I1: ADD R1, R2, R3      ; writes R1
  I2: MUL R1, R4, R5      ; writes R1, the final value must be I2's
```

In the classic 5-stage in-order pipeline only **RAW** hazards occur. Every instruction reads registers in ID (stage 2) and writes in WB (stage 5), in program order, so a later instruction can never write before an earlier one reads (WAR) or writes (WAW). WAR and WAW hazards appear when instructions can complete out of order: multi-cycle floating-point units with different latencies, or out-of-order execution. They are *name* dependences, caused by reusing a register name, and **register renaming** removes them. RAW is a true data dependence; it can only be waited for or shortened.

### Stalls (interlocks)

Without any other help, the hardware detects the dependence in ID and holds the dependent instruction there until the value is written. In the diagrams below, a repeated stage name means the instruction is stalled in that stage.

```
Cycle:         1    2    3    4    5    6    7    8
ADD R1,R2,R3   IF   ID   EX   MEM  WB
SUB R4,R1,R5        IF   ID   ID   ID   EX   MEM  WB
                         (2 stalls: R1 is written in cycle 5, read in the second half of cycle 5)
```

### Forwarding (bypassing)

The result of ADD exists at the end of its EX stage (cycle 3), long before WB. Forwarding paths send it straight from the pipeline registers to the ALU inputs:

```
 ID/EX --> [ MUX ] --> ALU --> [ EX/MEM ] --> [ MEM/WB ] --> register file
             ^ ^                    |              |
             | +-- EX/MEM result ---+              |
             +------- MEM/WB result ---------------+
```

```
Cycle:         1    2    3    4    5    6
ADD R1,R2,R3   IF   ID   EX   MEM  WB
SUB R4,R1,R5        IF   ID   EX   MEM  WB
                              ^ R1 forwarded from the EX/MEM register: no stall
```

### The load-use hazard

Forwarding cannot remove every stall. A load has its data only at the end of MEM, but the next instruction needs it at the start of EX, which is the same cycle. One stall remains:

```
Cycle:         1    2    3    4    5    6    7
LW  R1,0(R2)   IF   ID   EX   MEM  WB
SUB R4,R1,R5        IF   ID   ID   EX   MEM  WB
                                   ^ 1 stall, then R1 forwarded from the MEM/WB register
```

Compilers reduce load-use stalls by scheduling an independent instruction between the load and its use.

### Stall count by distance

Distance 1 means the consumer immediately follows the producer.

| Distance to the dependent instruction | No forwarding | Forwarding, ALU producer | Forwarding, load producer |
|---|---|---|---|
| 1 | 2 stalls | 0 | 1 stall |
| 2 | 1 stall | 0 | 0 |
| 3 or more | 0 | 0 | 0 |

If the register file cannot write and read in the same cycle, add one stall to each entry in the "no forwarding" column (3, 2, 1).

### 3. Control hazards

The pipeline must fetch the next instruction before it knows whether a branch is taken, or where it goes. If the outcome and target are known at the end of stage s (counting IF as stage 1), then s − 1 instructions have already been fetched after the branch, and stalling costs s − 1 cycles:

| Branch resolved in | Penalty if the pipeline stalls or flushes |
|---|---|
| ID (stage 2) | 1 cycle |
| EX (stage 3) | 2 cycles |
| MEM (stage 4), as in the original MIPS pipeline | 3 cycles |

```
Cycle:         1    2    3    4    5    6    7    8    9
BEQ R1,R2,L    IF   ID   EX   MEM  WB
next (i+1)          IF   ID   EX                         <- flushed
next (i+2)               IF   ID                         <- flushed
next (i+3)                    IF                         <- flushed
L: target                          IF   ID   EX   MEM  WB
                    (branch taken, resolved in MEM: 3-cycle penalty)
```

Patterson and Hennessy move the comparison and target calculation into ID, cutting the penalty to 1 cycle.

### Handling branches

- **Stall (freeze)**: stop fetching until the branch resolves. Every branch pays the full penalty.
- **Predict not taken**: keep fetching the sequential instructions. If the branch is not taken, nothing is lost; if it is taken, flush the wrong-path instructions and fetch the target. Only taken branches pay.
- **Predict taken**: fetch from the target immediately. This needs the target address early, which a branch target buffer provides; otherwise the target is known only in ID.
- **Delayed branch**: the instruction after the branch (the *delay slot*) always executes, whatever the outcome. The compiler fills the slot with a useful instruction from before the branch, from the target, or from the fall-through path, or with a NOP if none is safe. MIPS, SPARC and PA-RISC used one delay slot. Newer ISAs such as ARMv8 (AArch64) and RISC-V have none: the slot ties the ISA to one pipeline design, and deep or superscalar pipelines would need many slots to hide their penalty.
- **Dynamic branch prediction**: hardware predicts each branch from its past behaviour.
  - A *branch history table* (BHT), indexed by low bits of the branch address, holds a 1-bit or 2-bit counter per entry.
  - A *branch target buffer* (BTB) caches the target address, so a predicted-taken branch costs nothing in the fetch stage.
  - A *return address stack* predicts the targets of function returns.
  - *Correlating* (global history) and *tournament* predictors combine the history of recent branches with the branch's own history. Modern high-performance cores use much larger multi-table predictors built on the same ideas.

### The 2-bit saturating counter

```
State:     00 (strong not taken)  01 (weak not taken)  10 (weak taken)  11 (strong taken)
Predict:   not taken              not taken            taken            taken

On taken:      00 -> 01 -> 10 -> 11 -> 11 (stays)
On not taken:  11 -> 10 -> 01 -> 00 -> 00 (stays)
```

A strongly biased branch must be mispredicted twice in a row before the prediction flips. For a loop branch that is taken 9 times and then falls through once, each time the loop runs:

- A **1-bit** predictor mispredicts twice: at the loop exit, and again on the first iteration of the next run (it remembers "not taken"). Accuracy: 8/10 = 80%.
- A **2-bit** predictor mispredicts only at the exit, because one not-taken outcome moves it from strong to weak taken, which still predicts taken. Accuracy: 9/10 = 90%.

Some textbooks draw a variant in which a misprediction in a weak state jumps straight to the strong state on the other side. Both versions need two consecutive mispredictions to flip a strong prediction.

### CPI with stalls

```
CPI = 1 + Σ (frequency of event × stall cycles per event)

Branches: CPI = 1 + branch frequency × misprediction rate × misprediction penalty
```

## ⚖️ Comparisons

### Hazard types

| Hazard | Cause | Example | Main fixes |
|---|---|---|---|
| Structural | Two instructions need one resource | Single memory for IF and MEM | Split I/D caches, duplicate resources, stall |
| Data (RAW) | Consumer needs a value not yet written | ADD R1 then SUB uses R1 | Forwarding, stalls, compiler scheduling |
| Data (WAR, WAW) | Reuse of a register name with out-of-order completion | Long FP operation writes R1 after a later write | Register renaming, in-order write-back |
| Control | Next PC unknown until the branch resolves | BEQ | Early resolution, prediction, delayed branch |

### Branch handling strategies

| Strategy | Who decides | Penalty paid on | Notes |
|---|---|---|---|
| Stall | Hardware | Every branch | Simplest, slowest |
| Predict not taken | Hardware (static) | Taken branches | Needs a flush mechanism |
| Predict taken | Hardware (static) | Not-taken branches | Needs the target early (BTB) |
| Delayed branch | Compiler | Slots filled with NOPs | Exposes the pipeline in the ISA |
| Dynamic prediction | Hardware (learns) | Mispredictions only | Standard in modern processors |

## 🧮 Solved Problems

### Problem 1: Speedup, efficiency and throughput

A 5-stage pipeline has equal stages of 10 ns. Ignore latch delay. Find the speedup, efficiency and throughput for 100 instructions.

```
Non-pipelined: each instruction takes 5 × 10 = 50 ns
T_seq  = 100 × 50 = 5000 ns
T_pipe = (5 + 100 − 1) × 10 = 104 × 10 = 1040 ns

Speedup    = 5000 / 1040 ≈ 4.81
Efficiency = 4.81 / 5 = 100 / 104 ≈ 0.96 (96%)
Throughput = 100 instructions / 1040 ns ≈ 0.0962 per ns ≈ 96.2 million instructions/s
```

**Answer:** speedup 4.81, efficiency 96%, throughput about 96.2 MIPS. As n grows, the speedup approaches 5.

### Problem 2: Unequal stages with latch delay

A 4-stage pipeline has stage delays of 60, 50, 90 and 80 ns, and each pipeline register adds 10 ns. Find the speedup for 1000 instructions over a non-pipelined design with no latches.

```
Cycle time tp = max(60, 50, 90, 80) + 10 = 100 ns
Non-pipelined time per instruction = 60 + 50 + 90 + 80 = 280 ns

T_seq  = 1000 × 280 = 280,000 ns
T_pipe = (4 + 1000 − 1) × 100 = 1003 × 100 = 100,300 ns
Speedup = 280,000 / 100,300 ≈ 2.79
Limit as n -> ∞: 280 / 100 = 2.8
```

If the 90 ns stage is split into two 45 ns stages, the slowest stage is now 80 ns, so tp = 90 ns and the limit becomes 280 / 90 ≈ 3.11.

**Answer:** about 2.79, well below 4, because the 90 ns stage and the 10 ns latch set the clock for every stage.

### Problem 3: Counting data-hazard stalls

Find the cycles needed for this sequence on the 5-stage pipeline, (a) without forwarding and (b) with full forwarding.

```
LW  R1, 0(R2)
ADD R3, R1, R4     ; uses R1 (load-use)
SUB R5, R3, R6     ; uses R3
SW  R5, 4(R2)      ; uses R5
```

Without stalls, 4 instructions take 5 + 3 = 8 cycles.

**(a) No forwarding.** Every dependence is at distance 1, so each costs 2 stalls:

```
Cycle:         1    2    3    4    5    6    7    8    9    10   11   12   13   14
LW  R1,0(R2)   IF   ID   EX   MEM  WB
ADD R3,R1,R4        IF   ID   ID   ID   EX   MEM  WB
SUB R5,R3,R6             IF   IF   IF   ID   ID   ID   EX   MEM  WB
SW  R5,4(R2)                            IF   IF   IF   ID   ID   ID   EX   MEM  WB
```

Total = 8 + 3 × 2 = 14 cycles.

**(b) Full forwarding.** Only the load-use dependence stalls, for 1 cycle:

```
Cycle:         1    2    3    4    5    6    7    8    9
LW  R1,0(R2)   IF   ID   EX   MEM  WB
ADD R3,R1,R4        IF   ID   ID   EX   MEM  WB
SUB R5,R3,R6             IF   IF   ID   EX   MEM  WB
SW  R5,4(R2)                       IF   ID   EX   MEM  WB
```

R1 is forwarded from MEM/WB to ADD's EX in cycle 5; R3 from EX/MEM to SUB's EX in cycle 6; R5 from EX/MEM to SW's EX in cycle 7.

**Answer:** 14 cycles without forwarding, 9 cycles with forwarding.

### Problem 4: Branch handling and CPI

20% of instructions are branches, and 60% of branches are taken. The ideal CPI is 1. Compare branch strategies.

```
(a) Stall on every branch, resolved in MEM (penalty 3):
    CPI = 1 + 0.20 × 3 = 1.60

(b) Predict not taken, resolved in MEM (penalty 3 on taken branches):
    CPI = 1 + 0.20 × 0.60 × 3 = 1 + 0.36 = 1.36

(c) Predict not taken, resolved in ID (penalty 1):
    CPI = 1 + 0.20 × 0.60 × 1 = 1.12

(d) Dynamic predictor with a BTB, 90% accurate, 3-cycle misprediction penalty:
    CPI = 1 + 0.20 × 0.10 × 3 = 1.06

(e) Delayed branch with one slot, resolved in ID; the compiler fills 80% of slots usefully:
    CPI = 1 + 0.20 × 0.20 × 1 = 1.04
```

Predict-not-taken is 1.60 / 1.36 ≈ 1.18 times faster than stalling. Against a balanced, non-pipelined design, the 5-stage pipeline's speedup is 5 / 1.60 = 3.125 with stalling and 5 / 1.36 ≈ 3.68 with predict-not-taken.

**Answer:** CPI = 1.60, 1.36, 1.12, 1.06 and 1.04.

### Problem 5: Combined CPI and execution time

On a 5-stage pipeline with forwarding, 25% of instructions are loads, and 40% of loads are immediately followed by an instruction that uses the loaded value. 15% of instructions are branches, the predictor mispredicts 20% of them, and a misprediction costs 2 cycles. Find the CPI and the time for 10^9 instructions at 2 GHz.

```
Load-use stalls = 0.25 × 0.40 × 1 = 0.10 cycles per instruction
Branch stalls   = 0.15 × 0.20 × 2 = 0.06 cycles per instruction
CPI             = 1 + 0.10 + 0.06 = 1.16

Time = IC × CPI × cycle time = 10^9 × 1.16 × 0.5 ns = 0.58 s
```

**Answer:** CPI = 1.16, execution time 0.58 s.

## 🎯 Interview Questions & Answers

### Q1: Does pipelining reduce the time taken by a single instruction?
**Answer:** No. Pipelining improves throughput, not latency. Each instruction still passes through every stage, and its latency usually rises slightly, because every stage takes as long as the slowest stage and the pipeline registers add delay. The gain comes from overlap: once the pipeline is full, one instruction completes every cycle. In Problem 2 one instruction takes 4 × 100 = 400 ns pipelined against 280 ns non-pipelined, yet the pipeline still runs a long program about 2.8 times faster.

### Q2: Which data hazards can occur in the classic 5-stage pipeline: RAW, WAR or WAW?
**Answer:** Only RAW. All instructions read registers in ID (stage 2) and write them in WB (stage 5), in program order, so a later instruction can never write a register before an earlier one has read it (WAR) or written it (WAW). WAR and WAW appear only when instructions complete out of order, as with multi-cycle floating-point units or out-of-order execution. They are name dependences, removed by register renaming. RAW is a true dependence: the hardware can only forward the value or stall.

### Q3: What is forwarding, and why can't it remove the load-use stall?
**Answer:** Forwarding (bypassing) sends a result from a pipeline register straight to the ALU input of a later instruction, instead of waiting for it to be written to the register file. An ALU result is ready at the end of EX, in time for the next instruction's EX, so no stall is needed. A load's data is ready only at the end of MEM, while the next instruction needs it at the start of EX in that same cycle. Forwarding cannot send a value back in time, so one stall remains unless the compiler places an independent instruction between the load and its use.

### Q4: Why is the real speedup of a k-stage pipeline less than k?
**Answer:** Because the ideal speedup assumes perfectly balanced stages, no overhead, an endless stream of instructions and no hazards. In practice the slowest stage sets the cycle time for all stages, every pipeline register adds latch delay, the first instruction needs k − 1 cycles to fill the pipeline (so S = nk / (k + n − 1) for finite n), and structural, data and control hazards insert stalls. Speedup with stalls is depth / (1 + stalls per instruction).

### Q5: Compare the ways of handling branches. Why did newer ISAs drop delayed branches?
**Answer:** Stalling is simplest but costs the full penalty on every branch; predict-not-taken costs it only on taken branches; dynamic prediction costs it only on mispredictions; and a delayed branch hides the penalty by always executing the next instruction. Delayed branches work well for a short, single-issue pipeline with one slot to fill. But the slot is part of the ISA, so it fixes one pipeline design forever, and deeper or superscalar pipelines would need many slots, which compilers cannot fill. Accurate dynamic prediction made the slots unnecessary, so ISAs such as AArch64 and RISC-V have none.

### Q6: A program has 25% branches, 70% of them taken, on a pipeline that resolves branches in EX. What is the CPI with predict-not-taken, and how much better is it than stalling?
**Answer:** CPI = 1.35 with predict-not-taken, against 1.50 with stalling, so predict-not-taken is about 11% faster.

```
Resolved in EX (stage 3)  ->  penalty = 3 − 1 = 2 cycles

Stall on every branch:  CPI = 1 + 0.25 × 2        = 1.50
Predict not taken:      CPI = 1 + 0.25 × 0.70 × 2 = 1 + 0.35 = 1.35

Speedup = 1.50 / 1.35 ≈ 1.11
```

### Q7: Why is a 2-bit branch predictor better than a 1-bit predictor for loops?
**Answer:** Because a 2-bit predictor needs two consecutive mispredictions to change its prediction, so a single unusual outcome does not flip it. A loop branch is taken on every iteration except the last. A 1-bit predictor mispredicts at the loop exit and then again on the first iteration of the next run, because it remembered "not taken". A 2-bit counter only drops from strongly to weakly taken at the exit and still predicts taken next time, so it mispredicts once per run. For a 10-iteration loop that is 90% accuracy instead of 80%.

### Q8: Is a deeper pipeline always faster?
**Answer:** No. Splitting the work into more stages allows a faster clock, but each extra stage adds latch overhead, which becomes a larger share of a shorter cycle. Deeper pipelines also raise the branch misprediction penalty (more instructions to flush) and the number of stall cycles for each dependence, so CPI rises. Beyond some depth the higher CPI and power outweigh the faster clock. Intel's Pentium 4 went to 20 and later 31 stages to reach high clock rates; its successor, the Core microarchitecture, went back to a much shorter pipeline.

---
[← Back to Main Guide](./README.md) | [← Previous: Memory Types (RAM & ROM)](./memory-types.md) | [Next: Addressing Modes →](./addressing-modes.md)

**Related Topics:**

- [Instruction Cycle](./instruction-cycle.md) - The fetch-decode-execute steps that the pipeline overlaps
- [RISC vs CISC](./risc-vs-cisc.md) - Why simple, fixed-length instructions pipeline well
- [Von Neumann vs Harvard Architecture](./von-neumann-vs-harvard.md) - Split instruction and data paths remove a structural hazard
- [Cache Performance](./cache-performance.md) - Memory stall cycles add to the pipeline CPI
- [Interrupts](./interrupts.md) - Precise exceptions in a pipelined processor
