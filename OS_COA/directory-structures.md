# Directory Structures

A directory is a table that maps file names to the file system's records for those files, and its structure decides how users name, group and share files. Interviewers use this topic to check whether you understand path names, why hard links and symbolic links behave differently, and how a file system avoids cycles and dangling references.

## 🎯 Core Concepts

### What a Directory Is

- **Directory**: A special file whose contents are entries of the form *name → file*. It is the file system's symbol table.
- **Directory entry**: What the entry holds depends on the file system:
  - In Unix file systems (ext4, UFS), an entry is just **(name, inode number)**. Size, owner, permissions and block pointers live in the inode.
  - In FAT, the 32-byte directory entry itself holds the name, attributes, timestamps, size and first cluster. There is no separate inode.
- **File Control Block (FCB)**: The per-file metadata record. The directory finds the FCB; the FCB finds the data (see [File Organization Methods](./file-organization.md)).

### Operations a Directory Must Support

| Operation | What it does |
|-----------|--------------|
| Search | Find the entry for a name (needed by every `open`) |
| Create | Add an entry; must first check the name is not already used |
| Delete | Remove an entry and release the file if no other name refers to it |
| List | Return all names (and, optionally, their attributes) |
| Rename | Change a name; may move the entry to another directory |
| Traverse | Visit every directory and file, for example for backup |

The five classic structures below differ in how well they support **naming** (can two users use the same name?), **grouping** (can a user organize files?) and **sharing** (can one file appear in two places?).

## 📄 Single-Level Directory

All files of all users live in one directory.

```
                         [ root directory ]
          /        |         |         |          \
       cat       test      data      mail       records
```

- **Advantages**: Simplest possible design; search, create and delete are easy to implement.
- **Problems**:
  - **Naming**: every file needs a unique name across all users. Two users cannot both have `test`.
  - **Grouping**: no way to keep a project's files together.
- Used by early systems: MS-DOS 1.0 had a single directory per disk until subdirectories arrived in MS-DOS 2.0.

## 👥 Two-Level Directory

A **Master File Directory (MFD)**, indexed by user name, points to one **User File Directory (UFD)** per user.

```
                     [ MFD ]
            /           |           \
        user1         user2         user3
          |             |             |
      [ UFD ]       [ UFD ]       [ UFD ]
      /  |  \        /    \         |   \
   cat  bo  test   test  data      a   test
```

- **Solves naming**: `user1/test` and `user2/test` are different files.
- **Isolation**: a user searches only their own UFD, which is fast and protects users from one another.
- **Problems**:
  - Sharing is awkward: to use another user's file you must name both the user and the file.
  - Still no grouping inside a user's area.
  - System programs would have to be copied into every UFD. The usual fix is a **search path**: if a name is not found in the user's UFD, look in a special system directory. Shells still use this idea with the `PATH` variable.

## 🌳 Tree-Structured Directory

Directories can contain both files and subdirectories, to any depth. This is the structure most people picture, and it is the basis of every modern file system.

```
                              /
         +--------------------+--------------------+
        bin                  home                 etc
       /   \             /         \                \
     ls     sh        alice        bob            passwd
                     /     \          \
                  notes   projects    a.out
                              |
                          report.md
```

- **Current (working) directory**: each process has one. Names that do not start at the root are looked up relative to it.
- **Path names**:
  - **Absolute**: starts at the root, for example `/home/alice/projects/report.md`.
  - **Relative**: starts at the current directory, for example `projects/report.md` when the current directory is `/home/alice`.
  - `.` means the current directory and `..` means the parent, so `../bob/a.out` from `/home/alice` names `/home/bob/a.out`.
- **Deleting a non-empty directory** is a policy choice: refuse (Unix `rmdir` requires an empty directory) or delete everything below it (`rm -r`), which is convenient and dangerous.
- **Limitation**: a pure tree gives every file exactly one parent and one path, so two users cannot share a file or subdirectory directly.

## 🔗 Acyclic-Graph Directory

An acyclic graph allows a file or subdirectory to appear in more than one directory, as long as no cycle is formed. Sharing is done with **links**.

```
                 /home
            +------+------+
          alice          bob
            |             |
        projects      report.md   (link)
            |             |
        report.md <-------+

  One file, two paths: /home/alice/projects/report.md and /home/bob/report.md.
  An edit made through either name is visible through the other.
```

### Hard Links vs Symbolic Links

- **Hard link**: a second directory entry that points to the **same inode**. Both names are equal; neither is the "original". The inode keeps a **link count**, and the file's data is freed only when the count reaches 0 and no process has the file open.
- **Symbolic (soft) link**: a small separate file whose content is a **path name**. Opening it makes the OS resolve that path. If the target is deleted or moved, the link is left **dangling**.

```
Hard link                                    Symbolic link

 dir entry "notes.txt" --+                     dir entry "soft.txt" --> inode 88
                         +--> inode 42                                 (type: symlink,
 dir entry "hard.txt" ---+    link count = 2                            data: "notes.txt")
                              data blocks                                    |
                                                                             v
                                                                 resolve "notes.txt" by name
```

The demo below (Python 3, Linux or macOS) shows the difference:

```python
import os
import tempfile

os.chdir(tempfile.mkdtemp())
with open("notes.txt", "w") as f:
    f.write("hello\n")

os.link("notes.txt", "hard.txt")     # hard link: a second name for the same inode
os.symlink("notes.txt", "soft.txt")  # symbolic link: a new file that stores a path

print("same inode:     ", os.stat("notes.txt").st_ino == os.stat("hard.txt").st_ino)
print("link count:     ", os.stat("notes.txt").st_nlink)
print("soft.txt stores:", os.readlink("soft.txt"))

os.remove("notes.txt")               # remove one name; the inode survives
print("after deleting notes.txt")
print("  hard.txt reads:", open("hard.txt").read().strip())
print("  link count:    ", os.stat("hard.txt").st_nlink)
print("  soft.txt works:", os.path.exists("soft.txt"))  # follows the link: dangling
```

Output:

```
same inode:      True
link count:      2
soft.txt stores: notes.txt
after deleting notes.txt
  hard.txt reads: hello
  link count:     1
  soft.txt works: False
```

The shell equivalents are `ln notes.txt hard.txt` and `ln -s notes.txt soft.txt`; `ls -li` shows inode numbers and link counts.

### Problems an Acyclic Graph Introduces

- **Aliasing**: a file has several path names, so a traversal (backup, disk-usage count) may visit it more than once. Tools detect hard links by remembering (device, inode) pairs.
- **Deletion**: if one name is removed, what happens to the others? Hard links use the **reference count**; symbolic links are simply left dangling, and the OS reports an error when one is used.
- **Keeping it acyclic**: Unix does not let users create hard links to directories. The only extra directory links are `.` and `..`, which the file system itself maintains. That rule alone guarantees the hard-link graph has no cycles.

## ♾️ General-Graph Directory

If links to directories are allowed without restriction, cycles can form:

```
   +--> /home/alice
   |         |
   |       docs
   |         |
   +----- backup      (backup is a link to /home/alice: a cycle)

   /home/alice/docs/backup/docs/backup/docs/backup/... never ends
```

- **Infinite traversal**: a search or backup could loop forever. Fixes: do not follow links during traversal, or limit the depth.
- **Garbage**: a cycle that is cut off from the root can keep non-zero reference counts even though nothing can reach it. Reference counting cannot reclaim it; the file system needs **garbage collection** (mark everything reachable from the root, then free the rest), which is very slow on a large disk.
- **How real systems avoid this**: Unix forbids hard links to directories, so only **symbolic** links can form a cycle. Symbolic links are not counted in reference counts, so they never cause garbage. Traversal tools such as `find` do not follow symbolic links by default, and the kernel stops a path lookup that follows too many symbolic links (Linux gives up with the error `ELOOP` after 40).

## ⚖️ Comparison of Directory Structures

| Structure | Same name for different users | Grouping | Sharing | Main problem |
|-----------|------------------------------|----------|---------|--------------|
| Single-level | No | No | Trivial (everything is shared) | Name collisions |
| Two-level | Yes | No | Awkward (user + file name) | No subdirectories |
| Tree | Yes | Yes | No direct sharing | One path per file |
| Acyclic graph | Yes | Yes | Yes, via links | Aliasing, deletion and dangling links |
| General graph | Yes | Yes | Yes, unrestricted | Cycles: infinite traversal, garbage collection |

### Hard Link vs Symbolic Link

| Property | Hard link | Symbolic link |
|----------|-----------|---------------|
| What it is | Another directory entry for the same inode | A separate file containing a path |
| Own inode | No (shares the target's) | Yes |
| Target deleted | Data survives until the last link is removed | Link dangles |
| Across file systems | No (inode numbers are only unique within one file system; `link()` fails with `EXDEV`) | Yes |
| To a directory | Not allowed for users in Unix | Allowed |
| Affects link count | Yes | No |
| Extra lookup cost | None | Must resolve the stored path |

## 🧭 Path Name Resolution

To open `/usr/local/bin/python`, the file system walks the path one component at a time:

```
root inode (known location, e.g. inode 2 on ext4)
  -> read root directory data, find "usr"    -> inode of /usr
  -> read /usr directory data, find "local"  -> inode of /usr/local
  -> read /usr/local data, find "bin"        -> inode of /usr/local/bin
  -> read /usr/local/bin data, find "python" -> inode of the file
```

Each component costs one read of the directory's data and one read of the next inode. Without caching, every `open` would be very expensive, so operating systems cache recent lookups. Linux keeps a **dentry cache** (name → inode) and an inode cache in memory, so a repeated lookup of a popular path usually needs no disk I/O at all.

## ⚙️ Directory Implementation

### Linear List

Entries are stored one after another in the directory file.

- **Search**: O(n) comparisons. Creating a file needs a full search too, to make sure the name is not taken.
- **Delete**: mark the entry unused, or move the last entry into its slot.
- **Advantage**: simple. **Disadvantage**: slow for large directories.
- A sorted list allows binary search and sorted listings but makes inserts costly; a balanced tree (B-tree) keeps both fast.

### Hash Table

A hash of the file name indexes into a table of entries (with a linear list or chaining for collisions).

- **Search, insert, delete**: O(1) on average.
- **Problems**: collisions, and a fixed-size table must be rehashed when it fills. A chained-overflow table (each bucket is a linked list) avoids rehashing at the cost of longer chains.
- Listing is unordered, so `ls` must sort the names itself.

### What Real File Systems Do

- **FAT**: a linear list of 32-byte entries.
- **ext3/ext4**: a linear list for small directories; with the `dir_index` feature, large directories get an **HTree**, a hash-keyed tree of fixed depth.
- **NTFS**: directory entries are kept in a **B+ tree** sorted by name.

| Implementation | Search | Insert | Listing in order | Used by |
|----------------|--------|--------|------------------|---------|
| Linear list | O(n) | O(n) (duplicate check) | Needs sorting | FAT, small ext4 directories |
| Hash table | O(1) average | O(1) average | Needs sorting | ext3/ext4 HTree (hash-keyed tree) |
| B-tree / B+ tree | O(log n) | O(log n) | Yes | NTFS, XFS |

## 🔌 Mounting

A file system must be **mounted** before its files can be accessed. Mounting attaches the root of the file system on a device to a directory, the **mount point**, in the existing tree.

```
Before:                                  After: mount /dev/sdb1 /mnt/usb

/                                        /
+-- home                                 +-- home
+-- mnt                                  +-- mnt
    +-- usb      (empty directory)           +-- usb      <- root of /dev/sdb1
                                                 +-- photos
                                                 +-- music
```

- The OS checks that the device holds a valid file system, then records the mount in its **mount table**. Path resolution consults the mount table whenever it crosses a mount point.
- If the mount-point directory already contained files, they are **hidden, not deleted**, and reappear after unmounting.
- Unix builds one tree from many devices (`mount`, `umount`, `/etc/fstab` for mounts at boot). Windows gives each volume a drive letter (`C:`, `D:`) and can also mount a volume onto an empty NTFS folder.
- A file system that is busy (a process has a file open or a current directory inside it) cannot normally be unmounted.

## 🧮 Solved Problems

### Problem 1: Disk Reads to Open a File

**Given**: Open `/usr/local/bin/python`. The root inode is already in memory. Each directory fits in one disk block, each inode read is one disk access, and nothing else is cached. (a) How many disk reads are needed to get the file's inode? (b) How many to read its first data block?

```
1. root directory data block      -> finds "usr"
2. inode of /usr
3. /usr directory data block      -> finds "local"
4. inode of /usr/local
5. /usr/local directory block     -> finds "bin"
6. inode of /usr/local/bin
7. /usr/local/bin directory block -> finds "python"
8. inode of python
9. first data block of python
```

**Answer**: (a) **8** reads, (b) **9** reads. In general, with the root inode cached, a path with *k* components costs **2k** reads to reach the final inode (one directory block and one inode per component), plus more if a directory spans several blocks.

### Problem 2: Linear List vs Hash Table

**Given**: A directory with 10,000 entries. (a) Average comparisons for a successful search in a linear list? (b) Comparisons when creating a new file? (c) With a chained hash table of 1,000 buckets?

```
(a) Successful search, linear list: average (n + 1) / 2 = 10,001 / 2 = 5,000.5 comparisons
(b) Create: must confirm the name is absent -> all n = 10,000 comparisons
(c) Hash table: load factor α = 10,000 / 1,000 = 10 entries per bucket
      unsuccessful search (create): about α = 10 comparisons
      successful search:            about 1 + α/2 = 6 comparisons
```

**Answer**: (a) **5,000.5**, (b) **10,000**, (c) about **10** for a create and **6** for a successful search. If entries are 32 bytes in 4 KiB blocks, the linear list also spans ⌈10,000 / 128⌉ = **79 blocks**, so an uncached failed search reads all 79.

### Problem 3: Link Count of a Directory

**Given**: On ext4, `/home/alice` contains 3 subdirectories and 5 regular files. What is the link count of `/home/alice`?

```
1  the entry "alice" in /home
1  the entry "." inside /home/alice
3  the entry ".." inside each of the 3 subdirectories
-----
5
```

**Answer**: **5** (= 2 + number of subdirectories). Regular files do not add to a directory's link count. This rule holds on traditional Unix file systems such as ext4; some newer file systems report directory link counts differently, so tools should not depend on it.

## 🎯 Interview Questions & Answers

### Q1: What does a directory entry contain?
**Answer:** A directory entry maps a file name to the file's metadata record, and what it stores depends on the file system. In Unix file systems it is only the name and an inode number; the inode holds the size, owner, permissions, timestamps and block pointers. In FAT the 32-byte entry itself holds the name, attributes, timestamps, size and first cluster. Keeping metadata out of the entry (the Unix design) is what makes hard links possible: two entries can point to the same inode.

### Q2: Compare single-level, two-level and tree-structured directories.
**Answer:** A single-level directory puts every file in one namespace, a two-level directory gives each user a separate directory, and a tree allows arbitrarily nested subdirectories. Single-level fails as soon as two users want the same name. Two-level solves naming and isolates users but allows no grouping and makes sharing awkward. A tree adds grouping, a current directory and relative path names, but gives each file only one path, so sharing needs the links of an acyclic graph.

### Q3: What is the difference between a hard link and a symbolic link?
**Answer:** A hard link is a second directory entry pointing to the same inode, while a symbolic link is a separate file that stores the path of its target. All hard links are equal, the data survives until the last one is removed, and hard links cannot span file systems or point to directories. A symbolic link has its own inode, works across file systems and to directories, but dangles if the target is deleted or moved. Hard links change the link count; symbolic links do not.

### Q4: Why can't a normal user create a hard link to a directory in Unix?
**Answer:** Because hard links to directories could create cycles, and the file system relies on the directory graph being acyclic. With a cycle, traversals such as `find` or backups could loop forever, `..` would become ambiguous, and an unreachable cycle could keep non-zero link counts forever, so its space would never be freed without a full garbage-collection pass. Forbidding them keeps the graph acyclic for free. The only directory hard links are `.` and `..`, which the file system creates itself.

### Q5: You delete the original file. What happens to its hard link and to its symbolic link?
**Answer:** The hard link still works, because it refers to the inode, while the symbolic link breaks, because it refers to the name. Deleting the "original" only removes one name and drops the link count from 2 to 1; the data is freed only when the count reaches 0 and no process has the file open. The symbolic link still exists but now points to a path that does not exist, so opening it fails with "No such file or directory". If a new file is later created with the same name, the symbolic link silently points to that new file.

### Q6: How many disk reads does it take to open `/a/b/c/d.txt` if only the root inode is cached and each directory fits in one block?
**Answer:** 8 disk reads. Each of the 4 components needs one read of the parent directory's data block and one read of the component's inode:

```
root dir block -> inode a -> a's dir block -> inode b -> b's dir block
-> inode c -> c's dir block -> inode d.txt          = 4 × 2 = 8 reads
```

Reading the first byte of the file adds a 9th read. Real systems cache directory entries and inodes, so repeated lookups usually need no disk reads.

### Q7: How does a general-graph directory handle cycles?
**Answer:** It needs both a safe traversal rule and garbage collection, which is why most systems prevent cycles instead. Traversals must skip links or cap the depth so they cannot loop. Reference counts can stay non-zero on a cycle that nothing reachable points to, so reclaiming it needs a mark-and-sweep pass over the whole file system, which is very slow on a large disk. Unix avoids the problem by allowing cycles only through symbolic links, which are not reference-counted and which the kernel stops following after a fixed number (40 on Linux, error `ELOOP`).

### Q8: You mount a USB drive on `/mnt/data`, which already had files in it. Are those files lost?
**Answer:** No, they are hidden, not deleted. While the drive is mounted, path resolution reaching `/mnt/data` switches to the root of the mounted file system, so the old contents cannot be reached by name. After `umount /mnt/data` they are visible again. Processes that had those files open before the mount can still use them through their open file descriptors.

---
[← Back to Main Guide](./README.md) | [← Previous: File Organization Methods](./file-organization.md) | [Next: Disk Scheduling Algorithms →](./disk-scheduling.md)

**Related Topics:**

- [File Organization Methods](./file-organization.md) - Inodes, FCBs and block allocation that directory entries point to
- [Disk Scheduling Algorithms](./disk-scheduling.md) - Why the disk reads in path resolution are expensive
- [Paging](./paging.md) - Another multi-level lookup structure, with the TLB playing the role of the dentry cache
- [Deadlock Management](./deadlock-management.md) - Cycle detection in graphs, used here for directory cycles
