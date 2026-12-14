# Interrupts

An interrupt is a signal that makes the processor suspend the current program, run a handler for some event, and then resume where it left off. Interrupts let devices get the CPU's attention without the CPU constantly checking on them, and they are how the operating system regains control through timers, system calls and errors. Interviews ask about the kinds of interrupts and exceptions, the exact handling sequence, priority schemes and the trade-off against polling.

## 🎯 Core Concepts

- **Interrupt request (IRQ)**: the signal a device raises to ask for service.
- **Interrupt service routine (ISR)** or **interrupt handler**: the code that runs in response.
- **Interrupt vector**: a number that identifies the interrupt source; it indexes the vector table.
- **Interrupt vector table (IVT)**: a table mapping each vector to the address of its handler.
- **Context**: the processor state that must be saved and restored so the interrupted program can resume (PC, flags, registers).
- **Masking**: temporarily disabling an interrupt, either all maskable interrupts (a CPU flag) or one line (a mask register in the interrupt controller).
- **Interrupt latency**: time from the interrupt request to the first instruction of the handler.
- **Synchronous vs asynchronous**: a synchronous event is caused by the instruction being executed and happens at the same point every run; an asynchronous one comes from outside and can arrive at any time.

## 🧭 Types of Interrupts

### Hardware interrupts

Raised by devices outside the CPU (disk controller, network card, keyboard, timer) on an interrupt line or, for PCI Express devices, as a message. They are **asynchronous**: unrelated to the instruction being executed. The **timer interrupt** is the one the OS depends on most, because it lets the scheduler preempt a running process (see [CPU Scheduling](./cpu-scheduling.md)).

### Software interrupts

Raised deliberately by an instruction, almost always to request a service from the operating system (a system call). Examples: `INT n` on x86 (32-bit Linux used `int 0x80` for system calls), `SVC` on ARM, `ECALL` on RISC-V. 64-bit x86 systems use the faster `SYSCALL` instruction, which enters the kernel without going through the interrupt table. Software interrupts are **synchronous**.

### Exceptions

Raised by the CPU itself when an instruction cannot complete normally. They are **synchronous**. Intel's classification, used in most textbooks, splits them by where execution resumes:

| Class | When reported | Saved return address | Restartable? | x86 examples |
|---|---|---|---|---|
| **Fault** | Before the faulting instruction completes | The faulting instruction, which runs again after the handler fixes the cause | Yes | Page fault (vector 14), general protection (13), divide error (0), invalid opcode (6) |
| **Trap** | After the trapping instruction completes | The next instruction | Yes, continues after it | Breakpoint `INT3` (3), overflow `INTO` (4); `INT n` returns the same way |
| **Abort** | When a severe error is detected; the exact instruction may be unknown | Not reliable | No, the program (or system) is terminated | Double fault (8), machine check (18) |

A page fault must be a fault, not a trap: after the OS loads the page, the same load or store has to execute again. See [Virtual Memory](./virtual-memory.md).

**Terminology differs between sources.** Silberschatz calls any software-generated interrupt, whether an error or a system call, a *trap*. ARM uses *exception* as the umbrella term that includes IRQs. RISC-V uses *trap* as the umbrella term for both exceptions and interrupts. In an interview, define the terms you use.

### Maskable vs non-maskable

- **Maskable interrupts** can be disabled by software. On x86, the IF flag (set and cleared by `STI` and `CLI`) controls them. Kernels mask interrupts briefly to protect short critical sections.
- **Non-maskable interrupts (NMI)** cannot be disabled by the ordinary mask. They report events that must not be ignored: hardware errors such as memory parity errors, watchdog timers that detect a hung system, and debugging or profiling. On x86 the NMI uses vector 2.

Exceptions are not maskable either; a divide by zero cannot be postponed.

### Vectored vs non-vectored

- **Vectored**: the interrupt source supplies its vector number (or has a fixed address), and the CPU jumps straight to the right handler.
- **Non-vectored**: all interrupts go to one fixed handler address, and the handler must poll the devices to find out which one interrupted. Simpler hardware, slower response.

The Intel 8085, common in university syllabi, has both kinds:

| Interrupt | Maskable | Vectored | Vector address | Trigger | Priority |
|---|---|---|---|---|---|
| TRAP | No | Yes | 0024H | Edge and level | 1 (highest) |
| RST 7.5 | Yes | Yes | 003CH | Rising edge | 2 |
| RST 6.5 | Yes | Yes | 0034H | Level | 3 |
| RST 5.5 | Yes | Yes | 002CH | Level | 4 |
| INTR | Yes | No (the device places an RST or CALL opcode on the data bus) | — | Level | 5 (lowest) |

## 📋 The Interrupt Vector Table

The vector table maps each vector number to its handler.

- **x86 real mode**: the IVT sits at physical address 0. It has 256 entries of 4 bytes (segment:offset), so it occupies 1 KB.
- **x86 protected and long mode**: the **interrupt descriptor table (IDT)** can be anywhere in memory; the IDTR register holds its address. Each of the 256 entries is a gate descriptor (8 bytes in 32-bit mode, 16 bytes in 64-bit mode) holding the handler address and the privilege rules. Vectors 0–31 are reserved for architecture-defined exceptions and the NMI; vectors 32–255 are for external interrupts and `INT n`.
- **ARM and RISC-V**: a vector base register (`VBAR` on ARMv8-A, `mtvec`/`stvec` on RISC-V) points to the exception vectors or to a single handler entry point.

## 🔄 The Interrupt Handling Sequence

```
   main program                                    interrupt service routine
   ------------                                    -------------------------
   instruction k-1
   instruction k        <- IRQ arrives while k executes
   (k completes)
        |  hardware: save PC (address of k+1) and flags,
        |            switch to kernel mode, mask interrupts,
        |            PC <- handler address from vector table
        +------------------------------------->   save the registers it will use
                                                  service the device
                                                  clear the request, send EOI
                                                  restore the registers
        <--------------------------------------   return-from-interrupt instruction
        |  hardware: restore PC and flags (interrupts re-enabled)
   instruction k+1
```

Step by step:

1. **The device raises an interrupt request**, through the interrupt controller.
2. **The CPU finishes the current instruction.** Interrupts are checked between instructions, at the end of the [instruction cycle](./instruction-cycle.md), so the saved state is clean. Long instructions may be interruptible part-way: x86 `REP MOVS` can be interrupted between iterations and resumed.
3. **The CPU checks that the interrupt is enabled** and of high enough priority, then acknowledges it and obtains the vector number.
4. **Hardware saves the minimum state**: at least the PC and the flags/status register, usually on the kernel stack. It switches to kernel (supervisor) mode and disables further maskable interrupts, or raises the current priority level.
5. **The PC is loaded from the vector table**, and the ISR starts.
6. **The ISR saves any other registers it will use** (the software part of the context save).
7. **The ISR services the device**: reads its status, moves data, clears the device's request, and sends an end-of-interrupt (EOI) to the interrupt controller.
8. **The ISR restores the saved registers.**
9. **A return-from-interrupt instruction** (`IRET` on x86, `ERET` on ARMv8, `MRET`/`SRET` on RISC-V, `RETI` on the 8051) restores the PC and flags and re-enables interrupts. If the ISR made a higher-priority thread runnable, the OS may run the scheduler before returning, so a different process may resume.

An interrupt only switches to kernel mode and back; it is not a full process context switch unless the scheduler picks another process.

### Precise exceptions in a pipeline

In a [pipelined processor](./pipelining-hazards.md) several instructions are in flight at once. An exception is **precise** if every instruction before the faulting one has completed, none after it has changed any state, and the saved PC identifies the faulting instruction. Pipelines achieve this by recording an exception when it is detected but acting on it only when the instruction reaches the commit point, in program order, and flushing the instructions behind it. Out-of-order processors use the reorder buffer for the same purpose. Without precise exceptions, demand paging would be impractical, because a faulting instruction could not simply be restarted.

## 🚦 Interrupt Priority

When several devices request service at once, the system must pick one.

### Software polling

A single handler checks each device's status register in a fixed order; the order is the priority. Flexible, but slow with many devices.

### Daisy chaining

```
             INTR (shared line: any device can raise it)
     +-----------------+-----------------+-----------------+
     |                 |                 |                 |
 +-------+  INTA   +----------+      +----------+      +----------+
 |  CPU  |-------->| Device 1 |----->| Device 2 |----->| Device 3 |
 +-------+         +----------+      +----------+      +----------+
                   highest priority                    lowest priority
```

The CPU's acknowledge signal (INTA) passes from device to device. A device with a pending request keeps the acknowledge and puts its vector on the data bus; a device without one passes it on. Priority is fixed by position: the device nearest the CPU wins.

- **Advantages**: simple, cheap, needs few lines, easy to extend.
- **Disadvantages**: priority is fixed by wiring; devices far down the chain can starve; the acknowledge delay grows with chain length; a failed device can break the chain.

### Parallel priority and interrupt controllers

Each device has its own request line into a priority encoder, which selects the highest-priority active request and generates its vector. A mask register can disable individual lines.

- **Intel 8259A PIC (programmable interrupt controller)**: 8 request inputs, cascadable to 64 (one master plus eight slaves). It has an interrupt request register (IRR), an in-service register (ISR) and an interrupt mask register (IMR), supports fixed and rotating priority, supplies the vector to the CPU, and needs an EOI command at the end of each handler.
- **APIC (advanced PIC)** on modern x86: a **local APIC** in each core (with its own timer) and one or more **I/O APICs** that route device interrupts to chosen cores. It supports **inter-processor interrupts (IPIs)**, used for TLB shootdowns and to wake other cores.
- **MSI/MSI-X (message-signalled interrupts)**: PCI Express devices signal an interrupt by writing to a special address instead of using a dedicated wire. MSI-X allows many vectors per device, for example one per network queue, each steered to a different core.
- **ARM GIC (generic interrupt controller)** plays the same role on ARM systems.

### Nested interrupts

With nesting, a higher-priority interrupt can preempt a running lower-priority ISR. The ISR re-enables interrupts (or the controller allows only higher priorities through), and the context of the first ISR is saved on the stack like that of any interrupted code.

- **Benefit**: urgent events get low latency even while a slow ISR runs.
- **Costs**: more stack space, harder reasoning about shared data, and the possibility of deep nesting under heavy load.

ARM Cortex-M microcontrollers support priority-based nesting in hardware through the NVIC. Linux, by contrast, runs hard-interrupt handlers with interrupts disabled on the local CPU and keeps them short, moving the rest of the work to bottom halves.

## ⏲️ Interrupt Latency

Interrupt latency is the time from the request to the first instruction of the handler. It includes:

- waiting for the current instruction to finish (the longest instruction sets the worst case),
- any period in which interrupts are disabled, such as a kernel critical section (often the largest term),
- time spent in an ISR of equal or higher priority that is already running,
- synchronizing the request to the CPU clock, flushing the pipeline, saving state and fetching the vector.

Real-time systems care about the **worst-case** latency, not the average, which is why they keep interrupt-disabled sections short and bounded. Interrupt latency plus the handler's own run time gives the **response time** to the event.

## ⚖️ Interrupts vs Polling

| Aspect | Polling | Interrupts |
|---|---|---|
| How the CPU learns of an event | Repeatedly reads a device status register | The device signals the CPU |
| CPU cost when nothing happens | Wasted on empty polls | None |
| Cost per event | Low: no mode switch or state save | Higher: state save and restore, pipeline flush, cache and TLB disturbance |
| Latency | Up to one polling interval | Short, plus the entry overhead |
| Suits | Very frequent, predictable events, or a dedicated core that must react fastest | Rare or irregular events |
| Examples | Linux NAPI under heavy network load, DPDK and SPDK user-space drivers, simple embedded loops | Keyboard, mouse, disk completion, timer |

At low event rates interrupts win, because polling burns cycles finding nothing. At very high rates the fixed cost of each interrupt dominates, and the system can spend all its time entering and leaving handlers without completing any useful work (*receive livelock*). Practical systems combine both:

- **Interrupt coalescing (moderation)**: the device raises one interrupt per batch of events or per time window.
- **Linux NAPI**: the first packet raises an interrupt; the driver then disables the device's receive interrupt and polls until the queue is empty, then re-enables it.
- **DMA**: the device moves a whole block and interrupts once at the end, instead of once per byte or word. See [I/O Techniques](./io-techniques.md).

## 🐧 Top Halves and Bottom Halves

ISRs run with at least their own interrupt line masked, outside any process. They must finish quickly and must not sleep, because there is no process context to put to sleep and other interrupts are being held back. Modern kernels therefore split interrupt handling in two:

- **Top half** (the hard-IRQ handler): runs immediately in interrupt context. It acknowledges the device, copies out anything urgent, schedules the remaining work and returns.
- **Bottom half**: runs later with interrupts enabled and does the bulk of the processing.

| Linux mechanism | Context | Can sleep? | Notes |
|---|---|---|---|
| Softirqs | Interrupt context (after hard IRQs, or in `ksoftirqd` threads under load) | No | Fixed set, used by networking and block I/O; the same softirq can run on several CPUs at once |
| Tasklets | Built on softirqs | No | Older mechanism; recent kernels offer BH workqueues as their replacement |
| Workqueues | Kernel threads (process context) | Yes | For deferred work that may block |
| Threaded IRQs | A dedicated kernel thread per handler (`request_threaded_irq`) | Yes | Top half only wakes the thread |

Windows uses the same split: an ISR queues a **deferred procedure call (DPC)** for the remaining work.

## 🧮 Solved Problems

### Problem 1: Interrupt overhead at different event rates

A 2 GHz CPU spends 2,000 cycles on each interrupt (entry, handler and exit). Find the fraction of CPU time spent on interrupts for (a) a keyboard with 100 interrupts/s, (b) a 1 Gb/s network link with 1500-byte frames and one interrupt per frame, (c) the same at 10 Gb/s, and (d) the 10 Gb/s link with one interrupt per 32 frames.

```
CPU cycles per second = 2 × 10^9

(a) 100 × 2,000 = 2 × 10^5 cycles/s       ->  2 × 10^5 / 2 × 10^9  = 0.01%

(b) Frames/s = 10^9 / (1500 × 8) = 83,333
    83,333 × 2,000 = 1.67 × 10^8 cycles/s  ->  1.67 × 10^8 / 2 × 10^9 ≈ 8.3%

(c) Frames/s = 10^10 / 12,000 = 833,333
    833,333 × 2,000 = 1.67 × 10^9 cycles/s ->  ≈ 83.3%

(d) Interrupts/s = 833,333 / 32 ≈ 26,042
    26,042 × 2,000 ≈ 5.2 × 10^7 cycles/s   ->  ≈ 2.6%
```

**Answer:** 0.01%, 8.3%, 83.3% and 2.6%. These figures count only the interrupt overhead; processing each packet costs extra. This is why fast network cards use interrupt coalescing and NAPI-style polling.

### Problem 2: Polling vs interrupts

A 1 GHz CPU spends 200 cycles per poll and 1,000 cycles per interrupt. Device X produces 1,000 events/s but must be polled 10,000 times/s to meet its latency target. Device Y produces 500,000 events/s, and every poll finds data. Which method costs less for each device?

```
CPU cycles per second = 10^9

Device X
  Polling:    10,000 × 200   = 2 × 10^6 cycles/s  ->  0.2%
  Interrupts:  1,000 × 1,000 = 1 × 10^6 cycles/s  ->  0.1%

Device Y
  Polling:    500,000 × 200   = 1 × 10^8 cycles/s ->  10%
  Interrupts: 500,000 × 1,000 = 5 × 10^8 cycles/s ->  50%
```

**Answer:** interrupts cost less for device X (0.1% against 0.2%); polling costs less for device Y (10% against 50%). The crossover comes where event rate × interrupt cost equals poll rate × poll cost.

### Problem 3: Worst-case interrupt latency

A microcontroller runs at 100 MHz (10 ns per cycle). Interrupts can be disabled for at most 2 µs. The longest instruction needs up to 12 more cycles to finish, and hardware entry (saving state and fetching the vector) takes 12 cycles. Find the worst-case latency. What if an ISR of equal or higher priority that runs for 5 µs may already be active?

```
Interrupts disabled:          2,000 ns
Finish current instruction:   12 × 10 = 120 ns
Hardware entry:               12 × 10 = 120 ns
Worst-case latency          = 2,000 + 120 + 120 = 2,240 ns = 2.24 µs

With a 5 µs ISR already running:  2.24 + 5 = 7.24 µs
```

**Answer:** 2.24 µs, or 7.24 µs if the device may have to wait for another ISR. The interrupt-disabled period and other ISRs dominate, not the hardware.

### Problem 4: Maximum interrupt rate

Each interrupt from a device takes 25 µs in total, including entry and exit. The system must keep at least 70% of the CPU for other work. What is the highest interrupt rate it can accept?

```
CPU time available for interrupts = 30% = 0.3 s per second
Maximum rate = 0.3 / 25 µs = 0.3 / (25 × 10^-6) = 12,000 interrupts/s
```

**Answer:** 12,000 interrupts per second. At 40,000 per second the CPU would do nothing else.

## 🎯 Interview Questions & Answers

### Q1: What is the difference between an interrupt, an exception and a trap?
**Answer:** An interrupt is an asynchronous signal from outside the running instruction stream, usually a device or timer; an exception is a synchronous event caused by the instruction being executed, such as a page fault or divide by zero. A trap is, depending on the source, either a type of exception that is reported after the instruction completes (Intel's usage, for example the `INT3` breakpoint), or any software-generated interrupt, including system calls (Silberschatz's usage). ARM uses "exception" and RISC-V uses "trap" as the umbrella term for everything. All of them transfer control to a handler through the vector table.

### Q2: What is the difference between a fault and a trap, and where does the saved return address point in each case?
**Answer:** A fault is reported before the faulting instruction completes, and the saved address points to that instruction, so it runs again after the handler fixes the cause. A trap is reported after the instruction completes, and the saved address points to the next instruction. A page fault is the classic fault: the OS loads the page and the same load or store is retried. A breakpoint (`INT3`) or system call instruction is a trap: execution continues after it. An abort, such as a machine check, is not restartable at all.

### Q3: What is the difference between maskable and non-maskable interrupts? Give uses of an NMI.
**Answer:** Maskable interrupts can be disabled by software, for example with `CLI` on x86, while non-maskable interrupts cannot be blocked by that mask. Kernels mask ordinary interrupts briefly to protect critical sections. NMIs are kept for events that must not be lost even then: hardware errors such as memory parity or bus errors, watchdog timers that detect a kernel stuck with interrupts disabled, and profiling or debugging that must sample code running with interrupts off. On the 8085, TRAP is the non-maskable input.

### Q4: What is the difference between vectored and non-vectored interrupts?
**Answer:** With a vectored interrupt, the source identifies itself with a vector number or a fixed address, and the CPU jumps straight to that source's handler. With a non-vectored interrupt, every request goes to one common handler, which must poll the devices to find which one interrupted. Vectored interrupts respond faster and scale better; non-vectored ones need simpler hardware. On the 8085, TRAP and RST 7.5, 6.5 and 5.5 are vectored, while INTR is non-vectored (the device must place an instruction on the data bus). Modern x86 and ARM interrupts are all vectored.

### Q5: Why does a CPU normally recognize interrupts only at the end of an instruction?
**Answer:** So that the saved state is consistent: every earlier instruction has fully completed, no later one has started, and the saved PC is exactly where to resume. If an instruction were stopped half-way, the processor would have to save and later restore its partial internal state. Instructions that take a long time are made interruptible at safe points instead: x86 `REP MOVS` can be interrupted between iterations, with the registers recording its progress. Exceptions are the opposite case: a fault happens during an instruction, which is why it is designed to be restarted from the beginning.

### Q6: When is polling better than interrupts?
**Answer:** Polling is better when events arrive so often that the fixed cost of each interrupt would dominate, or when a core can be dedicated to reacting as fast as possible. Each interrupt pays for a state save, a pipeline flush and cache disturbance; when a poll almost always finds work, it costs less (Problem 2: 10% against 50% of the CPU). At very high rates interrupts can even cause receive livelock. That is why Linux NAPI switches network drivers to polling under load, and user-space frameworks such as DPDK and SPDK poll continuously. For rare or unpredictable events, interrupts win, because polling wastes cycles finding nothing.

### Q7: Why must interrupt handlers be short, and what are top and bottom halves?
**Answer:** Handlers must be short because while one runs, its interrupt line (and often all interrupts on that CPU) is masked, so other devices wait and latency rises. A handler also has no process context of its own, so it cannot sleep or block on a lock or I/O. Kernels therefore split the work. The top half runs immediately: it acknowledges the device, grabs urgent data and schedules the rest. The bottom half runs later with interrupts enabled: softirqs, tasklets, workqueues or threaded IRQs in Linux, and deferred procedure calls (DPCs) in Windows. Workqueues and threaded IRQs run in kernel threads, so they may sleep.

### Q8: A disk raises 20,000 interrupts per second, and each costs 5 µs of CPU time in total. What fraction of the CPU does it use, and what is the highest rate the CPU could handle?
**Answer:** It uses 10% of the CPU, and the CPU would be fully consumed at 200,000 interrupts per second.

```
CPU time per second = 20,000 × 5 µs = 100,000 µs = 0.1 s   ->  10%
Saturation rate     = 1 s / 5 µs = 200,000 interrupts/s
```

In practice the limit is lower, because the CPU must still run the code that uses the data. Using DMA with one interrupt per large transfer reduces the rate.

---
[← Back to Main Guide](./README.md) | [← Previous: Addressing Modes](./addressing-modes.md) | [Next: I/O Techniques →](./io-techniques.md)

**Related Topics:**

- [I/O Techniques](./io-techniques.md) - Programmed I/O, interrupt-driven I/O and DMA
- [Instruction Cycle](./instruction-cycle.md) - Where the interrupt check fits in fetch-decode-execute
- [Pipelining & Hazards](./pipelining-hazards.md) - Why precise exceptions are hard in a pipeline
- [Virtual Memory & Page Replacement](./virtual-memory.md) - Page faults, the most common restartable fault
- [CPU Scheduling Algorithms](./cpu-scheduling.md) - The timer interrupt makes preemptive scheduling possible
- [Process States & State Transitions](./process-states.md) - How interrupts and system calls move processes between states
