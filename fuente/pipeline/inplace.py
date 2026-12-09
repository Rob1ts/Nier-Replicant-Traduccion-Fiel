"""Install translated XAPs *in place*: compress them and overwrite the original
region of param.arc, updating only compressed_size/uncompressed_size in the TOC.

This keeps every file offset unchanged and the archive size identical.
"""
import os, shutil, struct, sys
import zstandard
import arctool
import arcpatch

GAME = r'D:\Juegos\NieR Replicant ver.1.22474487139'
INFO = os.path.join(GAME, 'data', 'info.arc')
ARC = os.path.join(GAME, 'data', 'param.arc')
ASSETS = ['snow_text_talk_all', 'snow_text_text_common', 'snow_text_info_all',
          'snow_text_radio_all', 'snow_text_caption_all']

dry = '--dry' in sys.argv

# 1. restore the original TOC
shutil.copy2(INFO + '.bak', INFO)
raw = open(INFO, 'rb').read()
window_log = arcpatch._window_log_from_frame(raw)
buf = bytearray(arcpatch._zstd_multi(raw))
name, archives = arctool.load_toc(INFO)
arc = [a for a in archives if a['name'] == 'param.arc'][0]
files = {f['path']: f for f in arc['files']}
offsets = sorted((f['offset'] * 0x10, f['path']) for f in arc['files'])
layout_end = max(o + files[p]['compressed_size'] for o, p in offsets)
layout_end = (layout_end + 15) // 16 * 16
size_now = os.path.getsize(ARC)
print(f'param.arc now={size_now} layout_end={layout_end}')
if size_now > layout_end and not dry:
    with open(ARC, 'r+b') as fh:
        fh.truncate(layout_end)
    print('truncated dead appended data ->', layout_end)

# record positions (same walk as arcpatch.find_record)
rec_pos = {}
q = 0
def i32(pos): return struct.unpack_from('<i', buf, pos)[0]
p = 12
p += 4; p += 4
do = p + i32(p - 4) if False else None
# redo cleanly
p = 12
name_off = p + i32(p); p += 4
data_off = p + i32(p); p += 4
p = data_off
ac = i32(p); p += 4
at = p + i32(p); p += 4
fc = i32(p); p += 4
ft = p + i32(p); p += 4
arch_names = []
q = at
for _ in range(ac):
    an = q + i32(q); q += 4; q += 4; st = buf[q]; q += 1; q += 3
    arch_names.append(buf[an:buf.index(b'\0', an)].decode())
q = ft
for _ in range(fc):
    q += 4
    no = q + i32(q); q += 4
    fn = buf[no:buf.index(b'\0', no)].decode()
    if arch_names[buf[q + 16]] == 'param.arc':
        rec_pos[fn] = q - 8
    q += 20

with open(ARC, 'r+b') as fh:
    for asset in ASSETS:
        path = asset.replace('snow_text_', 'snow/text/')
        data = open('build/' + asset, 'rb').read()
        params = zstandard.ZstdCompressionParameters.from_level(
            3, window_log=15, write_content_size=1, write_checksum=0, write_dict_id=0)
        comp = zstandard.ZstdCompressor(compression_params=params).compress(data)
        f = files[path]
        off = f['offset'] * 0x10
        region = f['compressed_size']
        print(f'{path}: raw={len(data)} comp={len(comp)} region={region} fits={len(comp) <= region}')
        if len(comp) > region:
            raise SystemExit(f'{path} does not fit ({len(comp)} > {region})')
        if dry:
            continue
        fh.seek(off)
        fh.write(comp)
        fh.write(b'\0' * (region - len(comp)))
        rp = rec_pos[path]
        struct.pack_into('<i', buf, rp + 12, len(comp))
        struct.pack_into('<i', buf, rp + 16, len(data))
if not dry:
    open(INFO, 'wb').write(arcpatch._compress(bytes(buf), window_log))
    print('info.arc patched (in place)')
