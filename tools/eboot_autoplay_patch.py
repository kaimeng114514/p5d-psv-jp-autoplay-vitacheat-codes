#!/usr/bin/env python3
"""Alternative to the VitaCheat code: patch the auto-play branch directly inside an eboot ELF and
rebuild a plain SELF that rePatch can load.

This is only needed if you do not want to use VitaCheat (e.g. you have no plugin).  The result is
an eboot with AUTO PLAY permanently enabled.

Usage:
    python eboot_autoplay_patch.py --elf <decrypted eboot ELF> --va 0x8111A0EC \
        --template <plain SELF template (FAGDec output)> --out <patched SELF>

The `--va` is the address of the `ands r1,fp,#0x40 / beq ...` instruction:
    Asian 1.00 : 0x8111B6FC
    JP 1.00    : 0x8111B6FC
    JP 1.03    : 0x8111A0EC
Use tools/find_addr.py to obtain it for other versions.
"""
import argparse
import struct
import zlib


def build_self(base, elf):
    """Wrap an ELF into a SCE SELF using a known plain SELF as header template.

    Segments are zlib-compressed, the control-info NPDRM digest is filled with the ELF SHA-256
    and the SELF digest entry is zeroed (this is the layout that rePatch/plain-SELF loading needs).
    """
    from hashlib import sha256
    (magic, version, sdk_type, header_type, metadata) = struct.unpack_from("<IIHHI", base, 0)
    assert magic == 0x454353, "template is not a SCE SELF"
    (header_len, elf_filesize, self_filesize, unknown, self_offset, appinfo_offset, elf_offset,
     phdr_offset, shdr_offset, section_info_offset, sceversion_offset, controlinfo_offset,
     controlinfo_size, padding) = struct.unpack_from("<14Q", base, 16)

    e_phoff, = struct.unpack_from("<I", elf, 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", elf, 42)
    assert e_phentsize == 32 and e_phnum > 0

    ph = []
    for i in range(e_phnum):
        p_type, p_off, p_va, p_pa, p_fsz, p_msz, p_fl, p_al = struct.unpack_from(
            "<8I", elf, e_phoff + i * 32)
        ph.append((p_type, p_off, p_fsz))

    old = []
    for i in range(e_phnum):
        o, l, comp, enc = struct.unpack_from("<4Q", base, section_info_offset + i * 32)
        old.append((o, l, comp, enc))

    comp = [zlib.compress(elf[off:off + fsz], 9) if fsz else b"" for _, off, fsz in ph]

    order = sorted(range(e_phnum), key=lambda i: old[i][0])
    new_off = [0] * e_phnum
    cur = header_len
    for i in order:
        off = max(old[i][0], cur)
        off = (off + 0xF) & ~0xF
        new_off[i] = off
        cur = off + len(comp[i])

    total = header_len + e_phoff + e_phnum * e_phentsize
    for i in range(e_phnum):
        total = max(total, new_off[i] + len(comp[i]))
    out = bytearray(total)
    out[0:header_len] = base[0:header_len]
    struct.pack_into("<Q", out, 32, total)   # self_filesize
    struct.pack_into("<Q", out, 24, total)   # elf_filesize (informational)
    for i in range(e_phnum):
        struct.pack_into("<4Q", out, section_info_offset + i * 32,
                         new_off[i], len(comp[i]), old[i][2], old[i][3])
    out[header_len:header_len + 52] = elf[:52]
    dst = header_len + e_phoff
    out[dst:dst + e_phnum * e_phentsize] = base[phdr_offset:phdr_offset + e_phnum * e_phentsize]
    for i in range(e_phnum):
        if comp[i]:
            out[new_off[i]:new_off[i] + len(comp[i])] = comp[i]

    digest = sha256(elf).digest()
    co, end = controlinfo_offset, controlinfo_offset + controlinfo_size
    while co + 16 <= end:
        ctype, csize, nxt = struct.unpack_from("<IIQ", out, co)
        if ctype == 4 and co + 16 + 0x34 <= total:
            out[co + 16 + 0x14:co + 16 + 0x34] = digest
        elif ctype == 5 and co + 16 + 0x80 <= total:
            out[co + 16:co + 16 + 0x80] = b"\0" * 0x80
        if not nxt or csize == 0:
            break
        co += csize
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--elf", required=True)
    ap.add_argument("--va", required=True, type=lambda s: int(s, 0))
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--nop", default="1C00", help="16-bit value to write (default 1C00 = mov r0,r0)")
    args = ap.parse_args()

    data = bytearray(open(args.elf, "rb").read())
    e_phoff, = struct.unpack_from("<I", data, 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 42)
    foff = None
    for i in range(e_phnum):
        p_type, p_off, p_va, p_pa, p_fsz, p_msz, p_fl, p_al = struct.unpack_from(
            "<8I", data, e_phoff + i * 32)
        if p_type == 1 and p_va <= args.va < p_va + p_fsz:
            foff = p_off + (args.va - p_va)
            break
    if foff is None:
        raise SystemExit("address not found in ELF")
    before = bytes(data[foff:foff + 2])
    width = args.nop.lstrip("0") or "0"
    value = int(args.nop, 16)
    data[foff:foff + 2] = struct.pack("<H", value)
    print(f"patched VA 0x{args.va:08X}: {before.hex()} -> {bytes(data[foff:foff + 2]).hex()}")

    template = open(args.template, "rb").read()
    out = build_self(template, bytes(data))
    open(args.out, "wb").write(out)
    print("wrote", args.out, len(out), "bytes")


if __name__ == "__main__":
    main()
