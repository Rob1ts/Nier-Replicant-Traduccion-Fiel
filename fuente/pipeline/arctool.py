"""
NieR Replicant ver.1.22474487139 ARC/BXON reader.

Format reverse-engineered by LeHieu (NieR-Replicant-Unpacker).
Reimplemented in Python for selective extraction.

info.arc  = zstd-compressed BXON table of contents
*.arc     = either zstd-compressed whole file (isStreamed=False) or raw stream (isStreamed=True)
"""
import struct, sys, zstandard

class Reader:
    def __init__(self, data):
        self.d = data
        self.p = 0
    def u32(self):
        v = struct.unpack_from('<I', self.d, self.p)[0]; self.p += 4; return v
    def i32(self):
        v = struct.unpack_from('<i', self.d, self.p)[0]; self.p += 4; return v
    def u8(self):
        v = self.d[self.p]; self.p += 1; return v
    def cstr(self):
        e = self.d.index(b'\0', self.p)
        s = self.d[self.p:e].decode('utf-8', 'replace')
        self.p = e + 1
        return s
    def seek(self, p): self.p = p
    def skip(self, n): self.p += n


def decompress_file(path):
    data = open(path, 'rb').read()
    return zstandard.ZstdDecompressor().decompress(data, max_output_size=2**31 - 1)


def zstd_multi(data):
    """Decompress possibly-concatenated zstd frames."""
    dctx = zstandard.ZstdDecompressor()
    out = bytearray()
    while data:
        dobj = dctx.decompressobj()
        chunk = dobj.decompress(data)
        out += chunk
        unused = dobj.unused_data
        if not unused:
            break
        data = unused
    return bytes(out)


def load_toc(info_arc):
    raw = open(info_arc, 'rb').read()
    if raw[:4] == b'\x28\xb5\x2f\xfd':
        raw = zstd_multi(raw)
    r = Reader(raw)
    magic = r.u32()
    assert magic == 0x4E4F5842, hex(magic)  # 'BXON'
    version = r.u32()
    r.skip(4)
    name_off = r.p + r.i32()
    data_off = r.p + r.i32()
    r.seek(name_off); name = r.cstr()
    r.seek(data_off)
    archive_count = r.i32()
    archive_table_off = r.p + r.i32()
    file_count = r.i32()
    file_table_off = r.p + r.i32()

    archives = []
    r.seek(archive_table_off)
    for _ in range(archive_count):
        name_off = r.p + r.i32()
        r.skip(4)
        is_streamed = r.u8() != 0
        r.skip(3)
        tmp = r.p
        r.seek(name_off)
        aname = r.cstr()
        r.seek(tmp)
        archives.append({'name': aname, 'is_streamed': is_streamed, 'files': []})

    r.seek(file_table_off)
    for _ in range(file_count):
        r.skip(4)
        name_off = r.p + r.i32()
        file_offset = r.u32()
        compressed_size = r.i32()
        uncompressed_size = r.i32()
        buffer_size = r.i32()
        archive_index = r.u8()
        is_compressed = r.u8() != 0
        r.skip(2)
        tmp = r.p
        r.seek(name_off)
        fpath = r.cstr()
        r.seek(tmp)
        archives[archive_index]['files'].append({
            'path': fpath, 'offset': file_offset,
            'compressed_size': compressed_size,
            'uncompressed_size': uncompressed_size,
            'buffer_size': buffer_size,
            'is_compressed': is_compressed,
        })
    return name, archives


if __name__ == '__main__':
    game = sys.argv[1] if len(sys.argv) > 1 else r'D:\Juegos\NieR Replicant ver.1.22474487139'
    name, archives = load_toc(game + r'\data\info.arc')
    print('TOC name:', name)
    for a in archives:
        print(f"ARCHIVE {a['name']} streamed={a['is_streamed']} files={len(a['files'])}")
