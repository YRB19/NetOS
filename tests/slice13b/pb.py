"""Minimal Protobuf ENCODER used only to build test frames (the production code only decodes)."""

import struct


def varint(n):
    n &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def v(field, n):
    return varint(field << 3) + varint(n)


def d(field, x):
    return varint(field << 3 | 1) + struct.pack("<d", x)


def b(field, data):
    data = data.encode() if isinstance(data, str) else data
    return varint(field << 3 | 2) + varint(len(data)) + data


def ltpc(ltp, ltt, ltq=1, cp=100.0):
    return d(1, ltp) + v(2, ltt) + v(3, ltq) + d(4, cp)


def quote(bq, bp, aq, ap):
    return v(1, bq) + d(2, bp) + v(3, aq) + d(4, ap)


def ohlc(interval, o, h, low, c, vol, ts):
    return b(1, interval) + d(2, o) + d(3, h) + d(4, low) + d(5, c) + v(6, vol) + v(7, ts)


def feed(ltp, ltt, depth=(), candles=(), atp=100.5, vtt=5000, tbq=11.0, tsq=12.0, ltq=7):
    ff = b(1, ltpc(ltp, ltt, ltq))
    if depth:
        ff += b(2, b"".join(b(1, quote(*q)) for q in depth))
    if candles:
        ff += b(4, b"".join(b(1, ohlc(*c)) for c in candles))
    ff += d(5, atp) + v(6, vtt) + d(9, tbq) + d(10, tsq)
    return b(2, b(1, ff))  # Feed.fullFeed.marketFF


def response(feeds=None, info=None, ts=1, typ=1):
    out = v(1, typ)
    for key, fd in (feeds or {}).items():
        out += b(2, b(1, key) + b(2, fd))
    if ts:
        out += v(3, ts)
    if info:
        out += b(4, b"".join(b(1, b(1, seg) + v(2, st)) for seg, st in info.items()))
    return out
