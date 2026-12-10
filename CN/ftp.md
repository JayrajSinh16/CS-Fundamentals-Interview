# FTP Modes

Brief: FTP (File Transfer Protocol) keeps a long-lived **control connection** on TCP port 21 for commands and replies, and opens a separate TCP **data connection** for every file transfer or directory listing. In active mode the server connects back to the client to open the data connection; in passive mode the client connects to the server. Passive mode works through NAT and firewalls, so it is the default today. Plain FTP sends everything, passwords included, in cleartext, so FTPS or SFTP are used instead.

## Detailed Theory

### Control vs Data Connections
- **Control connection**: from a client ephemeral port to server TCP 21. It stays open for the whole session and carries text commands (`USER`, `RETR`, ...) and 3-digit replies, each line ending in CRLF.
- **Data connection**: a new TCP connection for each transfer (`RETR`, `STOR`, `LIST`, ...). In the default stream mode, closing the connection marks end-of-file, so every transfer needs a fresh connection.
- Sending control "out of band" means commands such as `ABOR` can be issued while data is flowing.
- FTP is **stateful**: for the session, the server remembers the login, current directory, transfer type and data-connection mode. Compare HTTP, which is stateless.

### Active Mode (PORT)
```
Client 192.168.1.10                                      Server 203.0.113.5
 :50123 ---------- TCP connect ------------------------------> :21   control
        <--------- 220 Service ready ------------------------
        ---------- USER alice ------------------------------->
        <--------- 331 Password required --------------------
        ---------- PASS s3cret ------------------------------>        (cleartext!)
        <--------- 230 Logged in ----------------------------
 client starts listening on :50000
        ---------- PORT 192,168,1,10,195,80 ----------------->        195*256 + 80 = 50000
        <--------- 200 PORT command successful --------------
        ---------- RETR report.pdf -------------------------->
        <--------- 150 Opening BINARY mode data connection --
 :50000 <========= TCP connect FROM port 20 ================= :20   data (server-initiated)
        <========= file bytes, then server closes ===========
        <--------- 226 Transfer complete --------------------
```
- `PORT h1,h2,h3,h4,p1,p2` tells the server "connect to me at IP h1.h2.h3.h4, port p1*256 + p2".
- The server opens the data connection **from port 20** to the client's port.
- The extended form, which also handles IPv6, is `EPRT |2|2001:db8::10|50000|` (1 = IPv4, 2 = IPv6).

### Passive Mode (PASV / EPSV)
```
Client 192.168.1.10                                      Server 203.0.113.5
        ... control connection and login on :21 as above ...
        ---------- PASV ------------------------------------->
        <--------- 227 Entering Passive Mode (203,0,113,5,195,149)    server listens on
                                                                      195*256 + 149 = 50069
 :50124 ========== TCP connect =============================> :50069  data (client-initiated)
        ---------- RETR report.pdf -------------------------->
        <--------- 150 Opening BINARY mode data connection --
        <========= file bytes, then server closes ===========
        <--------- 226 Transfer complete --------------------
```
- `EPSV` returns only a port: `229 Entering Extended Passive Mode (|||50069|)`. The client reuses the control connection's IP, so EPSV works with IPv6 and never leaks a private server IP.
- In passive mode the server's data port is a high port it picked, not port 20.

### Active vs Passive
| Aspect | Active (PORT/EPRT) | Passive (PASV/EPSV) |
|--------|--------------------|---------------------|
| Who opens the data connection | Server -> client | Client -> server |
| Server data port | 20 | Random high port (from a configured range) |
| Client data port | Port the client announced | Any ephemeral port |
| Firewall/NAT on client side | Breaks (unsolicited inbound connection) | Works (all connections outbound) |
| Firewall on server side | Easy (allow outbound from 20) | Must allow the passive port range inbound |
| Today | Rare | Default in browsers (historically), curl, Python ftplib, most GUIs |

### Why Active Mode Breaks Behind NAT and Firewalls
- The data connection is **inbound** to the client. Stateful firewalls and home NAT routers drop unsolicited inbound connections.
- The `PORT` command carries the client's **private** address (`192.168.1.10`) inside the payload. NAT rewrites IP headers, not application payloads, so the server tries to connect to an unroutable address.
- An **FTP ALG** (application layer gateway), such as the Linux `nf_conntrack_ftp` helper, reads `PORT` and `227` lines on the control channel, rewrites the address and opens a pinhole for the expected data connection. It **cannot** read an encrypted FTPS control channel, so FTPS in active mode through NAT usually fails.
- Passive mode moves the problem to the server side, which the administrator controls: open a fixed passive port range and advertise the public IP.
```
# /etc/vsftpd.conf
pasv_enable=YES
pasv_min_port=50000
pasv_max_port=50100
pasv_address=203.0.113.5     # public IP to put in 227 replies when the server is behind NAT
```
- If a NATed server advertises its private IP in `227`, clients cannot connect. Fix it with `pasv_address`, or use EPSV. Many clients, including Python's ftplib, ignore the IP in a 227 reply and reuse the control connection's IP.
- `425 Can't open data connection`, or a hang right after `PASV`/`LIST`, is the classic symptom of a data-connection firewall problem.

### Transfer Type: ASCII vs Binary
- `TYPE A` (ASCII): text travels as NVT-ASCII with CRLF line endings, and the receiver converts them to its local convention (LF on Unix). This is the default type in the original specification.
- `TYPE I` (image/binary): bytes are copied exactly. Use it for everything except text files that need line-ending conversion.
- Sending a binary file (zip, jpg, exe) in ASCII mode **corrupts it**, because bytes that look like CR/LF get rewritten. Most modern clients default to binary. In command-line clients the commands are `ascii` and `binary`.

### Common Commands
| Protocol command | Client command | Purpose |
|------------------|----------------|---------|
| `USER` / `PASS` | login | Authenticate (cleartext in plain FTP) |
| `CWD` / `CDUP` / `PWD` | `cd` / `cd ..` / `pwd` | Navigate |
| `LIST` / `NLST` / `MLSD` | `ls`, `dir` | Listing: human-readable / names only / machine-readable |
| `RETR` / `STOR` / `APPE` | `get` / `put` / `append` | Download / upload / append |
| `DELE`, `MKD`, `RMD`, `RNFR` + `RNTO` | `delete`, `mkdir`, `rmdir`, `rename` | File management |
| `TYPE A` / `TYPE I` | `ascii` / `binary` | Transfer type |
| `PORT`, `EPRT` / `PASV`, `EPSV` | `passive` toggle | Data-connection mode |
| `REST <offset>` | `reget`, resume | Restart a transfer from a byte offset |
| `SIZE`, `MDTM`, `FEAT`, `NOOP` | - | Size, modification time, feature list, keep-alive |
| `AUTH TLS`, `PBSZ 0`, `PROT P` | - | Explicit FTPS |
| `ABOR`, `QUIT` | `bye` / `quit` | Abort transfer, end session |

### Reply Codes
| First digit | Meaning | Common codes |
|-------------|---------|--------------|
| 1xx | Positive preliminary: started, another reply follows | 150 About to open data connection; 125 Data connection already open |
| 2xx | Positive completion | 200 OK; 220 Service ready; 221 Goodbye; 226 Transfer complete, closing data connection; 227/229 Entering (extended) passive mode; 230 Logged in; 234 AUTH accepted; 250 File action OK; 257 "path" created |
| 3xx | Positive intermediate: send more | 331 User OK, need password; 350 Pending further info (`RNFR`, `REST`) |
| 4xx | Transient negative: may retry | 421 Service not available; 425 Can't open data connection; 426 Transfer aborted |
| 5xx | Permanent negative | 500 Syntax error; 502 Not implemented; 530 Not logged in; 550 File unavailable (not found / no permission) |

### Anonymous FTP
- Log in as `anonymous` (or `ftp`). By convention the password is an email address. Used for read-only public download areas such as software mirrors.
- Mostly replaced by HTTPS; major browsers removed FTP support around 2021. Disable it in vsftpd with `anonymous_enable=NO`.

### Security Problems with Plain FTP
- **Cleartext**: username, password, commands and file contents are visible to anyone sniffing; Wireshark shows `PASS s3cret` directly. There is no integrity protection either.
- **Bounce attack**: a `PORT` command naming a third-party host makes the server connect there, which can be used for port scanning or to get around ACLs. Modern servers refuse PORT addresses other than the client's.
- **Firewall complexity**: dynamic data ports need ALGs or wide port ranges.

### Secure Alternatives: FTPS, SFTP, SCP
**Explicit FTPS** starts as plain FTP on port 21 and upgrades with a command (reply text varies by server):
```
C: AUTH TLS
S: 234 AUTH TLS successful
   ... TLS handshake on the control connection ...
C: USER alice / PASS s3cret      (now encrypted)
C: PBSZ 0                        (required before PROT; always 0 with TLS)
S: 200 PBSZ=0
C: PROT P                        (P = Private: encrypt data connections too; C = Clear)
S: 200 Protection level set to P
```

| | Port(s) | Security | Data connections | Notes |
|--|---------|----------|------------------|-------|
| FTP | 21 + data ports | None | Separate per transfer | Legacy |
| FTPS explicit | 21 (`AUTH TLS`) + data ports | TLS upgrade | Separate, TLS when `PROT P` | Standardised in RFC 4217; same firewall pain as FTP |
| FTPS implicit | 990 (989 for active data) | TLS from the first byte | Separate | Legacy; not part of RFC 4217 |
| SFTP | 22 | SSH | None: one connection, multiplexed | A different protocol, not FTP |
| SCP | 22 | SSH | None | Copy only (no listing or resume); legacy protocol |
| TFTP | UDP 69 | None, no auth | Lock-step blocks (512 bytes by default) | PXE boot, network device configs and firmware |

- **SFTP is not "FTP over SSH".** It is the SSH File Transfer Protocol: binary request/response packets (open, read, write, close, readdir, stat, rename, remove) exchanged over an SSH channel as the `sftp` **subsystem**. It has no FTP commands, no FTP reply codes, no PORT/PASV and no second connection. It uses SSH authentication (passwords or keys) and host-key verification.
- Real "FTP over SSH" means tunnelling FTP's control connection through SSH port forwarding. The dynamically negotiated data connections do not go through the tunnel unless extra work is done, which is why nobody does it.
- In OpenSSH, `sshd_config` enables the server side with `Subsystem sftp internal-sftp`, often with `ChrootDirectory` to jail users. Since OpenSSH 9.0 the `scp` command uses the SFTP protocol underneath; `scp -O` forces the legacy protocol.
- Choose SFTP when you control both ends: one port, SSH keys, easy to firewall. Choose FTPS when partners or legacy systems require FTP semantics with TLS certificates.

## Practical Examples

### Command Line
```
# curl uses passive mode by default
curl -u alice -O ftp://ftp.example.com/pub/report.pdf         # download (prompts for password)
curl -u alice -T notes.txt ftp://ftp.example.com/upload/      # upload
curl -u alice -P - ftp://ftp.example.com/pub/                 # active (PORT), "-" = control IP
curl -u alice --ssl-reqd ftp://ftp.example.com/pub/           # explicit FTPS, fail if no TLS
curl -u alice ftps://ftp.example.com/pub/                     # implicit FTPS (port 990)

# OpenSSH
sftp alice@files.example.com                                  # interactive: ls, cd, get, put, bye
sftp -P 2222 alice@files.example.com                          # non-default port (capital P)
scp report.pdf alice@files.example.com:/srv/upload/
```

### Python ftplib
```python
import ssl
from ftplib import FTP, FTP_TLS

def ftp_demo(host, user, password, port=21):
    with FTP(timeout=10) as ftp:                  # leaving the block sends QUIT
        ftp.connect(host, port)                   # control connection to TCP 21
        print(ftp.getwelcome())                   # "220 ..." banner
        ftp.login(user, password)                 # USER / PASS -- sent in cleartext!
        ftp.set_pasv(True)                        # default; False = active mode (PORT)
        print(ftp.nlst())                         # PASV + NLST on a new data connection
        with open("report.pdf", "wb") as f:       # TYPE I (binary) + RETR
            ftp.retrbinary("RETR report.pdf", f.write)
        with open("notes.txt", "rb") as f:        # TYPE I + STOR
            ftp.storbinary("STOR notes.txt", f)

def ftps_demo(host, user, password):
    ctx = ssl.create_default_context()            # FTP_TLS's own default does NOT verify certs
    with FTP_TLS(host, context=ctx, timeout=10) as ftps:
        ftps.login(user, password)                # sends AUTH TLS first, then USER / PASS
        ftps.prot_p()                             # PBSZ 0 + PROT P: encrypt the data channel too
        print(ftps.nlst())
```
Run against a test server, `ftp_demo` sends: `USER`, `PASS`, `TYPE A`, `PASV`, `NLST`, `TYPE I`, `PASV`, `RETR`, `TYPE I`, `PASV`, `STOR`, `QUIT`. Every transfer gets its own PASV and data connection. `ftps_demo` adds `AUTH TLS` before `USER`, and `PBSZ 0` and `PROT P` after login.

## Interview Questions

1. **Q: Why does FTP use two connections?**
   **A:** Commands and replies go over a persistent control connection (TCP 21), and file data goes over a separate data connection opened per transfer. This keeps control out of band, so you can abort or query mid-transfer, and lets stream mode mark end-of-file simply by closing the data connection.

2. **Q: What is the difference between active and passive mode?**
   **A:** In active mode the client sends `PORT` with its IP and port, and the server connects back to it from port 20. In passive mode the client sends `PASV`/`EPSV`, the server replies with a port it is listening on, and the client makes the connection. Passive keeps every connection outbound from the client, so it works behind NAT and firewalls.

3. **Q: Why does active mode break behind NAT or a firewall?**
   **A:** The server opens an inbound connection to the client, which stateful firewalls and NAT routers drop. The `PORT` payload also contains the client's private IP, which NAT does not rewrite. An FTP ALG can patch both, but only while the control channel is unencrypted.

4. **Q: Decode `227 Entering Passive Mode (203,0,113,5,195,149)`.**
   **A:** The server is listening at 203.0.113.5 on port 195 x 256 + 149 = 50069, and the client should open the data connection there. The `PORT` command uses the same h1,h2,h3,h4,p1,p2 encoding in the other direction.

5. **Q: What breaks if you transfer a binary file in ASCII mode?**
   **A:** ASCII mode converts line endings (CRLF to and from the local convention), so bytes in the binary that happen to equal CR or LF are altered and the file is corrupted. Use `TYPE I` (binary) for everything except plain text that needs conversion.

6. **Q: Why is SFTP not FTP over SSH but a different protocol?**
   **A:** SFTP is the SSH File Transfer Protocol, a binary packet protocol with its own operations (open, read, write, readdir) that runs as an SSH subsystem inside a single SSH connection on port 22. It shares no commands, reply codes or data-connection model with FTP. Tunnelling actual FTP through SSH would be "FTP over SSH", and its separate data connections make that impractical.

7. **Q: What is the difference between explicit and implicit FTPS?**
   **A:** Explicit FTPS connects to port 21 in plaintext and upgrades with `AUTH TLS`, then `PBSZ 0` and `PROT P` to encrypt the data channel. Implicit FTPS starts TLS immediately on port 990 and is a legacy, non-standardised variant. Both still use separate data connections, so firewall issues remain.

8. **Q: SFTP vs SCP?**
   **A:** Both run over SSH on port 22. SCP is a simple copy protocol with no directory listing, resume or rename. SFTP is a full remote file-system protocol. Modern OpenSSH (9.0 and later) implements the `scp` command on top of SFTP.

9. **Q: What are the security problems with plain FTP?**
   **A:** Credentials, commands and data travel in cleartext with no integrity protection. The `PORT` command enables bounce attacks, and the dynamic data ports complicate firewalls. Use SFTP or FTPS instead.

10. **Q: Which port does the server use for data in each mode?**
    **A:** In active mode the server connects from port 20. In passive mode it listens on a random high port, usually from a configured range such as 50000-50100, that it announces in the 227/229 reply. The control connection is always on 21.

11. **Q: How do you run an FTP server behind NAT so passive mode works?**
    **A:** Configure a fixed passive port range, forward or open it on the firewall along with port 21, and make the server advertise its public IP in 227 replies (vsftpd `pasv_address`). Clients that support EPSV avoid the IP problem entirely.

12. **Q: How is TFTP different from FTP?**
    **A:** TFTP runs over UDP port 69 with no authentication and no directory listing. It sends fixed-size blocks (512 bytes by default), each acknowledged before the next is sent. It is used for PXE booting and network device configs, never across untrusted networks.

## Related Topics
- [NAT](./nat.md) - why server-initiated data connections fail and how ALGs rewrite payloads
- [Firewalls](./firewalls.md) - stateful inspection and FTP helper modules
- [SSL/TLS](./ssl-tls.md) - the TLS layer used by FTPS
- [Port Numbers](./port-numbers.md) - 20/21, 989/990, 22, 69 and ephemeral ranges
- [TCP vs UDP](./tcp-vs-udp.md) - FTP/SFTP on TCP vs TFTP on UDP
