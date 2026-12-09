"""Build the translation unit table: one unit per Japanese source string.

Output: work/units.jsonl
Fields: uid, asset, group, idx, row, col (jp text col), es_idx, es_col,
        id, jp, es, en
"""
import pack, json, os, csv

MAPPING = {
    'snow_text_talk_all': {
        'd': {'ja': [0, 1, 2, 3], 'en': [4, 5, 6, 7], 'fr': [8, 9, 10, 11],
              'de': [12, 13, 14, 15], 'it': [16, 17, 18, 19], 'es': [20, 21, 22, 23],
              'zh_s': [24, 25, 26, 27], 'zh_t': [28, 29, 30, 31], 'ko': [32, 33, 34, 35]},
        'kd': {'ja': [46], 'en': [47], 'fr': [48], 'de': [49], 'it': [50],
               'es': [51], 'zh_s': [52], 'zh_t': [53], 'ko': [54]},
        'tkd': {'ja': [37], 'en': [38], 'fr': [39], 'de': [40], 'it': [41],
                'es': [42], 'zh_s': [43], 'zh_t': [44], 'ko': [45]},
    },
    'snow_text_info_all': {
        'inw': {'ja': [0], 'en': [1], 'de': [2], 'fr': [3], 'it': [4],
                'es': [5], 'zh_s': [6], 'zh_t': [7], 'ko': [8]},
    },
    'snow_text_radio_all': {
        'aw': {'ja': [0, 1], 'en': [2, 3], 'fr': [4, 5], 'de': [6, 7], 'it': [8, 9],
               'es': [10, 11], 'zh_s': [12, 13], 'zh_t': [14, 15], 'ko': [16, 17]},
        'raw': {'ja': [18], 'en': [19], 'fr': [20], 'de': [21], 'it': [22],
                'es': [23], 'zh_s': [24], 'zh_t': [25], 'ko': [26]},
    },
}

CAP_LANG = {'ja': 'ja', 'en': 'en', 'fr': 'fr', 'de': 'de', 'it': 'it',
            'es': 'es', 'cs': 'zh_s', 'ct': 'zh_t', 'kr': 'ko'}


def rows_of(p, i):
    return p.entry_to_csv(p.entries[i]).split('\r\n')


def split_cols(line):
    return next(csv.reader([line]))


os.makedirs('work', exist_ok=True)
out = open('work/units.jsonl', 'w', encoding='utf-8')
counts = {}
_uid = [0]


def emit(asset, group, idx, row, col, idv, jp, es, en, es_idx, es_col):
    if not jp.strip():
        return
    rec = {'uid': _uid[0], 'asset': asset, 'group': group, 'idx': idx, 'row': row,
           'col': col, 'es_idx': es_idx, 'es_col': es_col,
           'id': idv, 'jp': jp, 'es': es, 'en': en}
    _uid[0] += 1
    out.write(json.dumps(rec, ensure_ascii=False) + '\n')
    counts[(asset, group)] = counts.get((asset, group), 0) + 1


for asset, groups in MAPPING.items():
    p = pack.Pack(open('extract/' + asset, 'rb').read())
    for group, lm in groups.items():
        for k, ji in enumerate(lm['ja']):
            jrows = rows_of(p, ji)
            esi = lm['es'][k] if k < len(lm['es']) else lm['es'][0]
            eni = lm['en'][k] if k < len(lm['en']) else lm['en'][0]
            erows = rows_of(p, esi)
            nrows = rows_of(p, eni)
            assert len(jrows) == len(erows) == len(nrows), (asset, group, k)
            for r, line in enumerate(jrows):
                if not line.strip():
                    continue
                jc = split_cols(line)
                ec = split_cols(erows[r])
                nc = split_cols(nrows[r])
                col = len(jc) - 1
                idv = jc[5] if len(jc) > 6 else (jc[3] if len(jc) > 4 else '')
                emit(asset, group, ji, r, col, idv, jc[col],
                     ec[col] if col < len(ec) else '', nc[col] if col < len(nc) else '',
                     esi, col)

# talk_all tnd: one entry, columns [ja,en,fr,de,it,es,zh_s,zh_t,ko]
# first row has no id; later rows are [id, ja, en, ...].
p = pack.Pack(open('extract/snow_text_talk_all', 'rb').read())
for r, line in enumerate(rows_of(p, 36)):
    c = split_cols(line)
    if len(c) >= 10:
        idv, rest, base = c[0], c[1:], 1
    elif len(c) == 9:
        idv, rest, base = '', c, 0
    else:
        continue
    if rest[0].strip():
        emit('snow_text_talk_all', 'tnd', 36, r, base, idv, rest[0], rest[5], rest[1], 36, base + 5)

# text_common: single entry, columns [id, ja, en, fr, de, it, es, zh_s, zh_t, ko]
p = pack.Pack(open('extract/snow_text_text_common', 'rb').read())
for r, line in enumerate(rows_of(p, 0)):
    c = split_cols(line)
    if len(c) >= 10 and c[1].strip():
        emit('snow_text_text_common', 'd', 0, r, 1, c[0], c[1], c[6], c[2], 0, 6)

# caption_all
p = pack.Pack(open('extract/snow_text_caption_all', 'rb').read())
groups = {}
for i, e in enumerate(p.entries):
    name = e['name']
    if not name.endswith('.cap'):
        continue
    parts = name[:-4].rsplit('.', 1)
    if len(parts) != 2:
        continue
    base, code = parts
    if code in CAP_LANG:
        groups.setdefault(base, {})[CAP_LANG[code]] = i
for base, lm in groups.items():
    if 'ja' not in lm or 'es' not in lm:
        continue
    jrows = rows_of(p, lm['ja'])
    erows = rows_of(p, lm['es'])
    nrows = rows_of(p, lm['en']) if 'en' in lm else [''] * len(jrows)
    assert len(jrows) == len(erows), (base, len(jrows), len(erows))
    for r, line in enumerate(jrows):
        c = split_cols(line)
        col = len(c) - 1
        ec = split_cols(erows[r])
        nc = split_cols(nrows[r])
        emit('snow_text_caption_all', base, lm['ja'], r, col, c[0] if c else '',
             c[col], ec[col] if col < len(ec) else '', nc[col] if col < len(nc) else '',
             lm['es'], col)

out.close()
for k, v in sorted(counts.items()):
    print(f'{k[0]:28s} {k[1]:16s} {v:>6d}')
print('TOTAL', sum(counts.values()))
