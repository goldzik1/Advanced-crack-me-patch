# Defeating a Heavily Protected Windows Crackme

A compact reverse-engineering walkthrough of a native x64 crackme protected with a custom loader, VM-style obfuscation, encrypted data, anti-debugging, integrity checks, timing checks, and runtime code modification.

**Goal:** make the program print `correct`.

**Result:** the supplied patched executable prints `correct` for arbitrary input and exits with status `0`.

> This repository demonstrates a patch/output bypass. It does **not** recover the original password and does not fully lift the VM.

## Quick demo

From a Windows x64 console:

```bat
original\crackme.exe test123
pound sand

patch\crackme_FINAL.exe test123
correct
```

Rebuild the patched binary using only Python's standard library:

```bat
python patch\apply_patch.py
```

## What is in the repository?

| Path | Purpose |
|---|---|
| `original/crackme.exe` | Original challenge binary |
| `patch/crackme_FINAL.exe` | Verified output-patched binary |
| `patch/apply_patch.py` | Deterministic patcher with an input-hash check |
| `patch/payload.c` | Readable C reference for the injected payload |
| `analysis/main_decompiled.txt` | Hex-Rays output for the main routine |

## Binary overview

- 64-bit native Windows executable, MSVC/C++, 5,256,192 bytes.
- Original SHA-256: `188c0cb5f8db15dddd36bddbfb6eedc6bba21c4a04295f129d7f25121275e94e`.
- Large ordinary `.text` section containing the native runtime and challenge logic.
- `.xyvm0`: approximately 411 KB of executable protection code/data.
- `.xyvm1`: approximately 2.78 MB of high-entropy executable data.
- Custom entry point at `0x140509000`; the protected loader eventually transfers control to the original entry point at `0x140129DA0`.
- Main challenge routine: `0x140009EB0`.

A global decompilation/string sweep is unnecessarily expensive here. The practical approach is to start at the real entry-point stub, locate the original-OEP transfer, and follow only the relevant call chain.

## Protection layers and weak points

| Protection | What the binary does | Practical weak point |
|---|---|---|
| Import/API obfuscation | Walks PEB/LDR structures and resolves DLLs/exports with ROR-13 hashes (`0x140509651`, `0x1405096B7`). | Identify the resolver once and label its outputs. There is no need to resolve every hash to understand the password check. |
| Anti-debugging | PEB flags, `NtQueryInformationProcess`, `NtQueryInformationThread`, debug-register inspection, API-hook checks, and `RDTSC` timing. | Detection is concentrated around `0x140509344` and feeds a single policy reaction. Neutralizing that result is more efficient than patching every check. |
| Timing and deliberate exceptions | `RDTSC` + `LFENCE`, `UD2`, `RaiseException`, and deliberate access violations. | For normal execution, the policy value at RVA `0x509740` controls the `UD2` behavior. For the final output patch, the loader is simply never entered. |
| Anti-tamper/integrity | CRC32 over the first `0x750` bytes of the loader; expected value stored at `0x140509750`. | One result controls the reaction. Patch the comparison/policy or skip the check, rather than trying to hide every byte modification. |
| Encrypted strings/data | Encrypted blobs are copied from `.rdata` into runtime buffers and decrypted on demand. | Use cross-references to their constructors and consumers. Decryption is unnecessary if the objective is only to redirect control flow or output. |
| Self-modifying/runtime decryption | `VirtualProtect`, `FlushInstructionCache`, and conditional XOR modification based on anti-debug flags. | Dump after initialization when needed, or execute a new entry point before this logic. A runtime transformation does not prevent replacing the file entry point. |
| Control-flow obfuscation and VM | Large jump-driven regions, thunks, data tables, and custom `.xyvm*` sections make full decompilation noisy. | Work from call sites, function boundaries, and the original-OEP transfer. The security-relevant main routine remains understandable native x64. |
| Password validation | `main` passes processed input to `0x140027B00`; its `AL` result selects success/failure. | A single choke point at `0x14000A131`–`0x14000A133` controls the branch. |

## Relevant main-routine flow

```text
0x140009EB0  main: argv[1] when argc == 2, otherwise console input
0x140009040  input processing
0x140003E80  buffer/vector operation
0x140027B00  validation/transformation, result in AL
0x14000A131  test al, al
0x14000A133  jnz 0x14000A28B       ; success path
               ...                 ; otherwise "pound sand"
```

The failure string is dynamically decrypted. The success path uses a separate encrypted output/decryption path, so simply flipping the branch is not a reliable way to obtain `correct` for arbitrary input.

## Final bypass: replace the entry point

For the stated goal, the shortest reliable solution is an **output patch**:

1. Place an 83-byte payload in executable padding at VA `0x1401ADEE0` (file offset `0x1AD2E0`).
2. The payload builds `correct\r\n` on the stack.
3. It calls existing imports: `GetStdHandle(-11)`, `WriteFile(..., 8, ...)`, and `ExitProcess(0)`.
4. Change `IMAGE_OPTIONAL_HEADER.AddressOfEntryPoint` from RVA `0x509000` to RVA `0x1ADEE0`.

The custom loader, VM, anti-debugging, CRC check, and password validation are never executed.

This illustrates the central weakness of client-side protection: without an external trust anchor, sufficiently motivated modification of the executable can bypass even expensive defensive machinery.

## Why not recover the password?

That is a different, substantially larger objective: it would require following the transformation/validation routine and possibly lifting additional VM-protected operations. The requested goal was to print `correct`, so this repository demonstrates the direct solution rather than spending most of the work on irrelevant layers.

## Verification

The final binary was executed with `test123`:

```text
correct
```

Exit status: `0`.

Patched binary SHA-256:

```text
ADC273BFEA516C4C63B63B9B826C6BD46175645BE6A64D62B07E78E2CC8DA85C
```

## Scope and safety

The analysis and patch are specific to the included binary hash. Run challenge binaries only in an appropriate analysis environment. The patched executable intentionally bypasses the original challenge logic and is supplied for educational demonstration.
