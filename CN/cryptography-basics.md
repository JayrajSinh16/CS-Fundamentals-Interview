# Cryptography Basics

Brief: Cryptography provides confidentiality, integrity, authentication and non-repudiation using a small set of primitives: symmetric ciphers, asymmetric (public-key) algorithms, hash functions, MACs and digital signatures. Real protocols such as TLS, SSH and VPNs combine them: public-key crypto to authenticate and agree on keys, and fast symmetric AEAD ciphers for bulk data.

## Detailed Theory

### Security Goals

| Goal | Meaning | Provided by |
|------|---------|-------------|
| **Confidentiality** | Only intended parties can read data | Encryption (AES-GCM, ChaCha20-Poly1305) |
| **Integrity** | Tampering is detected | MAC, AEAD tag, signature (a plain hash only detects accidental corruption) |
| **Authentication** | You know who sent the data / who you are talking to | MAC (shared key), signatures + certificates |
| **Non-repudiation** | Sender cannot later deny sending | Digital signatures only (a MAC cannot: both sides hold the key) |

**Kerckhoffs's principle**: a system must stay secure even if everything except the key is public. Use standard, vetted algorithms and libraries; never invent your own.

### Symmetric Encryption

One shared secret key encrypts and decrypts. Fast (hardware support such as AES-NI), so it carries all bulk data. Problem: both sides must already share the key, which is what key exchange solves.

**AES (Advanced Encryption Standard)**: block cipher with a fixed **128-bit block** and three key sizes.

| Key size | Rounds | Notes |
|----------|--------|-------|
| AES-128 | 10 | Secure today; common TLS default |
| AES-192 | 12 | Rarely used |
| AES-256 | 14 | Extra margin, including against quantum search (Grover's algorithm roughly halves effective key strength) |

**Block vs stream ciphers**
- **Block cipher** (AES): encrypts fixed-size blocks; a **mode of operation** defines how to handle messages longer than one block.
- **Stream cipher** (ChaCha20): generates a keystream that is XORed with the plaintext. Reusing a key+nonce pair is fatal: `C1 XOR C2 = P1 XOR P2`. RC4 is a broken legacy stream cipher.

**Modes of operation**

| Mode | How it works | Verdict |
|------|--------------|---------|
| **ECB** | Each block encrypted independently | **Insecure**: identical plaintext blocks give identical ciphertext blocks, so patterns leak (the "ECB penguin" image) |
| **CBC** | Each block XORed with previous ciphertext block; random IV | Legacy. Needs an unpredictable IV and padding; no integrity, so vulnerable to padding-oracle attacks unless combined with a MAC (encrypt-then-MAC) |
| **CTR** | Encrypts a counter to make a keystream | Parallelizable, no padding; nonce/counter must never repeat; no integrity |
| **GCM** | CTR encryption + GHASH authentication | **AEAD**; the default in TLS 1.2/1.3. Nonce (typically 96-bit) must never repeat under one key: reuse leaks plaintext XOR and allows tag forgery |
| **ChaCha20-Poly1305** | ChaCha20 stream cipher + Poly1305 MAC | AEAD; fast in software on devices without AES hardware; used in TLS 1.3, SSH and WireGuard |

**AEAD (Authenticated Encryption with Associated Data)** returns ciphertext plus an authentication tag. Decryption fails if the ciphertext, tag or the "associated data" (authenticated but unencrypted fields such as headers) were modified. Modern rule: always use AEAD, never raw ECB/CBC/CTR.

### Asymmetric (Public-Key) Cryptography

Each party has a key pair: the **public key** is shared freely, the **private key** never leaves its owner.
- Encrypt with recipient's **public** key, only their **private** key decrypts.
- Sign with your **private** key, anyone verifies with your **public** key.

| Algorithm | Hard problem | Used for | Notes |
|-----------|--------------|----------|-------|
| **RSA** | Integer factorization | Signatures (RSA-PSS, PKCS#1 v1.5), key transport (RSA-OAEP) | 2048-bit minimum; never use "textbook" RSA without padding |
| **DH / ECDH** | (Elliptic-curve) discrete logarithm | Key agreement | X25519, P-256 are common curves |
| **ECDSA / Ed25519** | Elliptic-curve discrete logarithm | Signatures | Ed25519 is fast and hard to misuse |

Approximate equivalent strength (NIST guidance):

| Security level | Symmetric | RSA / classic DH | ECC |
|----------------|-----------|------------------|-----|
| 112-bit | - | 2048 | 224 |
| 128-bit | AES-128 | 3072 | 256 (P-256, X25519) |
| 192-bit | AES-192 | 7680 | 384 |
| 256-bit | AES-256 | 15360 | 512+ (P-521) |

**Why asymmetric is used only for key exchange and signatures**: it relies on big-number modular exponentiation or elliptic-curve scalar multiplication, which is orders of magnitude slower than AES, and RSA can only encrypt a message smaller than its modulus (about 190 bytes for RSA-2048 with OAEP-SHA256). So it protects small values (keys, hashes), never bulk data.

### Hybrid Encryption

```
Sender                                         Recipient
1. K = random 256-bit session key
2. C = AES-GCM(K, nonce, plaintext)   (fast, any size)
3. EK = RSA-OAEP(recipient_public, K) (slow, but K is only 32 bytes)
4. send (EK, nonce, C, tag)   ------------->   5. K = RSA-OAEP-Decrypt(private, EK)
                                               6. plaintext = AES-GCM-Decrypt(K, nonce, C, tag)
```

PGP and S/MIME work this way. Modern TLS does not encrypt K with RSA; both sides derive it with ephemeral (EC)DH, which also gives forward secrecy.

### Hash Functions

A hash maps any input to a fixed-size digest. It is deterministic, has no key, cannot be reversed, and a 1-bit input change flips about half the output bits (avalanche effect).

| Property | Attacker must not be able to... |
|----------|--------------------------------|
| **Preimage resistance** | Given digest `h`, find any `m` with `H(m) = h` |
| **Second-preimage resistance** | Given `m1`, find `m2 != m1` with `H(m2) = H(m1)` |
| **Collision resistance** | Find any pair `m1 != m2` with equal digests. Birthday bound: about `2^(n/2)` work, so SHA-256 gives ~128-bit collision resistance |

| Algorithm | Digest (bits) | Status |
|-----------|---------------|--------|
| MD5 | 128 | **Broken** for collisions (practical since 2004). Checksums against accidental corruption only |
| SHA-1 | 160 | **Broken** for collisions (first public collision, SHAttered, 2017). Deprecated for certificates and signatures |
| SHA-256 / SHA-384 / SHA-512 (SHA-2) | 256 / 384 / 512 | Secure; the default choice |
| SHA-3 (Keccak) | 224 to 512 | Secure; different (sponge) design; backup to SHA-2 |
| BLAKE2 / BLAKE3 | variable | Secure and fast; BLAKE2s is used in WireGuard |

Note: MD5 and SHA-1 collisions are practical, but preimage attacks on them are not. They are still banned anywhere collisions matter (signatures, certificates, dedup of untrusted data).

**Length-extension attack**: MD5, SHA-1, SHA-256 and SHA-512 (Merkle-Damgard construction; truncated variants such as SHA-384 and SHA-3 are not affected) let an attacker who knows `H(secret || msg)` compute `H(secret || msg || padding || extra)` without the secret. That is why `H(key || msg)` is not a MAC.

### Password Hashing

Passwords have low entropy, so an attacker with a stolen database brute-forces them offline. SHA-256 is a bad choice because it is *designed to be fast* (GPUs compute billions per second).

- **Salt**: random, unique per user (16 bytes is typical), stored in plaintext next to the hash. Defeats precomputed rainbow tables and hides users who share a password.
- **Slow, tunable KDF**: use one with a work factor you raise over time.
  - **Argon2id**: memory-hard; current first choice (Argon2 won the Password Hashing Competition; Argon2id is the recommended variant).
  - **scrypt**: memory-hard.
  - **bcrypt**: widely supported; only the first 72 bytes of the password are used.
  - **PBKDF2-HMAC-SHA256**: acceptable when FIPS compliance is required; needs a very high iteration count.
- **Pepper** (optional): a secret added to every hash and kept outside the database, e.g. in an HSM or secrets manager.

### MAC and HMAC

A **Message Authentication Code** is a keyed checksum: `tag = MAC(key, message)`. Only holders of the key can create or verify tags, so it gives integrity and authentication (but not non-repudiation).

- **Plain hash vs MAC**: an attacker who changes a message can simply recompute its SHA-256. They cannot recompute an HMAC without the key.
- **HMAC** = `H((K xor opad) || H((K xor ipad) || m))`. The nested structure is immune to length extension. Used in JWT HS256, AWS request signing (SigV4), webhook signatures, TLS 1.2 PRF and HKDF.
- Compare tags in **constant time** (`hmac.compare_digest`), never with `==`, to avoid timing attacks.

### Digital Signatures

```
Signer:    sig = Sign(private_key, H(message))      -> send (message, sig)
Verifier:  Verify(public_key, H(message), sig)      -> valid / invalid
```

- Gives integrity, authentication and **non-repudiation** (only the private-key holder could have signed).
- **Signing is not "encrypting with the private key".** That analogy fits only textbook RSA; ECDSA and Ed25519 have no encryption operation at all, and real RSA signatures use different padding (PSS) from RSA encryption (OAEP).
- A signature hides nothing: the message is still readable. Need both? Sign, then encrypt (or use TLS).
- Examples: TLS certificates and CertificateVerify, code signing, JWT RS256/ES256, Git commit signing, package managers.

### Certificates and PKI

A public key alone does not prove *whose* key it is (an attacker could substitute their own). An **X.509 certificate** binds a public key to an identity (domain names in the Subject Alternative Name), with validity dates, and is signed by a **Certificate Authority (CA)**.

```
Root CA          self-signed; pre-installed in OS/browser trust store; key kept offline
   | signs
Intermediate CA  issues day-to-day certificates; can be revoked without replacing the root
   | signs
Leaf cert        SAN = www.example.com, server public key, validity, issuer, CA signature
```

The server sends leaf + intermediates; the client builds the chain to a trusted root, verifies each signature, checks dates, hostname vs SAN and revocation (CRL/OCSP). Certificate Transparency logs make mis-issued certificates publicly visible. Validation details: [SSL/TLS](./ssl-tls.md).

### Diffie-Hellman Key Exchange

Two parties agree on a shared secret over a public channel without ever sending it. Security rests on the **discrete logarithm problem**: given `g`, `p` and `g^a mod p`, finding `a` is infeasible for large `p`.

Toy example (real deployments use 2048-bit+ primes or X25519):

```
Public:  p = 23 (prime), g = 5 (generator mod 23)

Alice: secret a = 4   A = 5^4 mod 23 = 625 mod 23 = 4     --- sends A = 4 --->
Bob:   secret b = 3   B = 5^3 mod 23 = 125 mod 23 = 10    <--- sends B = 10 ---

Alice: s = B^a mod p = 10^4 mod 23 = 10000 mod 23 = 18
Bob:   s = A^b mod p = 4^3  mod 23 = 64    mod 23 = 18
Both get g^(ab) mod p = 5^12 mod 23 = 18. Eve sees p, g, 4, 10 but not a, b or 18.
```

Plain DH is **unauthenticated**: a man-in-the-middle can run one exchange with each side. Fix: the server signs its DH share with its certificate's private key (TLS 1.2 ServerKeyExchange; in TLS 1.3, CertificateVerify signs the whole handshake transcript), so the client knows who it agreed with. **ECDH** is the same idea on elliptic curves with much smaller keys.

### Perfect Forward Secrecy (PFS)

- **Without PFS** (TLS RSA key transport): the session key is encrypted with the server's long-term RSA key. An attacker who records traffic today and steals that key later decrypts every recorded session.
- **With PFS** (ephemeral DH: DHE/ECDHE): each session uses a fresh DH key pair that is deleted afterwards; the long-term key is used only to *sign*. Stealing it later lets an attacker impersonate the server going forward, but not decrypt past sessions.
- TLS 1.3 removed static RSA and static DH key exchange, so every full TLS 1.3 handshake uses ephemeral (EC)DHE (exceptions: PSK-only resumption and 0-RTT early data). WireGuard and IKEv2 also use ephemeral DH.

### Randomness and Post-Quantum Notes

- Keys, IVs, nonces, salts and tokens must come from a **CSPRNG** (`secrets`, `os.urandom`, `/dev/urandom`), never a general PRNG like Python's `random`.
- A large quantum computer running Shor's algorithm would break RSA, DH and ECC. NIST has standardized ML-KEM (Kyber) for key exchange and ML-DSA (Dilithium) for signatures, and browsers already deploy hybrid X25519 + ML-KEM key exchange in TLS 1.3 to defeat "harvest now, decrypt later". Symmetric crypto and hashes only need larger sizes (AES-256, SHA-384+).

## Comparison: Encoding vs Hashing vs MAC vs Encryption vs Signing

| | Encoding | Hashing | MAC | Encryption | Signing |
|---|----------|---------|-----|------------|---------|
| **Goal** | Representation / transport | Fingerprint, integrity check | Integrity + authenticity | Confidentiality | Integrity + authenticity + non-repudiation |
| **Key** | None | None | Shared secret | Symmetric key, or public/private pair | Private key signs, public key verifies |
| **Reversible?** | Yes, by anyone | No (one-way) | No | Yes, with the key | No (verify only) |
| **Output size** | Grows (Base64 is about 4/3 of the input) | Fixed | Fixed | About input size + nonce/tag | Fixed |
| **Examples** | Base64, URL encoding, UTF-8 | SHA-256, SHA-3 | HMAC-SHA256, Poly1305 | AES-GCM, ChaCha20-Poly1305, RSA-OAEP | Ed25519, ECDSA, RSA-PSS |

## Practical Example: TLS Uses Every Primitive

A TLS 1.3 connection: **ECDHE** (X25519) agrees on a shared secret, giving PFS; **HKDF** (built on HMAC) derives traffic keys; the server's **certificate** (signed by a CA chain) plus a **signature** over the handshake prove its identity; **AES-GCM** or **ChaCha20-Poly1305** encrypts records; hashes protect the handshake transcript. Full message flow: [SSL/TLS Handshake](./ssl-tls.md).

## Python Example (standard library)

```python
import hashlib
import hmac
import secrets

# 1. Hashing: deterministic, fixed size, one-way; tiny input change -> new digest
print(hashlib.sha256(b"hello").hexdigest())    # 2cf24dba5fb0a30e26e83b2ac5b9e29e...
print(hashlib.sha256(b"hellp").hexdigest())    # completely different (avalanche)
print(hashlib.sha3_256(b"hello").hexdigest())

# 2. HMAC: keyed integrity + authenticity
key = secrets.token_bytes(32)                  # CSPRNG, never the random module
msg = b'{"user": 42, "amount": 100}'
tag = hmac.new(key, msg, hashlib.sha256).hexdigest()

def verify(key, msg, tag):
    expected = hmac.new(key, msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, tag)  # constant-time comparison

print(verify(key, msg, tag))                               # True
print(verify(key, b'{"user": 42, "amount": 999}', tag))    # False: tampered

# 3. Password storage: random salt + slow, memory-hard KDF (scrypt)
def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return salt, dk

def check_password(password, salt, stored):
    return hmac.compare_digest(hash_password(password, salt)[1], stored)

salt, stored = hash_password("correct horse battery staple")
print(check_password("correct horse battery staple", salt, stored))  # True
print(check_password("Tr0ub4dor&3", salt, stored))                   # False

# 4. Unguessable tokens for sessions / password-reset links
print(secrets.token_urlsafe(32))
```

The standard library has no AES or RSA; in practice use a vetted library (e.g. `cryptography`'s `AESGCM`) or, better, a higher-level protocol (TLS) instead of composing primitives yourself.

## Common Pitfalls

- Treating Base64 (or any encoding) as encryption.
- Using ECB, or CBC/CTR without a MAC; reusing a GCM/ChaCha20 nonce with the same key.
- Storing passwords with fast hashes (MD5, SHA-1, SHA-256) or without a unique salt.
- Using `H(key || msg)` instead of HMAC; comparing MACs with `==`.
- Generating keys or tokens with a non-cryptographic PRNG; hard-coding keys in source code.
- Disabling certificate verification (`verify=False`) "temporarily", which turns TLS into unauthenticated DH open to MITM.
- Writing your own crypto, or your own protocol from correct primitives.

## Interview Questions

1. **Q: What is the difference between encryption, hashing and signing?**
   **A:** Encryption is reversible with a key and provides confidentiality. Hashing is a keyless one-way fingerprint used for integrity checks and (with a slow KDF) password storage. Signing uses a private key to produce a value anyone can verify with the public key, giving integrity, authenticity and non-repudiation without hiding the data.

2. **Q: What is perfect forward secrecy?**
   **A:** A property where compromise of a long-term private key does not expose past session keys. It is achieved with ephemeral Diffie-Hellman (DHE/ECDHE): each session's key pair is discarded, and the long-term key only signs the exchange. TLS 1.3 removed the non-PFS key exchanges (static RSA/DH).

3. **Q: Symmetric vs asymmetric encryption: why does TLS use both?**
   **A:** Symmetric (AES) is fast but needs a pre-shared key; asymmetric solves key distribution and identity but is orders of magnitude slower and limited in message size. TLS uses ECDHE plus certificates and signatures to authenticate and agree on a key, then AES-GCM or ChaCha20-Poly1305 for the data.

4. **Q: Why is ECB mode insecure, and what should you use instead?**
   **A:** ECB encrypts each block independently, so identical plaintext blocks produce identical ciphertext and patterns leak. Use an AEAD mode such as AES-GCM or ChaCha20-Poly1305, which also detects tampering.

5. **Q: Why not store passwords as SHA-256 hashes? What does a salt do?**
   **A:** SHA-256 is fast, so stolen hashes can be brute-forced at billions of guesses per second. Use a slow, memory-hard KDF (Argon2id, scrypt, bcrypt) with a unique random salt per user; the salt defeats rainbow tables and makes identical passwords hash differently.

6. **Q: How does an HMAC differ from a plain hash, and why not just use `SHA256(key + message)`?**
   **A:** A plain hash has no key, so an attacker can modify a message and recompute it; an HMAC requires the secret key. `SHA256(key || message)` is vulnerable to length-extension attacks, which HMAC's nested construction prevents.

7. **Q: Is a digital signature just encryption with the private key?**
   **A:** No. That is only an analogy for textbook RSA. Signature schemes (RSA-PSS, ECDSA, Ed25519) are separate algorithms that sign a hash of the message and are verified with the public key; ECDSA and Ed25519 cannot encrypt at all.

8. **Q: How does a browser decide to trust a server's certificate?**
   **A:** It builds a chain from the leaf through intermediates to a root CA in its trust store, verifying each CA signature. It also checks validity dates, that the hostname matches a SAN entry, and revocation status. The server proves it owns the certificate's key by signing the handshake.

9. **Q: How does Diffie-Hellman work, and what is its weakness?**
   **A:** Each side picks a secret exponent, sends `g^x mod p`, and raises the other's value to its own secret, both obtaining `g^(ab) mod p`; an eavesdropper would have to solve the discrete log problem. Unauthenticated DH is open to man-in-the-middle, so the exchange must be signed (certificates) or use pre-shared keys.

10. **Q: Are MD5 and SHA-1 still safe to use?**
    **A:** Not for anything security-related: practical collision attacks exist for both, which breaks signatures and certificates. Their preimage resistance still holds, but use SHA-256, SHA-3 or BLAKE2 instead; MD5 is fine only as a checksum against accidental corruption.

11. **Q: Does a MAC provide non-repudiation?**
    **A:** No. Both parties share the MAC key, so either could have produced a tag, and a third party cannot tell who did. Non-repudiation needs an asymmetric digital signature.

12. **Q: What is AEAD and what happens if you reuse a nonce with AES-GCM?**
    **A:** AEAD encrypts and authenticates in one step, also authenticating unencrypted associated data such as headers. Reusing a GCM nonce under the same key reveals the XOR of the two plaintexts and lets an attacker recover the authentication key and forge messages.

## Related Topics
- [SSL/TLS Handshake](./ssl-tls.md) - how these primitives combine in a real protocol
- [HTTP/HTTPS](./http-https.md) - HTTPS is HTTP over TLS
- [VPN Basics](./vpn.md) - IPsec and WireGuard use DH, AEAD and PFS
- [Data Encryption (System Design)](../System_Design/encryption.md) - encryption at rest and in transit, key management
- [Authentication (System Design)](../System_Design/auth.md) - password storage, tokens and JWT signing in practice
