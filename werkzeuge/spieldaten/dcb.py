# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Handels-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       01.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Liest die Spieldatenbank von Star Citizen (Data\Game2.dcb, DataCore
#   Version 8): Strukturen, Eigenschaften, Datensätze und ihre Werte. Daraus
#   entstehen bei jedem Patch die Waren-Kennnummern und der Gegenstands-
#   Katalog. Aufbau selbst erschlossen (01.12.2026, Patch 4.10.3) und an der
#   Dateilänge geprüft: Die Tabellen gehen genau bis zum Dateiende auf.
#   GUIDs stehen mit vertauschten 8-Byte-Hälften in der Datei.
# =============================================================================
"""Minimal reader for Star Citizen DataCore (Game2.dcb, version 8). Read-only."""
import struct
import uuid

SZ = {0x1: 1, 0x2: 1, 0x3: 2, 0x4: 4, 0x5: 8, 0x6: 1, 0x7: 2, 0x8: 4, 0x9: 8, 0xA: 4, 0xB: 4, 0xC: 8,
      0xD: 4, 0xE: 16, 0xF: 4, 0x110: 8, 0x210: 8, 0x310: 20}
FMT = {0x1: "<?", 0x2: "<b", 0x3: "<h", 0x4: "<i", 0x5: "<q", 0x6: "<B", 0x7: "<H", 0x8: "<I", 0x9: "<Q",
       0xB: "<f", 0xC: "<d"}


def guid(b):
    return str(uuid.UUID(bytes=b[:8][::-1] + b[8:][::-1]))


class DCB:
    def __init__(self, source):
        """source: path of Game2.dcb or its content as bytes."""
        d = self.d = source if isinstance(source, (bytes, bytearray)) else open(source, "rb").read()
        h = struct.unpack_from("<" + "I" * 30, d, 0)
        if h[1] != 8:
            raise ValueError(f"DataCore-Version {h[1]} statt 8 – der Leser muss angepasst werden")
        (ns, npd, ne, nm, nr) = h[4:9]
        vc = h[9:28]
        text_len, blob_len = h[28], h[29]
        p = 120
        self.structs = [struct.unpack_from("<IIHHI", d, p + i * 16) for i in range(ns)]; p += ns * 16
        self.props = [struct.unpack_from("<IHHHH", d, p + i * 12) for i in range(npd)]; p += npd * 12
        p += ne * 8
        self.maps = [struct.unpack_from("<II", d, p + i * 8) for i in range(nm)]; p += nm * 8
        self.rec_off = p; self.nrec = nr; p += nr * 36
        # value arrays: int8 int16 int32 int64 uint8 uint16 uint32 uint64 bool single double guid string
        # locale enum strong weak reference enum_option  (counts in header order: bool first)
        (cbool, ci8, ci16, ci32, ci64, cu8, cu16, cu32, cu64, cf, cd, cg, cs, cl, cen, cst, cw, cr, ceo) = vc
        order = [("i8", ci8, 1), ("i16", ci16, 2), ("i32", ci32, 4), ("i64", ci64, 8), ("u8", cu8, 1),
                 ("u16", cu16, 2), ("u32", cu32, 4), ("u64", cu64, 8), ("bool", cbool, 1), ("f", cf, 4),
                 ("d", cd, 8), ("g", cg, 16), ("s", cs, 4), ("l", cl, 4), ("en", cen, 4), ("st", cst, 8),
                 ("w", cw, 8), ("r", cr, 20), ("eo", ceo, 4)]
        self.arr = {}
        for k, c, s in order:
            self.arr[k] = (p, s); p += c * s
        self.text = p; p += text_len
        self.blob = p; p += blob_len
        self.inst = {}
        for cnt, si in self.maps:
            size = self.structs[si][4]
            self.inst[si] = (p, size); p += cnt * size
        self.end = p

    def tstr(self, o):
        e = self.d.find(b"\0", self.text + o); return self.d[self.text + o:e].decode("utf-8", "replace")

    def bstr(self, o):
        e = self.d.find(b"\0", self.blob + o); return self.d[self.blob + o:e].decode("utf-8", "replace")

    def all_props(self, si):
        name, parent, cnt, first, _ = self.structs[si]
        base = [] if parent == 0xFFFFFFFF else self.all_props(parent)
        return base + [self.props[first + i] for i in range(cnt)]

    def records(self):
        for i in range(self.nrec):
            no, fo, f3, si = struct.unpack_from("<IIII", self.d, self.rec_off + i * 36)
            g = guid(self.d[self.rec_off + i * 36 + 16:self.rec_off + i * 36 + 32])
            inst, size = struct.unpack_from("<HH", self.d, self.rec_off + i * 36 + 32)
            yield dict(name=self.bstr(no), file=self.tstr(fo), struct=si, sname=self.bstr(self.structs[si][0]),
                       guid=g, inst=inst)

    def read(self, si, idx, depth=2):
        off, size = self.inst[si]
        return self._read_at(si, off + idx * size, depth)[0]

    def _scalar(self, t, p):
        d = self.d
        if t in FMT: return struct.unpack_from(FMT[t], d, p)[0]
        if t == 0xA: return self.tstr(struct.unpack_from("<I", d, p)[0])
        if t == 0xD: return self.tstr(struct.unpack_from("<I", d, p)[0])
        if t == 0xF: return self.tstr(struct.unpack_from("<I", d, p)[0])
        if t == 0xE: return guid(d[p:p + 16])
        if t == 0x310: return ("ref", guid(d[p + 4:p + 20]))
        if t in (0x110, 0x210): return ("ptr", *struct.unpack_from("<II", d, p))
        return None

    def _read_at(self, si, p, depth):
        out = {}
        for (pn, psi, t, conv, _) in self.all_props(si):
            n = self.bstr(pn)
            if conv == 0:
                if t == 0x10:
                    v, p = self._read_at(psi, p, depth - 1)
                    out[n] = v
                else:
                    out[n] = self._scalar(t, p); p += SZ[t]
            else:
                cnt, first = struct.unpack_from("<II", self.d, p); p += 8
                out[n] = ("arr", t, cnt, first, psi)
        return out, p
