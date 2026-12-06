# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Handels-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       01.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Liest einzelne Dateien aus der Data.p4k von Star Citizen, ohne alles zu
#   entpacken. Die p4k ist ein ZIP64-Archiv mit eigenen Zusatzfeldern (an
#   denen Pythons zipfile scheitert) und zstd-komprimierten Einträgen
#   (Methode 100). Das Inhaltsverzeichnis wird hier selbst gelesen; die p4k
#   wird nur gelesen, nie verändert.
#
#   Benötigt: Python 3.14+ (compression.zstd).
# =============================================================================
"""Read single entries from Star Citizen's Data.p4k (ZIP64, method 100 = zstd). Read-only."""
from __future__ import annotations

import struct
from collections.abc import Iterator
from pathlib import Path


def entries(f) -> Iterator[tuple[str, int, int, int, int, bool]]:
    """Yield (name, method, compressed size, size, local header offset, encrypted) for every entry."""
    f.seek(0, 2)
    size = f.tell()
    f.seek(max(0, size - 65536 - 22))
    tail = f.read()
    i = tail.rfind(b"PK\x06\x07")  # zip64 end-of-central-directory locator
    if i < 0:
        raise ValueError("Kein ZIP64-Verzeichnis gefunden – ist das eine Data.p4k?")
    f.seek(struct.unpack_from("<Q", tail, i + 8)[0])
    e = f.read(56)
    if e[:4] != b"PK\x06\x06":
        raise ValueError("ZIP64-Verzeichnis beschädigt")
    n, cd_size, cd_off = struct.unpack_from("<QQQ", e, 32)
    f.seek(cd_off)
    cd = f.read(cd_size)
    p = 0
    for _ in range(n):
        if cd[p:p + 4] != b"PK\x01\x02":
            raise ValueError(f"Verzeichniseintrag beschädigt bei {p}")
        method = struct.unpack_from("<H", cd, p + 10)[0]
        csize, usize = struct.unpack_from("<II", cd, p + 20)
        nlen, xlen, clen = struct.unpack_from("<HHH", cd, p + 28)
        lho = struct.unpack_from("<I", cd, p + 42)[0]
        name = cd[p + 46:p + 46 + nlen].decode("utf-8", "replace")
        x = cd[p + 46 + nlen:p + 46 + nlen + xlen]
        q, crypt = 0, False
        while q + 4 <= len(x):
            tp, ln = struct.unpack_from("<HH", x, q)
            body = x[q + 4:q + 4 + ln]
            if tp == 1:  # zip64: the 0xFFFFFFFF fields follow in this order
                vals, k = [], 0
                for cur in (usize, csize, lho):
                    if cur == 0xFFFFFFFF and k + 8 <= len(body):
                        vals.append(struct.unpack_from("<Q", body, k)[0])
                        k += 8
                    else:
                        vals.append(cur)
                usize, csize, lho = vals
            elif tp == 0x5003 and len(body) >= 4:
                crypt = struct.unpack_from("<I", body, 0)[0] == 1
            q += 4 + ln
        yield name, method, csize, usize, lho, crypt
        p += 46 + nlen + xlen + clen


def read(f, ent) -> bytes:
    """Return the uncompressed content of one entry from entries()."""
    from compression import zstd
    name, method, csize, _usize, lho, crypt = ent
    if crypt:
        raise ValueError(f"{name}: verschlüsselt")
    f.seek(lho)
    h = f.read(30)
    if h[:4] != b"PK\x03\x04":
        raise ValueError(f"{name}: lokaler Kopf beschädigt")
    nlen, xlen = struct.unpack_from("<HH", h, 26)
    f.seek(lho + 30 + nlen + xlen)
    data = f.read(csize)
    if method == 0:
        return data
    if method == 100:
        return zstd.decompress(data)
    raise ValueError(f"{name}: Methode {method} unbekannt")


def get(p4k: Path, wanted: list[str]) -> dict[str, bytes]:
    """Read the named entries (case-insensitive, backslashes as in the archive) in one pass."""
    want = {w.lower(): w for w in wanted}
    out: dict[str, bytes] = {}
    with open(p4k, "rb") as f:
        for ent in entries(f):
            k = ent[0].lower()
            if k in want:
                out[want[k]] = read(f, ent)
                if len(out) == len(want):
                    break
    missing = [w for w in wanted if w not in out]
    if missing:
        raise ValueError("Nicht in der p4k: " + ", ".join(missing))
    return out
