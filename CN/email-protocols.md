# Email Protocols

Brief: Email is sent with SMTP, a push protocol in which mail servers store and forward each message hop by hop, finding the next hop through DNS MX records. Users read mail with a pull protocol: POP3 downloads messages, while IMAP keeps them on the server and syncs folders across devices. SPF, DKIM and DMARC, published as DNS TXT records, let receivers check that a message really comes from the domain it claims.

## Detailed Theory

### Architecture
```
 SENDER'S PROVIDER                                    RECIPIENT'S PROVIDER
 +-----+ SMTP 587/465 +-----+   +-----+  DNS MX lookup  +-----+   +-----+   +---------+
 | MUA |------------->| MSA |-->| MTA |---------------->| MTA |-->| MDA |-->| Mailbox |
 +-----+  + AUTH      +-----+   +-----+  SMTP on 25     +-----+   +-----+   +---------+
                                                                                 ^
                                                    IMAP 993 / POP3 995 (pull)   |
                                                                              +-----+
                                                                              | MUA |
                                                                              +-----+
```

| Role | Full name | Job | Examples |
|------|-----------|-----|----------|
| MUA | Mail User Agent | Compose and read mail | Outlook, Thunderbird, Apple Mail |
| MSA | Mail Submission Agent | Accept mail from authenticated users (587/465); may add missing Date/Message-ID | Usually the same software as the MTA |
| MTA | Mail Transfer Agent | Relay server to server over SMTP (25); queue and retry | Postfix, Exim, Sendmail, Exchange |
| MDA | Mail Delivery Agent | Store mail in the mailbox; run filters (Sieve) | Dovecot (LDA/LMTP), procmail |

- Webmail replaces the MUA-to-server legs with HTTPS. Mail between domains still travels over SMTP.
- SMTP pushes mail toward the recipient. POP3 and IMAP pull it from the recipient's mailbox.

### SMTP
- Text commands and 3-digit replies over TCP. EHLO starts an Extended SMTP (ESMTP) session in which the server lists its extensions; the legacy HELO does not.
- **Store and forward**: an MTA that replies `250` after DATA has taken responsibility for the message. It queues the message and, on temporary (4xx) failures, keeps retrying, typically for about 4-5 days, before giving up and sending a bounce (DSN/NDR) to the envelope sender.
- **Envelope vs headers**: `MAIL FROM` and `RCPT TO` form the envelope, used for routing and bounces (it becomes `Return-Path`). The `From:`, `To:` and `Subject:` lines inside DATA are just content and can differ from the envelope. Bcc works this way: the recipient gets a `RCPT TO` but appears in no header.
- During DATA, the message ends with a line containing only `.`. A line in the body that starts with `.` gets an extra dot (dot-stuffing).

#### SMTP Session (submission on port 587, Postfix-style replies)
```
S: 220 smtp.example.com ESMTP Postfix
C: EHLO laptop.example.org
S: 250-smtp.example.com
S: 250-SIZE 52428800
S: 250-STARTTLS
S: 250-ENHANCEDSTATUSCODES
S: 250 8BITMIME                          (a space after the code marks the last line)
C: STARTTLS
S: 220 2.0.0 Ready to start TLS
   ... TLS handshake ...
C: EHLO laptop.example.org               (EHLO must be repeated after TLS)
S: 250-smtp.example.com
S: 250-AUTH PLAIN LOGIN                  (AUTH is often offered only inside TLS)
S: 250 8BITMIME
C: AUTH PLAIN AGFsaWNlQGV4YW1wbGUuY29tAHMzY3JldA==    (base64 of "\0alice@example.com\0s3cret")
S: 235 2.7.0 Authentication successful
C: MAIL FROM:<alice@example.com>
S: 250 2.1.0 Ok
C: RCPT TO:<bob@example.net>
S: 250 2.1.5 Ok
C: DATA
S: 354 End data with <CR><LF>.<CR><LF>
C: From: Alice <alice@example.com>
C: To: Bob <bob@example.net>
C: Subject: Hello
C:
C: Hi Bob.
C: .
S: 250 2.0.0 Ok: queued as 4F2A1C3B9
C: QUIT
S: 221 2.0.0 Bye
```
The `2.1.0`-style numbers are enhanced status codes, which give finer detail than the 3-digit code.

| Code | Meaning | Code | Meaning |
|------|---------|------|---------|
| 220 | Service ready (greeting) | 421 | Service unavailable, closing (try later) |
| 221 | Closing connection | 450 / 451 | Mailbox busy / local error; retry (greylisting uses 4xx) |
| 235 | Authentication succeeded | 530 | Authentication required |
| 250 | Requested action OK | 535 | Authentication credentials invalid |
| 334 | AUTH challenge (base64) | 550 | Mailbox unavailable / rejected (policy, unknown user) |
| 354 | Start mail input | 552 / 554 | Storage or size exceeded / transaction failed |

**4xx = temporary** (the sender queues and retries). **5xx = permanent** (the sender bounces immediately).

### Ports and TLS
| Port | Purpose | Security |
|------|---------|----------|
| 25 | MTA-to-MTA relay | Opportunistic STARTTLS; no user AUTH (accepts mail for its own domains only) |
| 587 | Message submission (MUA -> MSA) | STARTTLS, then AUTH required |
| 465 | Message submission | Implicit TLS from the first byte (RFC 8314 prefers it for submission) |
| 110 / 995 | POP3 / POP3 over TLS | 995 = implicit TLS |
| 143 / 993 | IMAP / IMAP over TLS | 993 = implicit TLS |

- Many ISPs and cloud providers block **outbound port 25** from end-user and VM addresses to stop spam bots. Clients must submit on 587 or 465.
- **STARTTLS** upgrades a plaintext connection. If the client does not insist on TLS, a man-in-the-middle can strip `STARTTLS` from the EHLO reply and force plaintext (a downgrade attack). Implicit TLS on 465, 993 and 995 avoids this.
- Between MTAs, TLS is opportunistic and certificates are usually not verified. **MTA-STS** (a policy fetched over HTTPS) and **DANE** (TLSA records protected by DNSSEC) let a domain demand verified TLS.
- A server that relays mail for anyone without authentication is an **open relay**. Spammers abuse such servers, and they end up on blocklists.

### MX Lookup
1. The sending MTA takes the domain from `RCPT TO` (`bob@example.net` -> `example.net`) and queries its MX records.
2. It tries the hosts in order of preference, **lowest number first**. Hosts with equal preference share the load at random.
3. It resolves the chosen host to A/AAAA and connects on port 25. If that host refuses, times out or returns 4xx, it tries the next MX. If every MX fails, the message stays queued for a later retry.
4. If the domain has no MX record, the MTA falls back to the domain's own A/AAAA record (implicit MX). A **null MX** (`MX 0 .`) says the domain accepts no mail. An MX target must be a hostname, not an IP address or a CNAME.
```
$ dig +short MX example.net      # illustrative output
10 mx1.example.net.
20 mx2.example.net.              # backup, used if mx1 is unreachable
```

### POP3 vs IMAP
| Aspect | POP3 | IMAP |
|--------|------|------|
| Ports | 110 / 995 (TLS) | 143 / 993 (TLS) |
| Model | Download to one client, usually delete from server | Mail stays on server; clients sync |
| Multiple devices | Poor (each device has its own copy, no shared state) | Good: read/flagged/deleted state and folders synced |
| Folders | Inbox only | Server-side folders, search on the server |
| Partial fetch | Whole message (`TOP` gives headers + n lines) | Headers only, a single MIME part, one attachment |
| Push | No (client polls) | `IDLE` extension: server notifies of new mail |
| Server storage / complexity | Low / simple | High / stateful, more complex |
| Typical commands | `USER`, `PASS`, `STAT`, `LIST`, `RETR`, `DELE`, `QUIT` | Tagged: `a1 LOGIN`, `a2 SELECT INBOX`, `a3 FETCH 1 BODY[HEADER]`, `a4 LOGOUT` |
| Replies | `+OK` / `-ERR` | `a1 OK` / `NO` / `BAD`; untagged `* ...` data |

Choose IMAP for multiple devices and webmail-style use. POP3 suits a single device, offline archiving, or keeping little mail on the server. JMAP is a newer JSON-over-HTTPS alternative to IMAP.

### MIME
- Original Internet mail is 7-bit ASCII text with lines of at most 998 characters plus CRLF. **MIME** adds headers so a message can carry non-ASCII text, HTML and binary attachments.
- `Content-Type`: `text/plain; charset=utf-8`, `text/html`, `image/png`, `application/pdf`, or `multipart/*` with a `boundary`.
- `Content-Transfer-Encoding`: `7bit`, `8bit`, `quoted-printable` (mostly-ASCII text), or `base64` (binary data; grows the size by about 33%, so a 10 MB file becomes roughly 13.7 MB on the wire, including line breaks).
- `multipart/mixed` = body + attachments. `multipart/alternative` = the same content as plain text and HTML, with the last part preferred. `multipart/related` = HTML plus inline images.
- Non-ASCII header text uses encoded-words, for example `Subject: =?UTF-8?B?...?=`.
```
MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="OUTER"

--OUTER
Content-Type: multipart/alternative; boundary="ALT"

--ALT
Content-Type: text/plain; charset="utf-8"

Hi Bob, report attached.
--ALT
Content-Type: text/html; charset="utf-8"

<p>Hi Bob, report <b>attached</b>.</p>
--ALT--
--OUTER
Content-Type: application/pdf
Content-Transfer-Encoding: base64
Content-Disposition: attachment; filename="report.pdf"

JVBERi0xLjcgZmFrZQ==
--OUTER--
```

### SPF, DKIM and DMARC
SMTP lets anyone write any `From:`. These three DNS-published mechanisms let a receiver verify a sending domain.

**SPF (Sender Policy Framework)** lists which IP addresses may send for a domain. The receiver checks the connecting IP against the domain in the envelope `MAIL FROM`, or the HELO name when MAIL FROM is empty, as it is for bounces.
```
example.com.  IN TXT  "v=spf1 ip4:203.0.113.0/24 include:_spf.google.com -all"
```
- Qualifiers: `+` pass (the default), `-` fail, `~` softfail, `?` neutral. A domain must have only one SPF record, and evaluating it may take at most 10 DNS-querying mechanisms (`include`, `a`, `mx`, `ptr`, `exists`, `redirect`); exceeding that gives a permerror.
- Weaknesses: SPF breaks when mail is forwarded, because the forwarder's IP is not listed, and it never looks at the visible `From:` header.

**DKIM (DomainKeys Identified Mail)**: the sending server signs a hash of the body and selected headers with a private key. The receiver fetches the public key from `<selector>._domainkey.<domain>`.
```
DKIM-Signature: v=1; a=rsa-sha256; c=relaxed/relaxed; d=example.com; s=s1;
        h=from:to:subject:date; bh=<body hash>; b=<signature>
s1._domainkey.example.com.  IN TXT  "v=DKIM1; k=rsa; p=MIIBIjANBgkqh...AQAB"
```
- A valid signature proves that the `d=` domain signed the message and that the signed parts were not modified. It survives plain forwarding, but breaks if a mailing list edits the subject or body. Selectors allow key rotation and let several senders (such as an email service provider) each use their own key.
- DKIM signs the message. It does not encrypt anything.

**DMARC** is a policy published at `_dmarc.<domain>`. It tells receivers what to do when a message fails DMARC (no aligned SPF or DKIM pass), and where to send reports.
```
_dmarc.example.com.  IN TXT  "v=DMARC1; p=quarantine; rua=mailto:dmarc-reports@example.com; adkim=r; aspf=r"
```
- `p=none` (monitor only), `quarantine` (send to spam) or `reject`. `sp=` sets the policy for subdomains. `rua=` receives daily aggregate XML reports and `ruf=` receives failure reports.
- **DMARC passes if at least one of these holds:** SPF passes **and** the MAIL FROM domain aligns with the `From:` domain, **or** DKIM passes **and** the `d=` domain aligns with the `From:` domain.
- **Alignment**: relaxed (`r`, the default) requires the same organizational domain, so `bounce.example.com` aligns with `example.com`. Strict (`s`) requires an exact match.
- Rollout: publish `p=none`, read the reports, fix every legitimate sender, then move to `quarantine` and finally `reject`. Gmail and Yahoo have required bulk senders to have SPF, DKIM and a DMARC record since 2024.

#### Worked Example: Alignment (visible `From: news@example.com`)
| Scenario | SPF (domain checked) | SPF aligned? | DKIM (`d=`) | DKIM aligned? | DMARC |
|----------|----------------------|--------------|-------------|---------------|-------|
| Sent from example.com's own servers | pass (example.com) | yes | pass (example.com) | yes | **pass** |
| Email service provider, default setup | pass (esp-mail.net) | no | pass (esp-mail.net) | no | **fail** -> policy applied |
| Email service provider with custom DKIM | pass (esp-mail.net) | no | pass (example.com) | yes | **pass** |
| Spoofer, MAIL FROM `x@attacker.net` | pass (attacker.net) | no | none | - | **fail** |

The last row shows why SPF alone does not stop spoofing: the attacker's own domain passes SPF, and only DMARC alignment ties the result to the visible `From:`. Receivers record the results in a header such as `Authentication-Results: mx.example.net; spf=pass smtp.mailfrom=example.com; dkim=pass header.d=example.com; dmarc=pass header.from=example.com`.

## Practical Examples: Testing
```
# Submission on 587: openssl sends EHLO + STARTTLS itself, then you type commands
openssl s_client -starttls smtp -connect smtp.example.com:587 -crlf -quiet
EHLO laptop.example.org
AUTH PLAIN AGFsaWNlQGV4YW1wbGUuY29tAHMzY3JldA==
MAIL FROM:<alice@example.com>
RCPT TO:<bob@example.net>
DATA
...
QUIT

# Implicit TLS (465 submission, 993 IMAP, 995 POP3)
openssl s_client -connect smtp.example.com:465 -crlf -quiet
openssl s_client -connect imap.example.com:993 -crlf -quiet     # then: a1 LOGIN user pass

# Build the AUTH PLAIN string: base64("\0username\0password") -- encoding, not encryption
printf '\0alice@example.com\0s3cret' | base64

# DNS checks
dig +short MX example.com
dig +short TXT example.com                  # SPF lives here
dig +short TXT _dmarc.example.com
dig +short TXT s1._domainkey.example.com    # DKIM key for selector s1
```
- `-crlf` sends CRLF line endings as SMTP requires. Without `-quiet` (or `-ign_eof`), s_client treats a line beginning with `Q` or `R` as its own command (quit or renegotiate), so typing `RCPT TO` would not reach the server. Either keep `-quiet` or type commands in lowercase, which SMTP accepts.

## Interview Questions

1. **Q: What is the difference between IMAP and POP3?**
   **A:** POP3 (110/995) downloads messages to one client and usually deletes them from the server, with no folders or shared state. IMAP (143/993) keeps mail on the server and syncs folders, read/flag state and partial fetches across every device. Use IMAP for multiple devices; POP3 is simpler and uses little server storage.

2. **Q: What happens end to end when you send an email?**
   **A:** The MUA submits to the MSA on 587 (STARTTLS + AUTH) or 465. The outbound MTA looks up the recipient domain's MX records and relays over SMTP on port 25 to the receiving MTA, which runs SPF/DKIM/DMARC and spam checks and hands the message to the MDA for the mailbox. The recipient's MUA then fetches it with IMAP or POP3.

3. **Q: Ports 25, 587 and 465: what is each for?**
   **A:** 25 is server-to-server relay. 587 is client submission that upgrades with STARTTLS and requires AUTH. 465 is client submission over implicit TLS from the first byte. ISPs often block outbound 25 from home and cloud addresses, so clients use 587 or 465.

4. **Q: What is the role of SPF, DKIM and DMARC?**
   **A:** SPF authorises which IP addresses may send for the envelope domain. DKIM cryptographically signs the message under a `d=` domain so receivers can detect tampering. DMARC requires at least one of them to pass and align with the visible `From:` domain, publishes the policy for failures (none, quarantine or reject), and provides reporting.

5. **Q: Why can a spoofed email pass SPF and still fail DMARC?**
   **A:** SPF checks only the envelope MAIL FROM domain, which the attacker can set to a domain they control. DMARC also requires that domain (or DKIM's `d=`) to align with the `From:` header, and it does not.

6. **Q: What is the difference between the envelope sender and the From header?**
   **A:** The envelope (`MAIL FROM`, `RCPT TO`) is what SMTP servers use for routing and bounces. The headers are part of the message content that users see. They can differ legitimately (mailing lists, Bcc, email service providers) or maliciously (spoofing).

7. **Q: How does the sending server find where to deliver mail?**
   **A:** It queries the recipient domain's MX records, tries them in order of preference (lowest number first, random among equal values), and falls back to the domain's A/AAAA record if there is no MX. If every host fails temporarily, the message is queued and retried.

8. **Q: What is STARTTLS and what is its weakness?**
   **A:** A command that upgrades an existing plaintext connection to TLS on the same port. If the client does not require TLS, an attacker can remove the STARTTLS capability from the EHLO reply and keep the session in plaintext. Implicit TLS ports, or MTA-STS/DANE between servers, prevent this.

9. **Q: Why does email need MIME and base64?**
   **A:** SMTP and the message format were designed for 7-bit ASCII text with limited line lengths. MIME defines content types, multipart bodies and transfer encodings so that HTML, non-ASCII text and binary attachments can be sent, at the cost of about 33% size overhead for base64.

10. **Q: What do 4xx and 5xx SMTP replies mean to a sending server?**
    **A:** 4xx is a temporary failure: the sender keeps the message queued and retries, which greylisting exploits. 5xx is permanent: the sender stops and returns a bounce to the envelope sender.

11. **Q: Why does forwarding break SPF, and what about DKIM?**
    **A:** The forwarder re-sends from its own IP, which the original domain's SPF record does not list. DKIM usually survives because the signature travels with the message, unless the forwarder (often a mailing list) changes signed headers or the body. ARC lets intermediaries record the original authentication results.

12. **Q: Is SMTP push or pull?**
    **A:** Push: the sender connects to the receiver and delivers. POP3 and IMAP are pull protocols used by the recipient to fetch from their own mailbox.

## Related Topics
- [DNS](./dns.md) - MX and TXT records that drive delivery, SPF, DKIM and DMARC
- [SSL/TLS](./ssl-tls.md) - STARTTLS vs implicit TLS handshakes
- [Port Numbers](./port-numbers.md) - 25, 587, 465, 110/995, 143/993 in context
- [TCP/IP Model](./tcp-ip-model.md) - where SMTP, POP3 and IMAP sit in the stack
