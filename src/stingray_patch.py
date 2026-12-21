"""Minimal reader/writer for Helldivers 2 (Stingray) uncompressed patch archives.

A patch is three files: <name>.patch_N (TOC + small data), <name>.patch_N.gpu_resources,
<name>.patch_N.stream. Layout was learned from the HD2 community SDK and checked against
the game's own patch files in data/ (see tests in src/test_patch_roundtrip.py).
"""
import struct
from dataclasses import dataclass, field

MAGIC = 0xF0000011
TEXTURE_TYPE = 0xCD4238C6A0C69E32
HEADER_SIZE = 72      # magic, numTypes, numFiles, unknown (4 x u32) + 56 bytes
TYPE_SIZE = 32
ENTRY_SIZE = 80


def _align64(n: int) -> int:
    return (n + 63) // 64 * 64


@dataclass
class Entry:
    file_id: int
    type_id: int
    toc: bytes = b""
    gpu: bytes = b""
    stream: bytes = b""
    unk1: int = 0
    unk2: int = 0
    unk3: int = 16
    unk4: int = 64


@dataclass
class Patch:
    entries: list = field(default_factory=list)
    unknown: int = 0
    header_tail: bytes = bytes(56)

    # ---- reading ----
    @classmethod
    def read(cls, toc_path: str):
        toc = open(toc_path, "rb").read()
        try:
            gpu = open(toc_path + ".gpu_resources", "rb").read()
        except FileNotFoundError:
            gpu = b""
        try:
            stream = open(toc_path + ".stream", "rb").read()
        except FileNotFoundError:
            stream = b""
        magic, num_types, num_files, unknown = struct.unpack_from("<4I", toc, 0)
        if magic != MAGIC:
            raise ValueError(f"bad magic {magic:#x}")
        p = cls(unknown=unknown, header_tail=toc[16:HEADER_SIZE])
        off = HEADER_SIZE + TYPE_SIZE * num_types
        for _ in range(num_files):
            (fid, tid, toff, soff, goff, u1, u2,
             tsz, ssz, gsz, u3, u4, _idx) = struct.unpack_from("<7Q6I", toc, off)
            off += ENTRY_SIZE
            p.entries.append(Entry(fid, tid, toc[toff:toff + tsz], gpu[goff:goff + gsz],
                                   stream[soff:soff + ssz], u1, u2, u3, u4))
        return p

    # ---- writing ----
    def write(self, toc_path: str):
        by_type = {}
        for e in self.entries:
            by_type.setdefault(e.type_id, []).append(e)
        ordered = [e for lst in by_type.values() for e in lst]
        n_types, n_files = len(by_type), len(ordered)

        data_start = HEADER_SIZE + TYPE_SIZE * n_types + ENTRY_SIZE * n_files
        toc_cursor = data_start
        gpu = bytearray()
        stream = bytearray()
        offsets = []
        for e in ordered:
            t_off = toc_cursor
            toc_cursor += len(e.toc)
            g_off = _align64(len(gpu))
            if e.gpu:
                gpu.extend(bytes(g_off - len(gpu)))
                gpu.extend(e.gpu)
            s_off = _align64(len(stream))
            if e.stream:
                stream.extend(bytes(s_off - len(stream)))
                stream.extend(e.stream)
            offsets.append((t_off, s_off, g_off))

        out = bytearray()
        out += struct.pack("<4I", MAGIC, n_types, n_files, self.unknown)
        out += self.header_tail
        for tid, lst in by_type.items():
            out += struct.pack("<3Q2I", 0, tid, len(lst), 16, 64)
        for idx, (e, (t_off, s_off, g_off)) in enumerate(zip(ordered, offsets), start=1):
            out += struct.pack("<7Q6I", e.file_id, e.type_id, t_off, s_off, g_off,
                               e.unk1, e.unk2, len(e.toc), len(e.stream), len(e.gpu),
                               e.unk3, e.unk4, idx)
        for e in ordered:
            out += e.toc
        if len(out) < 256 * n_files:               # the SDK pads small TOCs the same way
            out += bytes(256 * n_files - len(out))
        open(toc_path, "wb").write(bytes(out))
        open(toc_path + ".gpu_resources", "wb").write(bytes(gpu))
        open(toc_path + ".stream", "wb").write(bytes(stream))


# ---- textures ----
TEX_TOC_FIXED = 12 + 15 * 12          # 3 u32 + 15 mip records
DDS_HEADER_SIZE = 148                 # 128 byte DDS header + 20 byte DX10 header


def texture_entry_from_dds(file_id: int, dds: bytes, unk_id: int) -> Entry:
    """Build a texture entry from a DX10-header DDS file (pixels go in .gpu_resources)."""
    if dds[:4] != b"DDS " or dds[84:88] != b"DX10":
        raise ValueError("DDS must have a DX10 extended header")
    toc = struct.pack("<3I", unk_id, 0, 0xFFFFFFFF) + bytes(15 * 12) + dds[:DDS_HEADER_SIZE]
    return Entry(file_id, TEXTURE_TYPE, toc=toc, gpu=dds[DDS_HEADER_SIZE:])


def parse_texture(entry: Entry):
    unk_id, u1, u2 = struct.unpack_from("<3I", entry.toc, 0)
    hdr = entry.toc[TEX_TOC_FIXED:TEX_TOC_FIXED + DDS_HEADER_SIZE]
    height, width = struct.unpack_from("<2I", hdr, 12)
    mips = struct.unpack_from("<I", hdr, 28)[0]
    dxgi = struct.unpack_from("<I", hdr, 128)[0]
    array = struct.unpack_from("<I", hdr, 140)[0]
    return dict(unk_id=unk_id, u1=u1, u2=u2, width=width, height=height,
                mips=mips, dxgi=dxgi, array=array, header=hdr)
