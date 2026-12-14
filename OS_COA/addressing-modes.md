# Addressing Modes

An addressing mode is the rule a processor uses to find an instruction's operand: in the instruction itself, in a register, or in memory at an address that may have to be computed. Different modes exist to support constants, variables, pointers, arrays, records, stacks and relocatable code with short instructions. Interviews and GATE-style exams test the effective address formula for each mode, the number of memory accesses it needs, and address calculations from given register and memory contents.

## 🎯 Core Concepts

### Definitions

- **Addressing mode**: How the address field (or register field) of an instruction is interpreted to locate the operand.
- **Effective address (EA)**: The actual memory address of the operand after any calculation. For register operands the "address" is a register, not a memory location.
- **Operand**: The value the instruction works on.
- **Notation used on this page**:
  - `A` = contents of the instruction's address field
  - `R` = a register named in the instruction
  - `(X)` = contents of memory location or register X; `((X))` = contents of the location whose address is stored in X
  - `PC` = the program counter after the instruction has been fetched

```
Typical instruction format:
+----------+--------+-----------+------------------------------+
|  Opcode  |  Mode  | Register  |   Address / displacement (A) |
+----------+--------+-----------+------------------------------+
```

### Why Have Several Modes?

- **Shorter instructions**: A register number needs 5 bits for 32 registers; a full memory address may need 32 or 64.
- **Language support**: Constants, pointers, array elements, struct fields, local variables and stack operations each map naturally to a mode.
- **Relocation**: Code that addresses memory relative to a register or the PC can run at any load address.
- **Cost**: More modes mean more mode bits, more complex decoding and harder pipelining (see [RISC vs CISC](./risc-vs-cisc.md)).

### Counting Memory Accesses
Exam questions usually ask how many memory accesses are needed **to get the operand, after the instruction has been fetched**. Some ask for the total including the instruction fetch. Always state which one you are counting.

## 🧭 The Addressing Modes

### 1. Implied (Implicit)
The opcode itself says where the operand is; there is no address field.

- **Examples**: `CMA` (complement the accumulator, 8085), `CLC` (clear carry), `RET`, the zero-address `ADD` of a stack machine.
- **Memory accesses**: 0 for register operands such as the accumulator.

### 2. Immediate
The operand is the address field itself: `operand = A`.

- **Examples**: `MOV R1, #25`; `addi t0, t0, 25` (RISC-V); `mov eax, 25` (x86).
- **Memory accesses**: 0 after the fetch.
- **Use**: Constants and initial values.
- **Limit**: The value must fit in the field; RISC-V I-type immediates are 12-bit signed, -2048 to 2047.

### 3. Register
The operand is in a register: `EA = R` (a register), `operand = (R)`.

- **Examples**: `ADD R1, R2`; `add t2, t0, t1`.
- **Memory accesses**: 0.
- **Use**: Temporaries and frequently used variables; the fastest mode and needs only a short field.

### 4. Direct (Absolute)
The address field holds the operand's memory address: `EA = A`, `operand = (A)`.

- **Examples**: `LDA 2050H` (8085); `MOV R1, [2000]`.
- **Memory accesses**: 1.
- **Use**: Global variables on simple machines.
- **Limit**: The reachable address range is set by the field width, and the code is tied to fixed addresses.

### 5. Indirect (Memory Indirect)
The address field holds the address of a memory word that contains the operand's address: `EA = (A)`, `operand = ((A))`.

```
Instruction            Memory                   Memory
+------+-----+     +--------------+         +--------------+
| op   |  A  |---->| A:  EA       |-------->| EA: operand  |
+------+-----+     +--------------+         +--------------+
                    1st access               2nd access
```

- **Memory accesses**: 2.
- **Use**: Pointers stored in memory, jump tables, reaching a large address space with a short field.
- **In practice**: Rare in modern ISAs because it needs two dependent memory accesses. x86 has it only for control flow: `jmp [table + rax*8]` reads the jump target from memory.

### 6. Register Indirect
A register holds the operand's address: `EA = (R)`, `operand = ((R))`.

```
Instruction            Register                 Memory
+------+-----+     +--------------+         +--------------+
| op   |  R  |---->| R:  EA       |-------->| EA: operand  |
+------+-----+     +--------------+         +--------------+
                    no memory access         1 access
```

- **Examples**: `MOV R1, (R2)`; `lw t0, 0(t1)`; `mov eax, [rbx]`.
- **Memory accesses**: 1.
- **Use**: Dereferencing a pointer (`*p`).

### 7. Displacement: `EA = A + (R)`
One field holds a constant, a register holds a value, and the CPU adds them. The same formula is used in three ways:

```
Instruction                         Memory
+------+-----+-----+               +--------------+
| op   |  R  |  A  |---+           |              |
+------+-----+-----+   |           |              |
                       v           |              |
       Register R --> (+) --> EA ->| EA: operand  |
                                   +--------------+
```

| Variant | Formula | What A is | What the register is | Use |
|---------|---------|-----------|----------------------|-----|
| **Relative (PC-relative)** | EA = (PC) + A | Signed offset | PC (implicit) | Branches, position-independent code, x86-64 `[rip + disp]` |
| **Base register** | EA = (B) + A | Small offset | Base address of a segment, struct or stack frame | Locals (`lw t0, 12(sp)`), struct fields, relocation |
| **Indexed** | EA = A + (X) | Base address of an array | Index (changes in a loop) | Array elements |

- **Scaled indexed**: `EA = A + (X) x s`, where s is the element size. x86 has the general form `[base + index x scale + displacement]` with scale 1, 2, 4 or 8.
- **Memory accesses**: 1 for every variant; the addition is done by the ALU or address-generation unit, not memory.
- **Textbook difference**: Hamacher calls any `X(Ri)` (EA = X + (Ri)) "index mode", and uses "base with index" for `(Ri, Rj)`. Stallings uses "displacement" as the umbrella term for all three variants, as above.
- **PC value**: Relative addressing normally uses the updated PC (the address of the next instruction). Some ISAs differ; RISC-V uses the branch's own address. Follow the convention given in the question.

### 8. Auto-Increment and Auto-Decrement
Register indirect with an automatic update of the register:

- **Auto-increment `(R)+`**: `EA = (R)`, then `R ← R + d` (post-increment).
- **Auto-decrement `-(R)`**: `R ← R - d` first, then `EA = (R)` (pre-decrement).
- **Step d** is the operand size: 1, 2, 4 or 8 on a byte-addressable machine, 1 on a word-addressable one.
- **Memory accesses**: 1.
- **Use**: Walking through arrays; push `-(SP)` and pop `(SP)+` on a stack that grows toward lower addresses.
- **Real ISAs**: PDP-11 and Motorola 68000 (`(A0)+`, `-(A0)`); ARM pre- and post-indexed forms such as `ldr x0, [x1, #-8]!` and `ldr x0, [x1], #8`.

### 9. Stack
The operand is at the top of the stack, addressed implicitly by the stack pointer: `EA = (SP)`.

- **Examples**: `PUSH X`, `POP X`; zero-address `ADD`, which pops two values and pushes their sum; JVM bytecode `iadd`.
- **Memory accesses**: 1 per stack operand, unless the hardware keeps the top of the stack in registers.

## 📊 Summary Table

| Mode | Notation | Effective address | Operand | Memory accesses for operand | Typical use |
|------|----------|-------------------|---------|-----------------------------|-------------|
| Implied | `CMA` | None | Implicit register | 0 | Accumulator, flags |
| Immediate | `#A` | None (in instruction) | A | 0 | Constants |
| Register | `R` | Register R | (R) | 0 | Temporaries |
| Direct | `A` | A | (A) | 1 | Global variables |
| Indirect | `@A` | (A) | ((A)) | 2 | Pointers in memory, jump tables |
| Register indirect | `(R)` | (R) | ((R)) | 1 | `*p` |
| Relative | `label` | (PC) + A | (EA) | 1 | Branches, PIC |
| Base register | `A(B)` | (B) + A | (EA) | 1 | Struct fields, stack frames |
| Indexed | `A(X)` | A + (X) | (EA) | 1 | Arrays |
| Auto-increment | `(R)+` | (R), then R ← R + d | (EA) | 1 | Array walk, pop |
| Auto-decrement | `-(R)` | R ← R - d, then (R) | (EA) | 1 | Push, reverse walk |
| Stack | `PUSH`/`POP` | (SP) | Top of stack | 1 | Expressions, calls |

Notation varies between books: indirect is written `@A` or `(A)`, and immediate `#A` or `$A`.

## 🧩 Mapping C Code to Addressing Modes

| C construct | Mode | x86-64 example | RISC-V example |
|-------------|------|----------------|----------------|
| `x = 5;` | Immediate | `mov eax, 5` | `li t0, 5` |
| Local variable | Base (frame or stack pointer + offset) | `mov eax, [rbp-4]` | `lw t0, 12(sp)` |
| Global variable | Direct, or PC-relative in position-independent code | `mov eax, [rip+g]` | `auipc` + `lw` |
| `*p` | Register indirect | `mov eax, [rdi]` | `lw t0, 0(a0)` |
| `p->field` | Base + displacement | `mov eax, [rdi+8]` | `lw t0, 8(a0)` |
| `a[i]` (int) | Scaled indexed | `mov eax, [rdi+rsi*4]` | `slli`, `add`, then `lw` |
| `switch` jump table | Memory-indirect jump | `jmp [table+rax*8]` | Load target, then `jr` |
| `*p++` | Auto-increment | `mov`, then `add` (only string instructions such as `lodsd` auto-increment) | `lw`, then `addi` |
| `return` | Stack | `ret` pops the return address | `ret` uses register `ra` |

ARM (AArch64) supports `*p++` directly with a post-indexed load such as `ldr w0, [x1], #4`.

## 🏭 Addressing Modes in Real ISAs

- **x86-64**: `[base + index x scale + displacement]` covers register indirect, base, indexed and scaled indexed in one general form; RIP-relative addressing gives PC-relative data access. ALU instructions can take a memory operand. There is no memory-indirect data mode.
- **AArch64**: Base + immediate offset, base + (scaled) register, pre-indexed and post-indexed with write-back, and PC-relative literal loads and `adr`/`adrp`.
- **RISC-V**: Loads and stores use only base + 12-bit signed displacement, `offset(rs1)`. Branches and `jal` are PC-relative, and `auipc` builds PC-relative addresses. Indexed access needs separate shift and add instructions.
- **MIPS** (Patterson & Hennessy): Immediate, register, base (displacement), PC-relative (branches) and pseudo-direct (jumps: the 26-bit field shifted left by 2, joined to the upper 4 bits of PC + 4).

RISC ISAs keep few modes because each extra mode complicates decoding, and memory-indirect modes need two memory accesses, which does not fit a single MEM stage in a pipeline (see [Pipelining & Hazards](./pipelining-hazards.md)).

## 🧮 Worked Example: EA and Operand for Every Mode

**Setup**: Word-addressable memory. A two-word instruction `LOAD AC, <mode> A` is stored at addresses 300 and 301; word 301 holds the address field A = 450. After the fetch, PC = 302. Registers: R1 = 600, index register XR = 50, base register BR = 1000, SP = 900.

```
Address   Contents
  301       450     <- address field of the instruction
  450       720
  500       640
  599       315
  600       880
  720       155
  752       260
  900        33
 1450        47
```

| # | Mode | EA calculation | EA | Operand loaded into AC | Memory accesses for operand |
|---|------|----------------|----|------------------------|-----------------------------|
| 1 | Immediate | Operand is A itself | None (Mano lists 301, the word holding A) | 450 | 0 |
| 2 | Direct | EA = A | 450 | M[450] = 720 | 1 |
| 3 | Indirect | EA = M[A] = M[450] | 720 | M[720] = 155 | 2 |
| 4 | Register (R1) | Operand is in R1 | None (register R1) | 600 | 0 |
| 5 | Register indirect (R1) | EA = R1 | 600 | M[600] = 880 | 1 |
| 6 | Relative | EA = PC + A = 302 + 450 | 752 | M[752] = 260 | 1 |
| 7 | Indexed (XR) | EA = A + XR = 450 + 50 | 500 | M[500] = 640 | 1 |
| 8 | Base register (BR) | EA = BR + A = 1000 + 450 | 1450 | M[1450] = 47 | 1 |
| 9 | Auto-increment (R1)+ | EA = R1 = 600, then R1 ← 601 | 600 | M[600] = 880 | 1 |
| 10 | Auto-decrement -(R1) | R1 ← 599, then EA = R1 | 599 | M[599] = 315 | 1 |
| 11 | Stack (`POP AC`) | EA = SP = 900, then SP ← 901 | 900 | M[900] = 33 | 1 |

Rows 9 and 10 each start from R1 = 600. Row 11 is a `POP` rather than a `LOAD`, for a stack that grows toward lower addresses.

Common mistakes in this kind of question:

- **Immediate**: The operand is 450, not M[450].
- **Relative**: Add A to the updated PC (302), not to the instruction's address (300).
- **Register vs register indirect**: 600 is the register's value; 880 is the value it points to.
- **Auto-decrement vs auto-increment**: Decrement happens before use (599); increment happens after use (600, then 601).

## 🧮 Solved Problems (GATE-Style)

### Problem 1: PC-Relative Branch Offset
A 4-byte branch instruction at address `0x1000` (byte-addressable memory) must jump to `0x0F80`. The offset is relative to the updated PC. What offset is encoded, and what is it as a 16-bit two's-complement value?

```
Updated PC = 0x1000 + 4 = 0x1004
Offset     = target - PC = 0x0F80 - 0x1004 = -0x84 = -132
16-bit two's complement of -132 = 0x10000 - 0x84 = 0xFF7C
```

### Problem 2: Instruction Format and Displacement Range
A 32-bit instruction has an opcode field for 45 operations, a mode field for 8 addressing modes, two register fields for a 32-register file, and a signed displacement in the remaining bits. What is the displacement range?

```
Opcode bits  = ceil(log2 45) = 6      (2^6 = 64 >= 45)
Mode bits    = log2 8        = 3
Register bits = 2 x log2 32  = 10
Displacement = 32 - 6 - 3 - 10 = 13 bits

Signed 13-bit range = -2^12 to 2^12 - 1 = -4096 to +4095
```

### Problem 3: Scaled Indexed Address
An `int` array (4 bytes per element) starts at `0x2000`. Register R2 holds i = 7. Find the address of `a[i]`.

```
EA = base + i x element size = 0x2000 + 7 x 4 = 0x2000 + 0x1C = 0x201C
```

### Problem 4: Auto-Increment and Auto-Decrement
Memory is byte-addressable with 4-byte words. R1 = 2000 and R0 = 0. M[2000] = 10, M[2004] = 20, M[2008] = 30. The CPU executes `ADD R0, (R1)+` three times, then `ADD R0, -(R1)` once. Find R0 and R1.

```
1. EA = 2000, R0 = 0  + 10 = 10, then R1 = 2004
2. EA = 2004, R0 = 10 + 20 = 30, then R1 = 2008
3. EA = 2008, R0 = 30 + 30 = 60, then R1 = 2012
4. R1 = 2012 - 4 = 2008, EA = 2008, R0 = 60 + 30 = 90

Final: R0 = 90, R1 = 2008
```

### Problem 5: Counting Memory References
Instructions are one word long and there is no cache. Count all memory references, including the instruction fetch.

| Instruction | Fetch | Operand address | Operand read | Result write | Total |
|-------------|-------|-----------------|--------------|--------------|-------|
| `ADD R1, #5` (immediate) | 1 | 0 | 0 | 0 | 1 |
| `ADD R1, X` (direct) | 1 | 0 | 1 | 0 | 2 |
| `ADD R1, (R2)` (register indirect) | 1 | 0 | 1 | 0 | 2 |
| `ADD R1, @X` (indirect) | 1 | 1 | 1 | 0 | 3 |
| `ADD @X, R1` (indirect, result to memory) | 1 | 1 | 1 | 1 | 4 |
| `PUSH X` (direct source, stack destination) | 1 | 0 | 1 | 1 | 3 |

### Problem 6: Match the Mode to Its Use

| List I (mode) | List II (use) |
|---------------|---------------|
| A. Indexed | 1. Pushing onto a stack that grows downward |
| B. Base register | 2. Loading a constant |
| C. PC-relative | 3. Accessing array elements in a loop |
| D. Memory indirect | 4. Position-independent branches |
| E. Immediate | 5. Following a pointer that is stored in memory |
| F. Auto-decrement | 6. Relocating a program by changing one register |

**Answer**: A-3, B-6, C-4, D-5, E-2, F-1.

## 🎯 Interview Questions & Answers

### Q1: What is an addressing mode, and why do processors support several?
**Answer:** An addressing mode is the rule that tells the CPU how to find an instruction's operand: in the instruction, in a register, or in memory at an address formed from the instruction's fields and registers. Several modes exist so that common program constructs map to short, efficient instructions: immediate for constants, register for temporaries, register indirect for pointers, indexed for arrays, base + displacement for struct fields and locals, PC-relative for branches and relocatable code. The trade-off is that more modes need more mode bits and more complex decoding.

### Q2: What is the difference between immediate and direct addressing?
**Answer:** In immediate addressing the address field is the operand itself, while in direct addressing the address field is the memory address where the operand is stored. `MOV R1, #500` puts the number 500 in R1 with no memory access after the fetch; `MOV R1, 500` loads the contents of memory location 500, which needs one memory access. Immediate is faster but the value is fixed at compile time and limited by the field width; direct can read a variable whose value changes.

### Q3: What is the difference between indirect and register indirect addressing?
**Answer:** Both hold a pointer to the operand, but indirect addressing keeps the pointer in memory while register indirect keeps it in a register. Memory indirect therefore needs two memory accesses (one to read the address, one to read the operand), and register indirect needs only one. Register indirect also gives a shorter instruction, since it names a register instead of holding a full address. That is why modern ISAs support register indirect and mostly drop memory-indirect data access; a pointer in memory is first loaded into a register.

### Q4: What is the difference between indexed and base-register addressing?
**Answer:** Both compute EA = constant + register; they differ in which part holds the base address and which part varies. In indexed addressing the instruction's field holds the start address of an array, and the index register holds the changing offset, as in `a[i]`. In base-register addressing the register holds the base address (of a program segment, a struct or a stack frame) and the field holds a small fixed offset, as in `p->field` or a local variable at `8(sp)`. Base-register addressing also supports relocation: moving the program only requires changing the base register.

### Q5: Which addressing mode makes code position-independent, and why?
**Answer:** PC-relative addressing makes code position-independent, because addresses are encoded as distances from the current instruction rather than as absolute locations. If the whole program is loaded at a different address, the PC and the targets move together, so the offsets stay correct. Shared libraries and position-independent executables rely on this; x86-64 provides RIP-relative data access and RISC-V provides `auipc` for the same purpose. Base-register addressing also supports relocation, but it needs the base register to be set to the load address.

### Q6: Given PC = 1002 after fetch, R1 = 400, address field A = 200, and memory M[200] = 500, M[400] = 700, M[500] = 300, M[600] = 900, M[1202] = 800, find the EA and operand for direct, indirect, register indirect, indexed (with R1) and relative modes.
**Answer:** Direct gives EA 200 and operand 500; indirect gives EA 500 and operand 300; register indirect gives EA 400 and operand 700; indexed gives EA 600 and operand 900; relative gives EA 1202 and operand 800.

```
Direct:            EA = A       = 200                operand = M[200]  = 500
Indirect:          EA = M[A]    = M[200]      = 500  operand = M[500]  = 300
Register indirect: EA = R1      = 400                operand = M[400]  = 700
Indexed:           EA = A + R1  = 200 + 400   = 600  operand = M[600]  = 900
Relative:          EA = PC + A  = 1002 + 200  = 1202 operand = M[1202] = 800
```

### Q7: Why do RISC instruction sets support only a few addressing modes?
**Answer:** RISC ISAs keep few addressing modes because simple modes make every instruction fit the same pipeline with at most one memory access and one address calculation. Complex modes such as memory indirect need two dependent memory accesses, and auto-increment updates a register as a side effect, which complicates hazard handling and exception recovery. Studies of compiled code also showed that a few modes (immediate, register, base + displacement, PC-relative) cover most accesses. Anything more complex is built from several simple instructions, which the compiler can schedule.

### Q8: In auto-increment mode, when is the register incremented, and by how much?
**Answer:** The register is incremented after it is used as the effective address, and by the size of the operand, not always by 1. For `(R1)+` with R1 = 1000 loading a 4-byte word on a byte-addressable machine, the operand comes from address 1000 and R1 becomes 1004; for a 2-byte operand it becomes 1002, and on a word-addressable machine it becomes 1001. Auto-decrement works the other way round: the register is decremented first, then used. Mixing up these two orders is the most common mistake in exam questions.

---
[← Back to Main Guide](./README.md) | [← Previous: Pipelining & Hazards](./pipelining-hazards.md) | [Next: Interrupts →](./interrupts.md)

**Related Topics:**

- [Instruction Cycle](./instruction-cycle.md) - Where the indirect cycle and operand fetch happen
- [RISC vs CISC](./risc-vs-cisc.md) - Why CISC has many addressing modes and RISC few
- [Pipelining & Hazards](./pipelining-hazards.md) - How complex modes interact with the pipeline
- [Endianness](./endianness.md) - The byte order of the multi-byte operand at the effective address
- [Paging](./paging.md) - How the effective (virtual) address is translated to a physical one
