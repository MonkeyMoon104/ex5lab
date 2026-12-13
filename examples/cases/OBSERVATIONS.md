# Observations (Windows native, MetaEditor 5.00 build 6410)

Self-authored scripts only. `DECODER_AVAILABLE` remains false. Byte diffs are not opcodes.

## What was compiled

Each of `empty`, `ret3`, `ret5`, `ret7`, `ret3_print` compiled twice with official MetaEditor64, `/log`, X64 Regular, 0 errors.

## Recompile of the identical source

Hashes never matched. Sizes moved by tens to hundreds of bytes (example: `ret3` 5722 then 5060). Overlap equality sat around 730 matching bytes out of ~5k to 6k. Shared prefix of a same-source pair was 128 bytes, then divergence.

A one-edit contrast (return 3 vs return 5) is not usable as an opcode hunt while same-source noise is this large.

## Container notes (observation only)

- Files start `EX5` then `01`.
- UTF-16LE copyright `ex5lab collab cases` at offset 168 and `1.00` at offset 680 on these builds.
- Same source, two compiles: bytes 0-127 matched. Bytes 32-47 stayed put across that recompile.
- Different source (ret3 vs ret5): first difference at offset 32 (16 bytes). Treat as a content fingerprint hypothesis, not a proven field.

## Immediate search

Little-endian int32 values 3 and 5 were not found in the ret3/ret5 bodies. A 7 at offset 101 appeared in every file including empty, so it is not the `Probe()` return.

Body entropy is high and uses all 256 byte values. That does not prove encryption.

## Held-out rule

`ret7` is reserved. Do not tune a story on ret3/ret5 and then "confirm" it on ret7 in the same sitting.

## Environment

Windows native, not Wine. If a Wine EX5 hash differs from these, that is an environment split, not decoder evidence.
