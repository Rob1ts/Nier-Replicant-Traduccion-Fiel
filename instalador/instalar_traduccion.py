#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Instalador de "NieR Replicant - Traducción Fiel (Español de España)".

Copyright (C) 2026 Rob1ts

Este programa es software libre: puedes redistribuirlo y/o modificarlo bajo
los términos de la Licencia Pública General GNU, versión 3 o posterior.

Los XAP traducidos se guardan comprimidos con Zstandard en la región original
de param.arc, y solo se actualizan los tamaños en la tabla de info.arc.
El archivo info.arc original se conserva como info.arc.bak.

Uso:
    python instalar_traduccion.py --juego "D:\\Juegos\\NieR Replicant ver.1.22474487139"
    python instalar_traduccion.py --juego "..." --revertir
"""
import argparse
import os
import shutil
import struct
import sys

try:
    import zstandard
except ImportError:
    sys.exit('Falta el módulo zstandard. Instálalo con:  pip install zstandard')

MOD_FILES = {
    'snow/text/talk_all': 'talk_all.xap',
    'snow/text/text_common': 'text_common.xap',
    'snow/text/info_all': 'info_all.xap',
    'snow/text/radio_all': 'radio_all.xap',
    'snow/text/caption_all': 'caption_all.xap',
}
HERE = os.path.dirname(os.path.abspath(__file__))
MOD_DIR = os.path.normpath(os.path.join(HERE, '..', 'mod'))


def zstd_multi(data):
    """Descomprime fotogramas Zstandard concatenados."""
    dctx = zstandard.ZstdDecompressor()
    out = bytearray()
    while data:
        dobj = dctx.decompressobj()
        out += dobj.decompress(data)
        unused = dobj.unused_data
        if not unused:
            break
        data = unused
    return bytes(out)


def window_log_from_frame(raw):
    """Ventana del fotograma original (para replicar su formato)."""
    if raw[:4] != b'\x28\xb5\x2f\xfd':
        return None
    fhd = raw[4]
    if fhd & 0x20:          # single segment
        return None
    return (raw[5] >> 3) + 10


def compress(data, window_log):
    if window_log is None:
        return zstandard.ZstdCompressor().compress(data)
    params = zstandard.ZstdCompressionParameters.from_level(
        3, window_log=window_log, write_content_size=1,
        write_checksum=0, write_dict_id=0)
    return zstandard.ZstdCompressor(compression_params=params).compress(data)


def param_records(buf):
    """Devuelve {ruta: posición_del_registro} para los archivos de param.arc."""
    def i32(p):
        return struct.unpack_from('<i', buf, p)[0]

    p = 12
    name_off = p + i32(p); p += 4
    data_off = p + i32(p); p += 4
    p = data_off
    n_arch = i32(p); p += 4
    arch_table = p + i32(p); p += 4
    n_files = i32(p); p += 4
    file_table = p + i32(p)

    arch_names = []
    q = arch_table
    for _ in range(n_arch):
        an = q + i32(q); q += 4
        q += 4
        q += 4  # streamed + padding
        arch_names.append(buf[an:buf.index(b'\0', an)].decode('ascii'))

    records = {}
    q = file_table
    for _ in range(n_files):
        q += 4
        no = q + i32(q); q += 4
        fname = buf[no:buf.index(b'\0', no)].decode('ascii')
        if arch_names[buf[q + 16]] == 'param.arc':
            records[fname] = q - 8
        q += 20
    return records


def main():
    ap = argparse.ArgumentParser(description='Instala la traducción fiel en NieR Replicant ver.1.22474487139.')
    ap.add_argument('--juego', required=True, help='Carpeta de instalación del juego')
    ap.add_argument('--revertir', action='store_true', help='Restaura info.arc.bak y desinstala')
    args = ap.parse_args()

    data_dir = os.path.join(args.juego, 'data')
    info = os.path.join(data_dir, 'info.arc')
    arc = os.path.join(data_dir, 'param.arc')
    bak = info + '.bak'

    if args.revertir:
        if not os.path.exists(bak):
            sys.exit('No existe info.arc.bak; no hay nada que revertir.')
        shutil.copy2(bak, info)
        print('Traducción desinstalada: se ha restaurado info.arc original.')
        return

    for p in (info, arc):
        if not os.path.exists(p):
            sys.exit(f'No se encuentra {p}. Comprueba la ruta del juego.')

    raw = open(info, 'rb').read()
    wl = window_log_from_frame(raw)
    buf = bytearray(zstd_multi(raw))
    records = param_records(buf)

    missing = [k for k in MOD_FILES if k not in records]
    if missing:
        sys.exit('No se encontraron en info.arc: ' + ', '.join(missing))

    if not os.path.exists(bak):
        shutil.copy2(info, bak)
        print(f'Copia de seguridad creada: {bak}')

    with open(arc, 'r+b') as fh:
        for path, name in MOD_FILES.items():
            data = open(os.path.join(MOD_DIR, name), 'rb').read()
            comp = compress(data, 15)
            rec = records[path]
            off = struct.unpack_from('<I', buf, rec + 8)[0] * 0x10
            region = struct.unpack_from('<i', buf, rec + 12)[0]
            if len(comp) > region:
                sys.exit(f'{path}: no cabe en su región ({len(comp)} > {region}).')
            fh.seek(off)
            fh.write(comp)
            fh.write(b'\0' * (region - len(comp)))
            struct.pack_into('<i', buf, rec + 12, len(comp))
            struct.pack_into('<i', buf, rec + 16, len(data))
            print(f'  {path}: {len(data)} bytes -> {len(comp)} comprimidos (región {region})')

    open(info, 'wb').write(compress(bytes(buf), wl))
    print('\nTraducción instalada correctamente. ¡Disfruta del juego!')
    print('Para revertir: python instalar_traduccion.py --juego "<ruta>" --revertir')


if __name__ == '__main__':
    main()
