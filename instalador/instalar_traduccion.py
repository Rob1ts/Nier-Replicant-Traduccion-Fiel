#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Instalador de "NieR Replicant - Traducción Fiel (Español de España)".

Copyright (C) 2026 Rob1ts

Este programa es software libre: puedes redistribuirlo y/o modificarlo bajo
los términos de la Licencia Pública General GNU, versión 3 o posterior.

Los XAP traducidos se guardan comprimidos con Zstandard en la región original
de param.arc, y solo se actualizan los tamaños en la tabla de info.arc.

Antes de modificar nada se guarda un respaldo completo (los bytes originales
de cada región y la tabla de contenidos original) en
data/NierTraduccionFiel_backup/, de modo que --revertir deja el juego
exactamente como estaba.

Uso:
    python instalar_traduccion.py --juego "D:\\Juegos\\NieR Replicant ver.1.22474487139"
    python instalar_traduccion.py --juego "..." --revertir

Si se ejecuta sin argumentos (o como .exe), abre un selector de carpeta.
"""
import argparse
import json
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
BACKUP_NAME = 'NierTraduccionFiel_backup'
BACKUP_VERSION = 1
GAME_EXE = 'NieR Replicant ver.1.22474487139.exe'
FROZEN = getattr(sys, 'frozen', False)
if FROZEN:
    MOD_DIR = os.path.join(sys._MEIPASS, 'mod')
else:
    MOD_DIR = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mod'))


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
    p += 4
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


def record_fields(buf, rec):
    return {
        'offset': struct.unpack_from('<I', buf, rec + 8)[0] * 0x10,
        'compressed_size': struct.unpack_from('<i', buf, rec + 12)[0],
        'uncompressed_size': struct.unpack_from('<i', buf, rec + 16)[0],
        'buffer_size': struct.unpack_from('<i', buf, rec + 20)[0],
        'is_compressed': buf[rec + 25],
    }


def region_size(f):
    """Bytes que ocupa la entrada en disco."""
    return f['compressed_size'] if f['is_compressed'] else f['uncompressed_size'] + f['buffer_size']


def check_game_dir(path):
    """Valida la carpeta elegida. Devuelve (ok, mensaje_de_error)."""
    if not path or not os.path.isdir(path):
        return False, 'La ruta no existe o no es una carpeta.'
    if not os.path.isfile(os.path.join(path, GAME_EXE)):
        return False, ('No se encuentra "' + GAME_EXE + '" en:\n\n' + path +
                       '\n\nSelecciona la carpeta donde está instalado el juego '
                       '(la que contiene su ejecutable).')
    data = os.path.join(path, 'data')
    missing = [n for n in ('info.arc', 'param.arc')
               if not os.path.isfile(os.path.join(data, n))]
    if missing:
        return False, ('Se ha encontrado el ejecutable, pero falta en "data": '
                       + ', '.join(missing) + '.\n\nLa instalación del juego parece incompleta.')
    return True, ''


def is_game_dir(path):
    return check_game_dir(path)[0]


def backup_dir(data_dir):
    return os.path.join(data_dir, BACKUP_NAME)


def manifest_path(data_dir):
    return os.path.join(backup_dir(data_dir), 'manifest.json')


def create_backup(arc, info, buf, records, data_dir):
    """Guarda los bytes originales de cada región y la tabla original."""
    bdir = backup_dir(data_dir)
    os.makedirs(bdir, exist_ok=True)
    manifest = {'version': BACKUP_VERSION, 'entries': {}}
    with open(arc, 'rb') as fh:
        for path in MOD_FILES:
            rec = records[path]
            f = record_fields(buf, rec)
            reg = region_size(f)
            fh.seek(f['offset'])
            blob = fh.read(reg)
            if len(blob) != reg:
                raise RuntimeError(f'No se pudieron leer los datos originales de {path}.')
            fn = path.replace('/', '_') + '.bin'
            with open(os.path.join(bdir, fn), 'wb') as out:
                out.write(blob)
            manifest['entries'][path] = dict(f, file=fn)
    with open(manifest_path(data_dir), 'w', encoding='utf-8') as out:
        json.dump(manifest, out, indent=1)
    shutil.copy2(info, os.path.join(bdir, 'info.arc.original'))
    return bdir


def revert(game_dir):
    data_dir = os.path.join(game_dir, 'data')
    info = os.path.join(data_dir, 'info.arc')
    arc = os.path.join(data_dir, 'param.arc')
    man = manifest_path(data_dir)
    if not os.path.exists(man):
        return False, 'No hay respaldo de la traducción en esa carpeta; no se puede revertir.'
    manifest = json.load(open(man, encoding='utf-8'))
    with open(arc, 'r+b') as fh:
        for path, e in manifest['entries'].items():
            blob = open(os.path.join(backup_dir(data_dir), e['file']), 'rb').read()
            fh.seek(e['offset'])
            fh.write(blob)
    shutil.copy2(os.path.join(backup_dir(data_dir), 'info.arc.original'), info)
    return True, 'Traducción desinstalada: datos y tabla de contenidos originales restaurados.'


def install(game_dir):
    data_dir = os.path.join(game_dir, 'data')
    info = os.path.join(data_dir, 'info.arc')
    arc = os.path.join(data_dir, 'param.arc')
    man = manifest_path(data_dir)

    raw = open(info, 'rb').read()
    wl = window_log_from_frame(raw)
    buf = bytearray(zstd_multi(raw))
    records = param_records(buf)

    missing = [k for k in MOD_FILES if k not in records]
    if missing:
        return False, 'La instalación del juego no es compatible: faltan en info.arc: ' + ', '.join(missing)

    lines = []
    if not os.path.exists(man):
        bdir = create_backup(arc, info, buf, records, data_dir)
        lines.append(f'Respaldo completo creado en: {bdir}')
    else:
        lines.append(f'Respaldo existente reutilizado: {backup_dir(data_dir)}')

    with open(arc, 'r+b') as fh:
        for path, name in MOD_FILES.items():
            data = open(os.path.join(MOD_DIR, name), 'rb').read()
            comp = compress(data, 15)
            rec = records[path]
            f = record_fields(buf, rec)
            region = region_size(f)
            if len(comp) > region:
                return False, f'{path}: no cabe en su región ({len(comp)} > {region}).'
            fh.seek(f['offset'])
            fh.write(comp)
            fh.write(b'\0' * (region - len(comp)))
            struct.pack_into('<i', buf, rec + 12, len(comp))
            struct.pack_into('<i', buf, rec + 16, len(data))
            lines.append(f'{path}: {len(data)} bytes -> {len(comp)} comprimidos (región {region})')

    open(info, 'wb').write(compress(bytes(buf), wl))
    lines.append('')
    lines.append('Traducción instalada correctamente. ¡Disfruta del juego!')
    lines.append('Para revertir, vuelve a ejecutar el instalador y elige la opción de desinstalar.')
    return True, '\n'.join(lines)


# --------------------------------------------------------------------------- CLI
def run_cli(args):
    if not args.juego:
        return 2
    ok_dir, why = check_game_dir(args.juego)
    if not ok_dir:
        print('AVISO: no se puede instalar en esa carpeta.\n' + why)
        return 1
    ok, msg = revert(args.juego) if args.revertir else install(args.juego)
    print(msg)
    return 0 if ok else 1


# --------------------------------------------------------------------------- GUI
def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.withdraw()

    while True:
        folder = filedialog.askdirectory(
            title='Selecciona la carpeta del juego (la que contiene NieR Replicant ver.1.22474487139.exe)')
        if not folder:
            return 0
        folder = os.path.normpath(folder)
        ok_dir, why = check_game_dir(folder)
        if ok_dir:
            break
        messagebox.showerror('Carpeta incorrecta', why)

    if os.path.exists(manifest_path(os.path.join(folder, 'data'))):
        action = messagebox.askyesnocancel(
            'Traducción ya instalada',
            'En esa carpeta ya hay una traducción instalada.\n\n'
            '¿Quieres DESINSTALARLA y dejar el juego como estaba?\n'
            'Pulsa "No" para reinstalarla de nuevo.',
            icon='question')
        if action is None:
            return 0
        if action:
            ok, msg = revert(folder)
            (messagebox.showinfo if ok else messagebox.showerror)('Resultado', msg)
            return 0 if ok else 1

    try:
        ok, msg = install(folder)
    except Exception as e:  # noqa: BLE001 - show any failure to the user
        ok, msg = False, f'Error inesperado durante la instalación:\n{e}'
    (messagebox.showinfo if ok else messagebox.showerror)('Traducción NieR Replicant', msg)
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description='Instala la traducción fiel en NieR Replicant ver.1.22474487139.')
    ap.add_argument('--juego', help='Carpeta de instalación del juego')
    ap.add_argument('--revertir', action='store_true', help='Restaura el juego al estado original')
    args = ap.parse_args()
    if len(sys.argv) > 1:
        return run_cli(args)
    return run_gui()


if __name__ == '__main__':
    sys.exit(main())
