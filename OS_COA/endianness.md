# Endianness

Endianness is the order in which the bytes of a multi-byte value, such as a 32-bit integer, are stored in memory or sent over a wire. Big-endian puts the most significant byte first; little-endian puts the least significant byte first. Interviewers ask about it because it causes real bugs whenever binary data moves between machines, files and networks, and because "write a program to detect the endianness of a machine" is a classic coding question.

## 🎯 Core Concepts

### Definitions

- **Byte-addressable memory**: Each address names one byte. A 32-bit integer occupies four consecutive addresses, and its address is the lowest of the four.
- **Most significant byte (MSB)**: The byte with the highest place value; `0x12` in `0x12345678`.
- **Least significant byte (LSB)**: The byte with the lowest place value; `0x78` in `0x12345678`.
- **Big-endian**: The MSB is stored at the lowest address ("big end first").
- **Little-endian**: The LSB is stored at the lowest address ("little end first").
- **Bi-endian**: A processor that can be configured to use either order for data.
- **Host byte order**: Whatever order the local CPU uses.
- **Network byte order**: Big-endian, the order used for multi-byte fields in Internet protocol headers.

MSB and LSB are also used for the most and least significant *bit*; the context tells you which.

### Where the Name Comes From
In *Gulliver's Travels* (1726), Lilliput and Blefuscu go to war over which end of a boiled egg to break. Danny Cohen borrowed the terms in his 1980 note "On Holy Wars and a Plea for Peace" (IEN 137), arguing that the choice is arbitrary but everyone must agree on it.

## 🧱 Memory Layout of 0x12345678

```
32-bit value 0x12345678 stored at address 0x1000

                  MSB                           LSB
Value bytes:      12        34        56        78

Address:        0x1000    0x1001    0x1002    0x1003
              +---------+---------+---------+---------+
Big-endian:   |   12    |   34    |   56    |   78    |   MSB at lowest address
              +---------+---------+---------+---------+

              +---------+---------+---------+---------+
Little-endian:|   78    |   56    |   34    |   12    |   LSB at lowest address
              +---------+---------+---------+---------+
```

What this means:

- **The value is the same.** In registers, arithmetic, comparisons and shifts give the same results on both. Endianness becomes visible only when you look at the individual bytes in memory, in a file or on a wire.
- **The address is the same.** In both cases the integer "lives at" `0x1000`.
- **Other widths follow the same rule.** The 16-bit value `0x1234` is `12 34` in big-endian and `34 12` in little-endian. The 64-bit value `0x0102030405060708` is `08 07 06 05 04 03 02 01` in little-endian.
- **Only multi-byte scalars are affected.** A `char` array, an ASCII string or a UTF-8 string is stored in the same order on both. A struct keeps its fields in declaration order; only the bytes inside each multi-byte field are reordered.
- **Middle-endian existed.** The PDP-11 stored a 32-bit value as two 16-bit words, high word first, each word little-endian: `0x12345678` became `34 12 78 56`. It is a historical curiosity.

## 🖥️ Who Uses Which Order

| Byte order | Examples |
|------------|----------|
| **Little-endian** | x86 and x86-64 (Intel, AMD); ARM and AArch64 as run by Linux, Android, iOS, macOS and Windows; RISC-V; Linux on IBM POWER8 and later (`ppc64le`) |
| **Big-endian** | IBM z/Architecture mainframes; SPARC (traditionally); Motorola 68000; AIX on POWER; network byte order (IP, TCP, UDP headers); Java class files and Java's `DataOutputStream` and default `ByteBuffer` |
| **Bi-endian** | ARM, POWER/PowerPC, MIPS, SPARC V9 (data accesses), Itanium; the RISC-V specification also allows big-endian data, though little-endian is the norm |

### Bi-Endian Processors
A bi-endian CPU selects its data byte order with a control-register bit, normally set once at boot by firmware or the operating system. 32-bit ARM also had a `SETEND` instruction to switch at user level; it is deprecated in ARMv8. In practice every mainstream OS on ARM runs little-endian, and AArch64 always fetches instructions in little-endian order whatever the data order is.

## ⚖️ Big-Endian vs Little-Endian

| Aspect | Big-endian | Little-endian |
|--------|------------|---------------|
| **Byte at lowest address** | MSB | LSB |
| **`0x12345678` in memory** | `12 34 56 78` | `78 56 34 12` |
| **Hex dump readability** | Reads like the written number | Each value appears reversed |
| **Sign of a signed integer** | In the first byte | In the last byte |
| **Reading a narrower width at the same address** | Gives the high-order part | Gives the low-order part, so small values read the same at any width |
| **Multi-byte addition** | Starts at the highest address | Starts at the lowest address and carries upward, the order early 8-bit CPUs processed bytes |
| **Sorting** | Unsigned big-endian integers sort correctly with a byte-wise `memcmp` | Byte-wise order does not match numeric order |
| **Typical use** | Network protocols, many file formats, mainframes | x86, ARM as deployed, RISC-V |

Neither order is faster. Converting between them costs one instruction (`BSWAP` or `MOVBE` on x86, `REV` on ARM), and compilers turn the usual shift-and-mask code into that instruction. The `memcmp` property is why key-value stores often encode integer keys in big-endian order.

## 🌐 Network Byte Order

Internet protocol headers carry multi-byte fields (ports, lengths, addresses) in big-endian order. POSIX provides conversion functions in `<arpa/inet.h>`:

| Function | Meaning | Width |
|----------|---------|-------|
| `htons` | Host to network, short | 16-bit |
| `htonl` | Host to network, long | 32-bit |
| `ntohs` | Network to host, short | 16-bit |
| `ntohl` | Network to host, long | 32-bit |

- **"long" means 32 bits here**, a historical name, even on 64-bit systems where `long` is 64 bits. POSIX has no standard 64-bit version; glibc offers `htobe64` in `<endian.h>` (the BSDs in `<sys/endian.h>`), and Windows offers `htonll`.
- **On a big-endian host they do nothing; on a little-endian host they swap bytes.** Calling them always keeps code portable.

```c
struct sockaddr_in addr = {0};
addr.sin_family      = AF_INET;
addr.sin_port        = htons(8080);             /* bytes 1F 90 on the wire */
addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);  /* 127.0.0.1 */
```

A classic bug: writing `addr.sin_port = 80;` on x86 stores the bytes `50 00`, which the network reads as `0x5000`, so the server listens on port 20480 instead of 80.

## 💥 Where Endianness Bites

### 1. File Formats
A file format fixes a byte order (or records which one it uses), and a parser must decode each field in that order, not in host order.

| Format | Byte order |
|--------|------------|
| PNG | Big-endian ("network byte order" in the spec) |
| JPEG | Big-endian |
| BMP | Little-endian |
| WAV (RIFF) | Little-endian |
| TIFF | Either; the header starts with `II` (little-endian) or `MM` (big-endian) |
| ELF executables | Either; the `EI_DATA` byte in the header says which |
| Java `.class` | Big-endian (magic number `CA FE BA BE`) |
| UTF-16 text | Either; a byte order mark `FE FF` means big-endian, `FF FE` little-endian |

### 2. Binary Protocols and Raw Structs
`fwrite(&rec, sizeof rec, 1, f)` or `send(sock, &hdr, sizeof hdr, 0)` copies the struct's bytes exactly as they sit in memory: host byte order plus any compiler padding. A reader on a machine with the other byte order (or a different compiler) decodes wrong values. Serialise field by field in a fixed byte order, or use a format that defines it for you.

### 3. Casting Pointers

```c
uint32_t x = 0x12345678;
uint8_t first = *(uint8_t *)&x;    /* 0x78 on little-endian, 0x12 on big-endian */
```

Reading an integer straight out of a received byte buffer with `*(uint32_t *)buf` gives a host-order value, may be a misaligned access, and breaks C's strict-aliasing rule. Decode with shifts (as `read_be32` below does) or `memcpy` into a `uint32_t` and then call `ntohl`.

### 4. Hex Dumps and Debuggers
`hexdump` without options groups bytes into 16-bit words shown in host order, so on a little-endian machine `printf 'ABCD' | hexdump` prints `4241 4443`. Use `hexdump -C` or `xxd` to see bytes in memory order. In gdb, `x/wx` shows words in host order, while `x/4bx` shows the raw bytes.

### 5. Bit-Fields and Bit Order
The layout of C bit-fields is implementation-defined and usually follows the byte order, so a bit-field struct that matches a protocol header on one platform may not match on another. Bit order inside a byte is invisible to software (bits have no addresses), but serial links define it; Ethernet, for example, transmits each byte least significant bit first.

## 💻 Code: Detect Endianness and Swap Bytes

### C

```c
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <arpa/inet.h>   /* htonl, ntohl (POSIX) */

/* 1 if the lowest-addressed byte of the integer 1 holds the 1 */
static int is_little_endian(void) {
    uint32_t one = 1;
    unsigned char first;
    memcpy(&first, &one, 1);
    return first == 1;
}

/* Reverse the 4 bytes of a 32-bit value (same result on any host) */
static uint32_t bswap32(uint32_t x) {
    return ((x & 0x000000FFu) << 24) |
           ((x & 0x0000FF00u) <<  8) |
           ((x & 0x00FF0000u) >>  8) |
           ((x & 0xFF000000u) >> 24);
}

/* Decode a big-endian 32-bit field from a byte buffer (any host) */
static uint32_t read_be32(const unsigned char *b) {
    return ((uint32_t)b[0] << 24) | ((uint32_t)b[1] << 16) |
           ((uint32_t)b[2] <<  8) |  (uint32_t)b[3];
}

int main(void) {
    uint32_t v = 0x12345678;
    const unsigned char *p = (const unsigned char *)&v; /* char* may alias */
    const unsigned char wire[4] = {0x12, 0x34, 0x56, 0x78};

    printf("Host is %s-endian\n", is_little_endian() ? "little" : "big");

    printf("Bytes of 0x%08lX in memory:", (unsigned long)v);
    for (int i = 0; i < 4; i++)
        printf(" %02X", p[i]);
    printf("\n");

    printf("bswap32(v)    = 0x%08lX\n", (unsigned long)bswap32(v));
    printf("htonl(v)      = 0x%08lX\n", (unsigned long)htonl(v));
    printf("ntohl(htonl)  = 0x%08lX\n", (unsigned long)ntohl(htonl(v)));
    printf("read_be32     = 0x%08lX\n", (unsigned long)read_be32(wire));
    return 0;
}
```

Output on a little-endian machine (compiled with `cc -std=c11 -Wall endian.c` and run on an ARM64 Mac):

```
Host is little-endian
Bytes of 0x12345678 in memory: 78 56 34 12
bswap32(v)    = 0x78563412
htonl(v)      = 0x78563412
ntohl(htonl)  = 0x12345678
read_be32     = 0x12345678
```

On a big-endian machine the bytes print as `12 34 56 78` and `htonl(v)` returns `v` unchanged; `bswap32` and `read_be32` give the same results on both, because shifts work on values, not on memory.

Other ways to get the same information:

- **Compile time**: GCC and Clang define `__BYTE_ORDER__`, which equals `__ORDER_LITTLE_ENDIAN__` or `__ORDER_BIG_ENDIAN__`. C++20 has `std::endian::native`. C23 adds `__STDC_ENDIAN_NATIVE__` in `<stdbit.h>`, though not every toolchain ships it yet.
- **Byte swapping**: GCC and Clang provide `__builtin_bswap16/32/64`, MSVC provides `_byteswap_ulong`, and C++23 has `std::byteswap`.
- **Union trick**: `union { uint32_t i; unsigned char c[4]; } u = { 1 };` then test `u.c[0] == 1`. Reading a different union member than the one last written is allowed in C but undefined behaviour in C++; `memcpy` is safe in both.

### Python

```python
import struct
import sys

print("Host byte order:", sys.byteorder)

v = 0x12345678
print("big-endian   :", v.to_bytes(4, "big").hex(" "))
print("little-endian:", v.to_bytes(4, "little").hex(" "))
print("native  '=I' :", struct.pack("=I", v).hex(" "))
print("network '!I' :", struct.pack("!I", v).hex(" "))

# Swap the bytes of a 32-bit value
swapped = int.from_bytes(v.to_bytes(4, "big"), "little")
print(f"swapped      : 0x{swapped:08X}")

# Parse a 2-byte port and a 4-byte IPv4 address sent in network order
packet = bytes([0x00, 0x50, 0xC0, 0x00, 0x02, 0x01])
port, addr = struct.unpack("!H4s", packet)
print("port:", port, "addr:", ".".join(str(b) for b in addr))

# The same two port bytes decoded in the wrong (little-endian) order
print("wrong order  :", struct.unpack("<H", packet[:2])[0])
```

Output on a little-endian machine (Python 3.8 or later, needed for `bytes.hex(" ")`):

```
Host byte order: little
big-endian   : 12 34 56 78
little-endian: 78 56 34 12
native  '=I' : 78 56 34 12
network '!I' : 12 34 56 78
swapped      : 0x78563412
port: 80 addr: 192.0.2.1
wrong order  : 20480
```

In `struct` format strings, `<` is little-endian, `>` is big-endian, `!` is network order (big-endian) and `=` is native order with standard sizes.

## 🧮 Solved Problems

### Problem 1: Reading Values From a Memory Dump

Memory from address `0x2000` holds the bytes `0A 0B 0C 0D 11 22 33 44`. What value is read in each case?

```
Address:  2000 2001 2002 2003 2004 2005 2006 2007
Byte:      0A   0B   0C   0D   11   22   33   44

(a) 32-bit read at 0x2000 (bytes 0A 0B 0C 0D)
    Big-endian:    first byte is MSB  -> 0x0A0B0C0D
    Little-endian: first byte is LSB  -> 0x0D0C0B0A

(b) 16-bit read at 0x2006 (bytes 33 44)
    Big-endian:    0x3344
    Little-endian: 0x4433

(c) 64-bit read at 0x2000
    Big-endian:    0x0A0B0C0D11223344
    Little-endian: 0x443322110D0C0B0A
```

### Problem 2: Storing a Value and Reading One Byte Back

`0xDEADBEEF` is stored at `0x3000`. Which byte is at `0x3001`?

```
Big-endian:    3000:DE  3001:AD  3002:BE  3003:EF  -> byte at 0x3001 = 0xAD
Little-endian: 3000:EF  3001:BE  3002:AD  3003:DE  -> byte at 0x3001 = 0xBE
```

### Problem 3: An IPv4 Address Read as an Integer

The address `192.0.2.1` arrives in network order as the bytes `C0 00 02 01` and is copied into a `uint32_t` without calling `ntohl`. What number does the program see?

```
Big-endian host:    0xC0000201 = 3,221,225,472 + 513         = 3,221,225,985
Little-endian host: 0x010200C0 = 16,777,216 + 131,072 + 192  = 16,908,480
After ntohl() on either host: 0xC0000201 = 3,221,225,985
```

### Problem 4: Byte Swap by Hand

Swap the bytes of `0x0A0B0C0D` using masks and shifts.

```
(x & 0x000000FF) << 24 = 0x0D000000
(x & 0x0000FF00) <<  8 = 0x000C0000
(x & 0x00FF0000) >>  8 = 0x00000B00
(x & 0xFF000000) >> 24 = 0x0000000A
OR of the four         = 0x0D0C0B0A
```

## 🎯 Interview Questions & Answers

### Q1: What is endianness, and what is the difference between big-endian and little-endian?
**Answer:** Endianness is the order in which the bytes of a multi-byte value are stored in memory or transmitted. Big-endian stores the most significant byte at the lowest address, so `0x12345678` appears as `12 34 56 78`; little-endian stores the least significant byte first, so it appears as `78 56 34 12`. The value and its address are the same in both cases; only the byte order differs. x86 and ARM (as normally run) are little-endian, while network protocols and many file formats are big-endian.

### Q2: How do you detect the endianness of a machine in C?
**Answer:** Store the integer 1 in a `uint32_t` and look at its lowest-addressed byte: if that byte is 1 the machine is little-endian, otherwise it is big-endian.

```c
uint32_t one = 1;
unsigned char first;
memcpy(&first, &one, 1);
int little = (first == 1);
```

Casting `&one` to `unsigned char *` and reading `[0]` also works, because character pointers may alias any object. A union of `uint32_t` and `unsigned char[4]` works in C but is undefined behaviour in C++. At compile time, GCC and Clang provide `__BYTE_ORDER__`, and C++20 provides `std::endian::native`.

### Q3: What is network byte order, and why do we need `htonl` and `ntohl`?
**Answer:** Network byte order is big-endian, the order in which Internet protocols such as IP, TCP and UDP encode multi-byte header fields. Hosts may be little-endian, so a program must convert values to network order before sending (`htons`, `htonl`) and back to host order after receiving (`ntohs`, `ntohl`). On a big-endian host these functions do nothing, but calling them anyway keeps the code correct on every platform. Forgetting `htons` on x86 is a classic bug: port 80 goes out as `0x5000`, which is port 20480.

### Q4: Does endianness affect how a string is stored in memory?
**Answer:** No, not for byte strings: an ASCII or UTF-8 string, or any `char` array, is stored in the same order on big-endian and little-endian machines, because each element is a single byte. Endianness only reorders the bytes inside multi-byte scalars. The exception is text in a multi-byte code unit encoding such as UTF-16 or UTF-32, where each code unit is a 16- or 32-bit integer; that is why UTF-16 files may start with a byte order mark (`FE FF` for big-endian, `FF FE` for little-endian).

### Q5: Does `x >> 8` or `x & 0xFF` give different results on big-endian and little-endian machines?
**Answer:** No; shifts and bitwise operators act on the value of an integer, not on its bytes in memory, so they give the same result on every machine. `0x12345678 & 0xFF` is always `0x78`, and `0x12345678 >> 24` is always `0x12`. That is why decoding a byte buffer with shifts (`(b[0] << 24) | (b[1] << 16) | ...`) is portable. Endianness shows up only when you reinterpret memory: casting an `int *` to `char *`, copying raw bytes with `memcpy`, or writing a struct to a file or socket.

### Q6: A program on an x86 PC writes a struct of integers to a file with `fwrite`. A program on a big-endian machine reads it with `fread`. What goes wrong, and how do you fix it?
**Answer:** Every multi-byte field is read with its bytes reversed, so the values are wrong; for example a stored `1` (`01 00 00 00`) is read as `0x01000000` (16,777,216). The struct may also differ in padding and field sizes between compilers. The fix is to define the file format explicitly: write each field separately in a fixed byte order (for example big-endian with `htonl`, or with shifts), and read it back the same way. Alternatively, use a serialisation format that specifies byte order and field layout.

### Q7: Memory at `0x4000` contains `78 56 34 12 EF CD AB 90`. On a little-endian machine, what are the 32-bit values at `0x4000` and `0x4004`, and the 16-bit value at `0x4002`?
**Answer:** The values are `0x12345678` at `0x4000`, `0x90ABCDEF` at `0x4004`, and `0x1234` at `0x4002`.

```
Little-endian: the byte at the lowest address is the least significant.
0x4000..0x4003 = 78 56 34 12  -> 0x12345678
0x4004..0x4007 = EF CD AB 90  -> 0x90ABCDEF
0x4002..0x4003 = 34 12        -> 0x1234
```

On a big-endian machine the same bytes would give `0x78563412`, `0xEFCDAB90` and `0x3412`.

### Q8: Is big-endian or little-endian better?
**Answer:** Neither is better in performance; byte order is a convention, and converting between them costs one instruction. Each has small conveniences. Big-endian reads naturally in hex dumps, keeps the sign in the first byte, and makes unsigned integers sort correctly under a byte-wise `memcmp`. Little-endian lets a value be read at a narrower width from the same address (useful for casts and for multi-precision arithmetic that starts from the low byte). What matters is that every file format and protocol states its byte order and that code converts explicitly at those boundaries.

---
[← Back to Main Guide](./README.md) | [← Previous: RISC vs CISC](./risc-vs-cisc.md) | [Next: Instruction Cycle →](./instruction-cycle.md)

**Related Topics:**

- [RISC vs CISC](./risc-vs-cisc.md) - ISAs and the byte orders they use
- [Instruction Cycle](./instruction-cycle.md) - How the CPU moves words between memory and registers
- [Von Neumann vs Harvard Architecture](./von-neumann-vs-harvard.md) - How memory is organised and accessed
- [Addressing Modes](./addressing-modes.md) - How the CPU computes the address of a multi-byte operand
- [Memory Types (RAM/ROM)](./memory-types.md) - The byte-addressable memory these layouts live in
