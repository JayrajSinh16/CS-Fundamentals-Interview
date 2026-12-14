# Contributing

Thanks for helping improve this repository. The most useful contributions are fixes to wrong or outdated answers. A wrong answer in interview prep does more harm than a missing one. New topics are welcome too.

Using an AI coding agent? Point it to [`AGENTS.md`](https://github.com/JayrajSinh16/CS-Fundamentals-Interview/blob/main/AGENTS.md), which sums up these rules and how to build the site.

## How Changes Get In

`main` is protected. Every change goes through a pull request and must be approved by the repository owner (see [`.github/CODEOWNERS`](https://github.com/JayrajSinh16/CS-Fundamentals-Interview/blob/main/.github/CODEOWNERS)) before it is merged.

1. Fork the repository and create a branch from `main`, for example `fix/dns-root-servers` or `docs/os-file-systems`.
2. Make your change and check it against the checklist below.
3. Open a pull request against `main`. Say what you changed and why. For factual fixes, include a source (an RFC, official documentation, a standard textbook).
4. Address review comments. Pushing new commits dismisses an earlier approval, so the final version is always the one that was reviewed.

Keep each pull request focused: one topic, or one kind of fix across several files. Small PRs are reviewed faster.

Found a problem but don't want to fix it yourself? [Open an issue](https://github.com/JayrajSinh16/CS-Fundamentals-Interview/issues) with the file name, the wrong statement and, if you can, a source.

## Repository Layout

| Folder | Subject |
|--------|---------|
| `CN/` | Computer Networks |
| `DBMS/` | Database Management Systems |
| `OOPS/` | Object-Oriented Programming (Java) |
| `OS_COA/` | Operating Systems and Computer Organization |
| `REST_API/` | REST API design |
| `System_Design/` | System Design |

Each folder has a `README.md` that lists every topic page in that folder.

## Writing a Topic Page

### File and Links
- One topic per file, named in lowercase kebab-case: `tcp-vs-udp.md`, `deadlock-management.md`.
- Use relative links between pages: `[DNS](./dns.md)`, `[Load Balancers](../System_Design/load-balancers.md)`. Every link must resolve.
- When you add a page, also:
  - list it in the folder's `README.md`
  - update the topic count for that folder in the root `README.md`
  - if the topic was listed as *(planned)*, turn it into a link

### Structure
Each folder has its own established style. **Match the style of the folder you are writing in.** Read two or three existing pages there first. Every page, in any folder, has:

1. An `# H1` title that matches the name used in the folder README.
2. A short summary of the topic in two to four sentences.
3. Theory sections with examples. Use diagrams (ASCII in plain code fences), comparison tables and code where they help.
4. An **Interview Questions** section in which **every question has an answer**.
5. Optionally, links to related topics.

Interview questions are formatted differently in each folder:

| Folder | Summary line | Question format |
|--------|--------------|-----------------|
| `CN/` | `Brief:` line under the title | `1. **Q: ...**` with `   **A:** ...` on the next line (3-space indent), ending with a `## Related Topics` section |
| `REST_API/` | Short paragraph | `### Q: ...` heading, answer or answer framework below (as in `System_Design/`) |
| `DBMS/`, `OOPS/`, `OS_COA/` | Short paragraph | `### Q1: ...` heading, answer in the paragraph below |
| `System_Design/` | Short paragraph | `### Q: ...` heading, answer or answer framework below |

### Content Checklist
- [ ] Facts are correct and current. If something is deprecated or historic, say so; don't present it as current practice.
- [ ] Worked examples (subnetting, scheduling, page tables, checksums and so on) have been recomputed and the numbers add up.
- [ ] Code compiles or runs as shown. Any output printed on the page is real output, or is clearly labelled as illustrative.
- [ ] Commands name the OS they are for (Linux / macOS / Windows) when the syntax differs.
- [ ] Example IP addresses and domains use documentation ranges (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `example.com`) unless a real address is the point.
- [ ] Every interview question has an answer.
- [ ] All relative links resolve.
- [ ] The file is UTF-8 with LF line endings and ends with a single newline.

## License

By contributing, you agree that your contributions are licensed under the repository's [MIT License](./LICENSE).
