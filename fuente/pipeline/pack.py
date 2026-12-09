"""Python port of NieR-Text-Tool PACK/CSV logic (by LeHieu, MIT-ish repo).

PACK container inside a NieR Replicant text asset:
  header (11 int32) + padding + name table + entry table
Entry: nameHash, nameOffset(rel), dataLength, dataOffset(rel), unk
Data: UTF-8 text, tab-separated columns per language.
"""
import struct, csv, io

GAME_CODES = {
    "{01C280}": b"\x01\xC2\x80", "{01C299}": b"\x01\xC2\x99",
    "{01C29C}": b"\x01\xC2\x9C", "{01C297}": b"\x01\xC2\x97",
    "{01C298}": b"\x01\xC2\x98", "{01C286}": b"\x01\xC2\x86",
    "{017E}": b"\x01\x7E", "{01C285}": b"\x01\xC2\x85",
    "{01C2B6}": b"\x01\xC2\xB6", "{01C2B5}": b"\x01\xC2\xB5",
    "{01C28A}": b"\x01\xC2\x8A", "{017F}": b"\x01\x7F",
    "{017D}": b"\x01\x7D", "{0166}": b"\x01\x66", "{0167}": b"\x01\x67",
    "{0168}": b"\x01\x68", "{016A}": b"\x01\x6A", "{0169}": b"\x01\x69",
    "{016B}": b"\x01\x6B", "{0164}": b"\x01\x64", "{0165}": b"\x01\x65",
    "{016C}": b"\x01\x6C", "{016D}": b"\x01\x6D", "{01C283}": b"\x01\xC2\x83",
    "{01C284}": b"\x01\xC2\x84", "{01C287}": b"\x01\xC2\x87",
    "{01C288}": b"\x01\xC2\x88", "{01C289}": b"\x01\xC2\x89",
    "{01C28B}": b"\x01\xC2\x8B", "{01C282}": b"\x01\xC2\x82",
    "{01C281}": b"\x01\xC2\x81", "{01C2A3}": b"\x01\xC2\xA3",
    "{01C290}": b"\x01\xC2\x90", "{01C291}": b"\x01\xC2\x91",
    "{01C292}": b"\x01\xC2\x92", "{01C293}": b"\x01\xC2\x93",
    "{01C2A4}": b"\x01\xC2\xA4", "{01C28C}": b"\x01\xC2\x8C",
    "{01C28D}": b"\x01\xC2\x8D", "{01C28E}": b"\x01\xC2\x8E",
    "{01C28F}": b"\x01\xC2\x8F", "{01C2A8}": b"\x01\xC2\xA8",
}


def _cstr(buf, pos):
    end = buf.index(b'\0', pos)
    return buf[pos:end].decode('ascii'), end + 1


class Pack:
    def __init__(self, data):
        self.raw = data
        (self.magic, self.version, self.pack_size, self.unk_data_offset,
         self.unk, self.name_count, self.name_table_offset,
         self.table1_count, self.table1_offset,
         self.table2_count, self.table2_offset) = struct.unpack_from('<11i', data, 0)
        assert self.magic == 0x4B434150, 'not a PACK file'
        self.table1_real = 0x2C - 4 + self.table1_offset
        self.table2_real = 0x2C - 4 + self.table2_offset
        self.entries = []
        pos = self.table2_real
        for _ in range(self.table2_count):
            toc_pos = pos
            name_hash, name_off, data_len, data_off, unk = struct.unpack_from('<5i', data, pos)
            pos += 20
            name_pos = (toc_pos + 4) + name_off
            data_pos = (toc_pos + 12) + data_off
            name, _ = _cstr(data, name_pos)
            self.entries.append({
                'name': name, 'name_hash': name_hash, 'data_len': data_len,
                'data': data[data_pos:data_pos + data_len], 'unk': unk,
                'data_pos': data_pos,
            })

    @staticmethod
    def entry_to_csv(e):
        s = e['data'].decode('utf-8', 'replace')
        lines = s.split('\r\n')
        rows = []
        for line in lines:
            fields = line.replace('\n', '<LF>').split('\t')
            rows.append(','.join('"' + f.replace('"', '""') + '"' for f in fields))
        res = '\r\n'.join(rows)
        for code, raw in GAME_CODES.items():
            res = res.replace(raw.decode('utf-8', 'surrogateescape'), code)
        return res

    def to_csv_texts(self):
        """Return {name: csv_text} mimicking CSV.ToCSV (duplicates keep last)."""
        return {e['name']: self.entry_to_csv(e) for e in self.entries}


def csv_to_game_format(path):
    rows = []
    with open(path, 'r', encoding='utf-8', newline='') as f:
        reader = csv.reader(f)
        for fields in reader:
            rows.append('\t'.join(fields))
    result = '\r\n'.join(rows)
    result = result.replace('<LF>', '\n')
    for code, raw in GAME_CODES.items():
        result = result.replace(code, raw.decode('utf-8', 'surrogateescape'))
    return result.encode('utf-8')


def rebuild(original, datas):
    """Port of PACK.Repack. datas: {entry_index: new_bytes} (others kept)."""
    p = Pack(original)
    buf = bytearray(original[:p.table2_real])
    toc_pos = len(buf)
    buf += b'\0' * (0x14 * len(p.entries))
    for i, e in enumerate(p.entries):
        data = datas.get(i, e['data'])
        data_off = len(buf)
        buf += data
        name_off = len(buf)
        buf += e['name'].encode('ascii') + b'\0'
        struct.pack_into('<5i', buf, toc_pos, e['name_hash'],
                         name_off - (toc_pos + 4), len(data),
                         data_off - (toc_pos + 12), e['unk'])
        toc_pos += 20
    struct.pack_into('<i', buf, 8, len(buf))
    struct.pack_into('<i', buf, 12, len(buf))
    return bytes(buf)


def repack(original, csv_dir, out_path):
    """Port of PACK.Repack."""
    import os
    pack = Pack(open(original, 'rb').read())
    buf = bytearray()
    buf += pack.raw[:pack.table2_real]
    toc_pos = len(buf)
    buf += b'\0' * (0x14 * pack.table2_count)
    for e in pack.entries:
        p = os.path.join(csv_dir, e['name'] + '.csv')
        data = e['data']
        if os.path.exists(p):
            data = csv_to_game_format(p)
        data_off = len(buf)
        buf += data
        name_off = len(buf)
        buf += e['name'].encode('ascii') + b'\0'
        cur = len(buf)
        struct.pack_into('<5i', buf, toc_pos, e['name_hash'],
                         name_off - (toc_pos + 4), len(data),
                         data_off - (toc_pos + 12), e['unk'])
        toc_pos += 20
    struct.pack_into('<i', buf, 8, len(buf))
    struct.pack_into('<i', buf, 12, len(buf))
    open(out_path, 'wb').write(buf)
