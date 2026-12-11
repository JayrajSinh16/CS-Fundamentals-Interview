# CS Fundamentals Interview Questions & Answers

**210+ topics** of computer science fundamentals for technical interviews and campus placements: **Computer Networks, Operating Systems, DBMS & SQL, OOP & Java, System Design and REST APIs**. Topics are explained with comparison tables, diagrams and code examples, and every Networks, OS, DBMS and OOP page includes interview questions with model answers.

[![Read online](https://img.shields.io/badge/read-online-3949ab?style=flat)](https://jayrajsinh16.github.io/CS-Fundamentals-Interview/)
[![GitHub stars](https://img.shields.io/github/stars/JayrajSinh16/CS-Fundamentals-Interview?style=flat)](https://github.com/JayrajSinh16/CS-Fundamentals-Interview/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Contributions welcome](https://img.shields.io/badge/contributions-welcome-brightgreen.svg?style=flat)](./CONTRIBUTING.md)

> **Read it as a website:** [jayrajsinh16.github.io/CS-Fundamentals-Interview](https://jayrajsinh16.github.io/CS-Fundamentals-Interview/), with search, dark mode and one page per topic.
>
> ⭐ If this helps your preparation, **star the repo** so other people can find it too.

## Subjects

| Subject | Topics | What it covers |
|---------|:------:|----------------|
| [Computer Networks](./CN/) | 35 | OSI and TCP/IP models, IP addressing and subnetting, TCP vs UDP, the TCP handshake, flow and congestion control, DNS, HTTP/HTTPS, TLS, NAT, routing, ARP, DHCP |
| [Operating Systems & COA](./OS_COA/) | 15 | Processes and threads, CPU scheduling, critical sections, semaphores and mutexes, deadlocks, paging, segmentation, virtual memory, thrashing, cache memory |
| [DBMS & SQL](./DBMS/) | 20 | ACID, normalization, keys, indexes, transactions and locking, SQL joins, subqueries, query optimization, sharding vs replication, SQL vs NoSQL |
| [OOP & Java](./OOPS/) | 30 | The four pillars of OOP, interfaces vs abstract classes, JDK/JRE/JVM, memory management and garbage collection, collections, multithreading, exceptions, Java 8+ |
| [System Design](./System_Design/) | 63 | Scalability, CAP theorem, load balancers, caching, sharding and replication, message queues, microservices patterns, stream processing, and case studies (Twitter, WhatsApp, YouTube, Uber, Instagram, LinkedIn, web crawler) |
| [REST API Design](./REST_API/) | 47 | REST principles, HTTP methods and status codes, authentication (JWT, OAuth 2.0), CORS, idempotency, pagination, rate limiting, caching, versioning, testing |

Planned for Operating Systems & COA: file systems, disk scheduling, and computer architecture beyond caches (pipelining, RISC vs CISC, interrupts, RAID).

## Most Asked Topics

Short on time? Start with these.

- **Networks:** [OSI model](./CN/osi-model.md) · [TCP vs UDP](./CN/tcp-vs-udp.md) · [TCP handshake](./CN/tcp-handshake-termination.md) · [DNS](./CN/dns.md) · [HTTP vs HTTPS](./CN/http-https.md) · [Subnetting](./CN/subnetting-cidr.md)
- **Operating Systems:** [Process vs thread](./OS_COA/process-vs-thread.md) · [CPU scheduling](./OS_COA/cpu-scheduling.md) · [Semaphores vs mutex](./OS_COA/semaphores-mutex.md) · [Deadlocks](./OS_COA/deadlock-management.md) · [Paging](./OS_COA/paging.md) · [Virtual memory](./OS_COA/virtual-memory.md)
- **DBMS:** [ACID](./DBMS/acid-properties.md) · [Normalization](./DBMS/normalization.md) · [Indexes](./DBMS/types-of-indexes.md) · [SQL joins](./DBMS/sql-joins.md) · [Concurrency problems](./DBMS/concurrency-problems.md) · [SQL vs NoSQL](./DBMS/sql-vs-nosql.md)
- **OOP & Java:** [Encapsulation](./OOPS/encapsulation.md) · [Inheritance](./OOPS/inheritance.md) · [Polymorphism](./OOPS/polymorphism.md) · [Abstraction](./OOPS/abstraction.md) · [Interfaces](./OOPS/interfaces.md) · [Garbage collection](./OOPS/garbage-collection.md)
- **System Design:** [Scalability](./System_Design/scalability.md) · [CAP theorem](./System_Design/cap-theorem.md) · [Load balancers](./System_Design/load-balancers.md) · [Caching strategies](./System_Design/caching-strategies.md) · [Sharding](./System_Design/sharding-strategies.md) · [Interview tips](./System_Design/interview-tips.md)
- **REST APIs:** [REST principles](./REST_API/rest-principles.md) · [HTTP methods](./REST_API/http-methods.md) · [Status codes](./REST_API/http-status-codes.md) · [JWT](./REST_API/jwt-tokens.md) · [Idempotency](./REST_API/idempotency.md) · [Question bank](./REST_API/interview-questions.md)

## Study Plans

### One week before your interview

| Day | Focus | Read |
|:---:|-------|------|
| 1 | Network models and transport | [OSI model](./CN/osi-model.md), [TCP/IP model](./CN/tcp-ip-model.md), [TCP vs UDP](./CN/tcp-vs-udp.md), [TCP handshake](./CN/tcp-handshake-termination.md) |
| 2 | The web stack | [DNS](./CN/dns.md), [HTTP/HTTPS](./CN/http-https.md), [SSL/TLS](./CN/ssl-tls.md), [IP addressing](./CN/ip-addressing.md), [Subnetting](./CN/subnetting-cidr.md) |
| 3 | Processes and concurrency | [Process vs thread](./OS_COA/process-vs-thread.md), [CPU scheduling](./OS_COA/cpu-scheduling.md), [Critical section](./OS_COA/critical-section.md), [Semaphores and mutexes](./OS_COA/semaphores-mutex.md), [Deadlocks](./OS_COA/deadlock-management.md) |
| 4 | Memory | [Paging](./OS_COA/paging.md), [Segmentation](./OS_COA/segmentation.md), [Virtual memory](./OS_COA/virtual-memory.md), [Thrashing](./OS_COA/thrashing.md), [Cache memory](./OS_COA/cache-memory.md) |
| 5 | Databases | [ACID](./DBMS/acid-properties.md), [Normalization](./DBMS/normalization.md), [Indexes](./DBMS/types-of-indexes.md), [SQL joins](./DBMS/sql-joins.md), [Locking](./DBMS/locking-mechanisms.md) |
| 6 | OOP and Java | [Encapsulation](./OOPS/encapsulation.md), [Inheritance](./OOPS/inheritance.md), [Polymorphism](./OOPS/polymorphism.md), [Abstraction](./OOPS/abstraction.md), [Collections](./OOPS/collections-framework.md), [Exceptions](./OOPS/exception-hierarchy.md) |
| 7 | System design basics | [Scalability](./System_Design/scalability.md), [CAP theorem](./System_Design/cap-theorem.md), [Load balancers](./System_Design/load-balancers.md), [Caching](./System_Design/caching-strategies.md), then one case study such as [Twitter](./System_Design/twitter-design.md) |

### The night before

Skim the **Interview Questions** section of each Networks, OS, DBMS and OOP page you studied, the [System Design interview questions](./System_Design/system-design-interview-questions.md) for day 7, and the quick references: [HTTP methods cheat sheet](./REST_API/http-methods-cheat.md) and [status codes](./REST_API/status-codes-quick.md).

## What's Inside

- Theory explained with comparison tables; every System Design page also has diagrams
- Code examples in Java, Python, C and SQL, and HTTP request and response examples on the REST API pages
- Interview questions with model answers on every Computer Networks, Operating Systems, DBMS and OOP & Java page
- For System Design and REST APIs, start with the question banks: [System Design interview questions](./System_Design/system-design-interview-questions.md), [System Design interview tips](./System_Design/interview-tips.md) and [REST API interview questions](./REST_API/interview-questions.md). Answered questions for the other System Design and REST API pages are planned.

Who it's for: students preparing for campus placements, engineers preparing for interviews at product companies, and anyone who wants a quick, accurate revision of CS fundamentals.

## Repository Structure

```
CS-Fundamentals-Interview/
├── CN/               # Computer Networks
├── OS_COA/           # Operating Systems & Computer Architecture
├── DBMS/             # Database Management Systems & SQL
├── OOPS/             # Object-Oriented Programming & Java
├── System_Design/    # System design concepts & case studies
├── REST_API/         # REST API design & development
└── website/          # Builds the website version of these pages
```

Each subject folder has a `README.md` with its full topic list.

## Contributing

Found an error? Want to add a topic? Contributions are welcome!

1. Fork the repository and create a branch from `main`
2. Make your change, following the page format and checklist in **[CONTRIBUTING.md](./CONTRIBUTING.md)**
3. Open a Pull Request. `main` is protected, so every change is reviewed by the maintainer before it is merged

## Support

- **Found a mistake?** [Open an issue](https://github.com/JayrajSinh16/CS-Fundamentals-Interview/issues)
- **Have a question or a topic request?** [Start a discussion](https://github.com/JayrajSinh16/CS-Fundamentals-Interview/discussions)
- **Found it useful?** ⭐ Star the repo and share it with friends who are preparing for interviews

## License

This project is licensed under the [MIT License](./LICENSE).
