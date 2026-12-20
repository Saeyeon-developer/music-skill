"""Isolated 48 kHz float renderer for the project-local sfizz C API."""
import contextlib
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np

RATE = 48000
BLOCK = 512
DLL = Path(__file__).resolve().parents[4] / '.runtime/sfizz-1.2.3/bin/Release/sfizz.dll'
SHA256 = 'aa4bfa4ad9a57cfbb3c832a50be14bfe5aeaf7a36ffcdf0178547abe8719e653'


def load():
    if hashlib.sha256(DLL.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Unexpected sfizz DLL checksum')
    lib = c.CDLL(str(DLL))
    integer, handle = c.c_int, c.c_void_p
    def bind(name, args=(), ret=None):
        fn = getattr(lib, 'sfizz_' + name)
        fn.argtypes = [] if name == 'create_synth' else [handle, *args]
        fn.restype = ret
        return fn
    bind('create_synth', ret=handle)
    bind('free')
    bind('set_sample_rate', [c.c_float])
    bind('set_samples_per_block', [integer])
    bind('set_num_voices', [integer])
    bind('set_sample_quality', [integer, integer])
    bind('enable_freewheeling')
    bind('load_file', [c.c_char_p], c.c_bool)
    bind('get_num_regions', ret=integer)
    for op in ['note_on', 'note_off', 'cc']:
        bind('send_' + op, [integer]*3)
    bind('send_pitch_wheel', [integer]*2)
    bind('render_block', [c.POINTER(c.POINTER(c.c_float)), integer, integer])
    return lib


def write(lib, synth, path, frames, events):
    # Stream blocks to disk so late note releases and long cues need no second full-length buffer.
    data = np.empty((2, BLOCK), dtype='<f4')
    ptr = c.POINTER(c.c_float)
    channels = (ptr * 2)(*(x.ctypes.data_as(ptr) for x in data))
    dispatch = [lib.sfizz_send_cc, lib.sfizz_send_pitch_wheel, lib.sfizz_send_note_off, lib.sfizz_send_note_on]
    cursor = 0
    with open(path, 'wb') as wav:
        fmt = struct.pack('<HHIIHH', 3, 2, RATE, RATE*8, 8, 32)
        wav.write(b'RIFF' + struct.pack('<I', 36+frames*8) + b'WAVEfmt ' + struct.pack('<I',16)
                  + fmt + b'data' + struct.pack('<I', frames*8))
        peak = 0
        for start in range(0, frames, BLOCK):
            n = min(BLOCK, frames-start)
            while cursor < len(events) and events[cursor][0] < start+n:
                sample, op, *arg = events[cursor]
                if sample < start:
                    raise ValueError('Unordered SFZ events')
                dispatch[op](synth, sample-start, *arg)
                cursor += 1
            lib.sfizz_render_block(synth, channels, 2, n)
            block = data[:, :n]
            if not np.isfinite(block).all():
                raise ValueError('Non-finite sample from sfizz')
            peak = max(peak, float(np.abs(block).max()))
            wav.write(block.T.tobytes())
        if not peak or cursor != len(events):
            raise ValueError('Silent or incomplete SFZ take. Check preset and playable keys.')
        print('peak', peak, 'frames', frames, 'events', cursor)


def render(instrument, schedule, target):
    lib = load()
    synth = lib.sfizz_create_synth()
    if not synth:
        raise RuntimeError('Could not create sfizz synth')
    try:
        lib.sfizz_set_sample_rate(synth, RATE)
        lib.sfizz_set_samples_per_block(synth, BLOCK)
        lib.sfizz_set_num_voices(synth, 128)
        lib.sfizz_set_sample_quality(synth, 1, 8)
        lib.sfizz_enable_freewheeling(synth)
        if not lib.sfizz_load_file(synth, os.fsencode(instrument)) or lib.sfizz_get_num_regions(synth) < 1:
            raise ValueError('sfizz could not load the selected instrument')
        print('regions', lib.sfizz_get_num_regions(synth))
        recipe = json.loads(Path(schedule).read_text(encoding='utf-8'))
        write(lib, synth, target, recipe['frames'], recipe['events'])
    finally:
        lib.sfizz_free(synth)


def escape_unprintable():
    """The isolated worker runs with -I, outside the musiclib import path."""
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(errors='backslashreplace')


if __name__ == '__main__':
    escape_unprintable()
    render(*sys.argv[1:])
