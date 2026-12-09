"""Cohesion / coherence QA over the merged translation.

Writes work/qa_report.md and prints a summary.
"""
import json, re, collections, unicodedata

units = [json.loads(l) for l in open('work/units.jsonl', encoding='utf-8')]
tr = {json.loads(l)['uid']: json.loads(l)['es'] for l in open('work/es.jsonl', encoding='utf-8')}
by_uid = {u['uid']: u for u in units}

issues = collections.defaultdict(list)

# 0. coverage
missing = [u['uid'] for u in units if u['uid'] not in tr]
if missing:
    issues['cobertura'].append(f'{len(missing)} unidades sin traducir: {missing[:20]}')

# 1. possible untranslated lines (identical to official English, JP differs)
for uid, es in tr.items():
    u = by_uid[uid]
    en = u['en'].strip()
    if en and es.strip() == en and u['jp'].strip() != en:
        issues['sin_traducir'].append(f'uid={uid} {u["id"]}: {es[:70]!r}')

# 2. Spain vs Latin-American lexicon
LATAM = [r'\bustedes\b', r'\bacá\b', r'\bcarro\b', r'\bcelular\b', r'\bcomputadora\b',
         r'\bplaticar\b', r'\bahorita\b', r'\benojad[oa]\b', r'\bmanejar\b',
         r'\bboleto\b', r'\bplata\b', r'\bvos\b', r'\btenés\b', r'\bquerés\b',
         r'\bpodés\b', r'\bsabés\b', r'\blindo\b', r'\bnomás\b', r'\bfrijoles\b',
         r'\bjugo\b', r'\bbanqueta\b', r'\bpararse\b', r'\bchorro\b', r'\bchévere\b']
for pat in LATAM:
    for uid, es in tr.items():
        if re.search(pat, es, re.I):
            u = by_uid[uid]
            issues['registro_latam'].append(f'uid={uid} {u["id"]} {pat}: {es[:90]!r}')

# 3. inconsistent translations of the same Japanese source
groups = collections.defaultdict(list)
for uid, es in tr.items():
    jp = by_uid[uid]['jp']
    if len(jp) >= 6:
        groups[jp].append((uid, es))
multi = {k: v for k, v in groups.items() if len({e for _, e in v}) > 1 and len(v) > 1}
for jp, lst in list(multi.items())[:400]:
    variants = collections.Counter(e for _, e in lst)
    if len(variants) > 1:
        issues['inconsistencia'].append(
            f'JP={jp[:40]!r} -> ' + ' | '.join(f'{e[:40]!r}({c})' for e, c in variants.most_common(3)))

# 4. glossary / terminology variants
PATTERNS = {
    'Ciudad Costera': [r'Ciudad Costera', r'Seafront', r'Costa del Mar', r'Puerto'],
    'Weiss': [r'\bWeiss\b', r'Grimoire Weiss', r'Libro Blanco'],
    'Nier': [r'\bNier\b', r'\bNier\b'],
    'Kainé': [r'Kain[ée]'],
    'Yonah': [r'Yonah'],
    'Emil': [r'Emil'],
    'Popola': [r'Popola'],
    'Devola': [r'Devola'],
    'Sombras': [r'\bSombras?\b', r'\bShadow\b', r'\bSombríos\b'],
    'Nido del Águila': [r'Nido del Águila', r'\bAerie\b', r'Águila'],
    'Chatarrería': [r'Chatarrería', r'Montaña de [Rr]obots', r'Junk Heap'],
    'Santuario Perdido': [r'Santuario Perdido', r'Templo de Piedra', r'Lost Shrine'],
    'Bosque de las Leyendas': [r'Bosque de las Leyendas', r'Bosque Mítico', r'Forest of Myth'],
    'Grimoire Noir': [r'Grimoire Noir', r'Libro Negro'],
}
for term, pats in PATTERNS.items():
    for pat in pats[1:]:
        hits = [(uid, es) for uid, es in tr.items() if re.search(pat, es)]
        if hits and not re.search(pats[0], ''.join(e for _, e in hits)):
            pass
        if hits:
            issues[f'termino:{term}'].append(f'variante {pat!r} en {len(hits)} líneas; ej: ' + hits[0][1][:80])

# 5. punctuation sanity
for uid, es in tr.items():
    if es.count('¿') != es.count('?') or es.count('¡') != es.count('!'):
        issues['puntuacion'].append(f'uid={uid}: {es[:80]!r}')

# 6. length outliers vs official Spanish
long = []
for uid, es in tr.items():
    u = by_uid[uid]
    if u['es'] and u['es'] != 'no text' and len(u['es']) > 8:
        ratio = len(es) / len(u['es'])
        if ratio > 1.6 and len(es) > 40:
            long.append((ratio, uid, u['id'], len(u['es']), len(es)))
long.sort(reverse=True)
for r, uid, idv, a, b in long[:50]:
    issues['longitud'].append(f'uid={uid} {idv} ratio={r:.2f} oficial={a} nuevo={b}')

with open('work/qa_report.md', 'w', encoding='utf-8') as out:
    out.write('# Informe de QA – cohesión y coherencia\n\n')
    out.write(f'Unidades totales: {len(units)}; traducidas: {len(tr)}; pendientes: {len(missing)}\n\n')
    for cat, items in issues.items():
        out.write(f'## {cat} ({len(items)})\n\n')
        for it in items[:80]:
            out.write('- ' + it + '\n')
        if len(items) > 80:
            out.write(f'- ... y {len(items) - 80} más\n')
        out.write('\n')
for cat, items in issues.items():
    print(f'{cat}: {len(items)}')
