"""Quality gates for translated batches.

Checks per unit:
 - all markup tags from the Japanese source are preserved (same multiset)
 - <LF> count matches
 - no leftover kana/hangul in the translation
 - length sanity vs the official Spanish (warnings only)
"""
import json, re, collections, sys
from accepted import ACCEPTED

TAG = re.compile(r'<[^<>]{1,24}>|\{[0-9A-F]{4,6}\}')
KANA = re.compile(r'[\u3040-\u30ff\uac00-\ud7af]')

units = {json.loads(l)['uid']: json.loads(l) for l in open('work/units.jsonl', encoding='utf-8')}
tr = {}
for l in open('work/es.jsonl', encoding='utf-8'):
    r = json.loads(l)
    tr[r['uid']] = r['es']

errors = 0
warnings = 0
for uid, es in tr.items():
    if uid in ACCEPTED:
        continue
    u = units[uid]
    jp = u['jp']
    jt = collections.Counter(t for t in TAG.findall(jp) if t.isascii())
    et = collections.Counter(TAG.findall(es))
    if jt != et:
        missing = jt - et
        extra = et - jt
        print(f'[TAG] uid={uid} {u["id"]} missing={dict(missing)} extra={dict(extra)}')
        errors += 1
    if jp.count('<LF>') != es.count('<LF>'):
        print(f'[LF ] uid={uid} {u["id"]}')
        errors += 1
    if KANA.search(es):
        print(f'[KANA] uid={uid} {u["id"]} {es[:60]!r}')
        errors += 1
    if u['es'] and u['es'] != 'no text':
        ratio = len(es) / max(1, len(u['es']))
        if ratio > 1.6 or ratio < 0.4:
            print(f'[LEN ] uid={uid} {u["id"]} ratio={ratio:.2f} es_off={len(u["es"])} es_new={len(es)}')
            warnings += 1

print(f'checked={len(tr)} errors={errors} warnings={warnings}')
sys.exit(1 if errors else 0)
