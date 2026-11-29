#!/usr/bin/env python3
"""Locate the auto-play branch address of a Persona 5 Dancing build by code fingerprint.

Usage:
    python find_addr.py --base <baseline.elf> --va 0x8111B6FC --target <target.elf> [--window 48]

`--base` is an ELF where the address is already known (e.g. the Asian 1.00 eboot, or the
JP 1.00 eboot - their code is byte-identical around this instruction).
`--target` is the ELF whose address you want to find (e.g. the JP 1.03 eboot).

The tool takes `--window` bytes around the known address from the baseline, searches the target
ELF for that exact byte sequence, and prints the corresponding virtual address.
If the exact fingerprint is not found it retries with shorter windows (32/24/16 bytes).
"""
import argparse
import struct


def load_elf(path):
    data = open(path, "rb").read()
    if data[:4] != b"\x7fELF":
        raise SystemExit(f"{path} is not an ELF file")
    e_phoff, = struct.unpack_from("<I", data, 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 42)
    segs = []
    for i in range(e_phnum):
        p_type, p_off, p_va, p_pa, p_fsz, p_msz, p_fl, p_al = struct.unpack_from(
            "<8I", data, e_phoff + i * 32)
        if p_type == 1:  # PT_LOAD
            segs.append((p_off, p_va, p_fsz))
    return data, segs


def va2file(segs, va):
    for off, sva, fsz in segs:
        if sva <= va < sva + fsz:
            return off + (va - sva)
    return None


def file2va(segs, foff):
    for off, sva, fsz in segs:
        if off <= foff < off + fsz:
            return sva + (foff - off)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--va", required=True, type=lambda s: int(s, 0))
    ap.add_argument("--target", required=True)
    ap.add_argument("--window", type=int, default=48)
    args = ap.parse_args()

    base, base_segs = load_elf(args.base)
    target, target_segs = load_elf(args.target)

    foff = va2file(base_segs, args.va)
    if foff is None:
        raise SystemExit("address not found in baseline segment table")

    for win in (args.window, 32, 24, 16):
        half = win // 2
        needle = base[foff - half: foff + half]
        pos = target.find(needle)
        if pos < 0:
            print(f"window {win}: no exact match")
            continue
        target_va = file2va(target_segs, pos + half)
        print(f"window {win}: found at file offset 0x{pos:x} -> VA 0x{target_va:08X}")
        print(f"  baseline VA 0x{args.va:08X}  ->  target VA 0x{target_va:08X}")
        print(f"  cheat offset to use with $B200 0: {target_va - 0x81000000:08X}")
        return

    raise SystemExit("fingerprint not found; try another baseline or a shorter window")


if __name__ == "__main__":
    main()
