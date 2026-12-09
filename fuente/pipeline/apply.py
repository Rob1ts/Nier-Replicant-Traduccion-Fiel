"""Apply translations (work/es.jsonl) into the Spanish slots and rebuild PACKs.

Usage: python apply.py [--dry]
Outputs rebuilt packs to build/<asset> and a report.
"""
import json, os, sys, collections
import pack

TRANSLATIONS = 'work/es.jsonl'
ACTIVE = ['snow_text_talk_all', 'snow_text_text_common', 'snow_text_info_all',
          'snow_text_radio_all', 'snow_text_caption_all']


def load_units():
    return [json.loads(l) for l in open('work/units.jsonl', encoding='utf-8')]


def load_translations():
    tr = {}
    if os.path.exists(TRANSLATIONS):
        for l in open(TRANSLATIONS, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                tr[r['uid']] = r['es']
    return tr


def check_text(s):
    if '\t' in s:
        raise ValueError('translation contains a literal TAB: ' + repr(s))
    if '\r' in s:
        raise ValueError('translation contains CR: ' + repr(s))


def apply_asset(asset, units, tr):
    raw = open('extract/' + asset, 'rb').read()
    p = pack.Pack(raw)
    by_entry = collections.defaultdict(list)
    for u in units:
        if u['asset'] == asset and u['uid'] in tr:
            by_entry[u['es_idx']].append(u)
    datas = {}
    applied = 0
    for idx, us in by_entry.items():
        text = p.entries[idx]['data'].decode('utf-8')
        rows = text.split('\r\n')
        fields = [r.split('\t') for r in rows]
        for u in us:
            t = tr[u['uid']]
            check_text(t)
            t = t.replace('<LF>', '\n')
            # restore game control codes ({01C280} -> raw bytes)
            for code, code_bytes in pack.GAME_CODES.items():
                t = t.replace(code, code_bytes.decode('utf-8'))
            fields[u['row']][u['es_col']] = t
            applied += 1
        new_text = '\r\n'.join('\t'.join(f) for f in fields)
        datas[idx] = new_text.encode('utf-8')
    os.makedirs('build', exist_ok=True)
    out = pack.rebuild(raw, datas)
    open('build/' + asset, 'wb').write(out)
    return applied


if __name__ == '__main__':
    units = load_units()
    tr = load_translations()
    print(f'units={len(units)} translations={len(tr)}')
    total = 0
    for asset in ACTIVE:
        aux = [u for u in units if u['asset'] == asset]
        if not aux:
            continue
        total += apply_asset(asset, units, tr)
    print('applied', total)
