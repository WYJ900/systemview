"""SystemView 5.0 build 046. Fixed graphs only. No dependency outside Python."""

import argparse
import hashlib
import json
import math
import re
import struct
from pathlib import Path


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def put(b, offset, fmt, *args):
    struct.pack_into("<" + fmt, b, offset, *args)


def get(b, offset, fmt):
    return struct.unpack_from("<" + fmt, b, offset)


def named(b, path):
    require(
        re.fullmatch(r"[A-Za-z0-9_-]{1,80}\.svu", path.name, re.I),
        "Use a short ASCII filename with .svu extension",
    )
    b[160:672] = ("SVU_NAME%" + path.name + "%SVU_NAME_END").encode().ljust(512)
    b[672:704] = f"SVU_BYTES%{len(b)}SVU_BYTES_END%".encode().ljust(32)
    return b


def title_row(title):
    """Two independent SystemView NotePads, in canvas units."""
    return [
        (155, 240, 450, 7650, title),
        (155, 8050, 450, 2420, "Created by WYJ"),
    ]


def annotations(rows):
    n = len(rows)
    blocks = bytearray(struct.pack("<h", n - 1))
    for val in (-1, 0, -1):
        blocks += struct.pack("<h", val) * n
    for y, x, h, w, text in rows:
        blocks += struct.pack(
            "<4h32sfi4h", y, x, h, w, b"Arial", 11, 0, 8, -32768, 5, -32768
        )
    labels = "\0".join(r[-1] for r in rows).encode("utf-16le")
    return blocks + struct.pack("<i", len(labels) - 1) + labels


def scope_tail():
    # Relative offsets in a 2-scope trailer. Reserved values are layout defaults.
    tail = bytearray(4896)

    def w(pos, fmt, *v):
        put(tail, pos, fmt, *v)

    w(120, "h", 1)
    w(126, "h", 50)
    tail[442:858] = b"\xff" * 416
    for k, token in enumerate([0, 0, 0, -1, 0, 1, 0]):
        w(494 + 52 * k, "h", token)
    w(858, "h", 5)
    w(872, "h4h", 3, -1, -1, -1, -1)
    w(882, "9f", 1, 5630, 8900, 17630, 4370, 1010, 8900, 17630, 4370)
    w(920, "5h", 46, 26, 100, 2, 2)
    for pos, scale, label, dx, dy in [
        (
            932,
            1.4996607218221374e-32,
            b"800e-3",
            0.0043868739157915115,
            0.05090489611029625,
        ),
        (
            1098,
            1.2246063538223773e-16,
            b"-500e-3",
            0.00439446372911334,
            0.10704915970563889,
        ),
    ]:
        w(pos + 16, "hh", -1, 1)
        w(pos + 24, "4dh", 1, 1, 0.01, scale, len(label))
        w(pos + 58, f"{len(label) + 10}sii", label, 28740, 7035)
        w(pos + 120 + len(label), "dd", dx, dy)
    for pos, v in [
        (2527, 97),
        (2629, 9),
        (2643, 1),
        (2649, 1),
        (2655, 1),
        (2665, 50),
        (2679, 197),
        (2881, 197),
        (3083, 20),
        (4817, 3),
    ]:
        tail[pos] = v
    for i in range(4):
        w(4733 + 20 * i, "16s", b" " * 16)
    w(4866, "5h", -1, 0, 0, 1, 1)
    w(4890, "3h", 1, 2, 3)
    return tail


def header(size):
    b = bytearray(size)
    b[:160] = b"".join(
        v.ljust(32)
        for v in (
            b"SystemView/System File*1.",
            b"5.0",
            b"046",
            b"12/12/2000",
            b"Win_32",
        )
    )
    put(b, 704, "i", 19)
    put(
        b,
        710,
        "18si4s4xf",
        "Licensee".encode("utf-16le"),
        3,
        "宋体".encode("utf-16le"),
        9,
    )
    return b


def sine(amp, freq, rate, count):
    require(
        all(math.isfinite(v) and v > 0 for v in (amp, freq, rate)) and 2 * freq < rate,
        "Require positive amplitude, frequency and sample rate with fs > 2*f",
    )
    require(
        2 <= count <= 1000000 and 1e-6 <= amp <= 1e6 and 1e-6 <= freq and rate <= 1e9,
        "Outside tested numeric limits",
    )
    b = header(2924)
    put(b, 744, "5h", 3, 1, 2, 0, 1)
    put(b, 780, "di3d", (count - 1) / rate, count, 1 / rate, rate, rate / count)
    # Token classes and sink indices. Graph: 0 -> 1 -> 2 and 0 -> 3.
    put(b, 816, "4h", 0, 5, 7, 7)
    put(b, 854, "5h", 1, -1, -1, -1, -1)
    put(b, 936, "4h", 2, 1, 0, 0)
    put(b, 952, "h", -1)
    b[964:1584] = b"\xff" * 620
    put(b, 1012, "h", 0)
    put(b, 1168, "hh", 1, 3)
    put(b, 1220, "h", 2)
    put(b, 1586, "6h", -1, -1, 6, -1, 1, 1)
    b[1598:1614] = b"\xff" * 16
    put(b, 1638, "h", 2)
    b[1642:1690] = b" " * 48
    put(b, 1690, "dd", amp, freq)
    put(b, 1826, "d", 2)
    put(b, 2234, "h", 5)
    put(b, 2244, "4I", 0x0150EA54, 0x002E5A20, 0x00053EBD, 0x00076516)
    xs = [800, 4237, 7681, 7681]
    ys = [3006, 7334, 7334, 3006]
    put(b, 2260, "18f", 28800, 16200, *xs, *ys, *[p + 240 for p in xs + ys])
    b[2332:2340] = b"\xff" * 8
    put(b, 2356, "8f", *([480] * 8))
    b[2388:2836] = b" " * 448
    b[2858:2922] = b"Arial".ljust(64)
    put(b, 2922, "h", 8)
    return (
        b
        + annotations(
            [
                *title_row("Sine and square | SystemView 5.0"),
                (2400, 395, 440, 3600, f"{amp:.9g} V / {freq:.9g} Hz"),
                (6740, 3900, 430, 1850, "X^2"),
                (2430, 7280, 400, 1560, "Input"),
                (6770, 7280, 400, 1560, "Output"),
                (1500, 395, 460, 6300, f"Fs {rate:.9g} Hz    N {count}"),
            ]
        )
        + scope_tail()
    )


def receiver(rate, fm):
    """961-tap, zero-DC Blackman FIR. Gain 2 at fm cancels coherent mixer's 1/2."""
    times = range(-480, 481)
    window = [
        0.42 + 0.5 * math.cos(math.pi * k / 480) + 0.08 * math.cos(math.pi * k / 240)
        for k in times
    ]
    basis = [math.cos(2 * math.pi * fm * k / rate) for k in times]
    mean = math.fsum(w * c for w, c in zip(window, basis)) / math.fsum(window)
    h = [w * (c - mean) for c, w in zip(basis, window)]
    gain = math.fsum(x * c for x, c in zip(h, basis))
    return [2 * x / gain for x in h]


def am_tail():
    # Offsets relative to end of FIR coefficients.
    buf = bytearray(7884)

    def w(offset, fmt, *vals):
        put(buf, offset - 14746, fmt, *vals)

    w(14750, "d", 1)
    w(14920, "h", -1)
    w(14924, "128s64s", b" " * 128, b"Custom Digital System".ljust(64))
    w(15406, "h", 1)
    w(15412, "h", 50)
    w(15726, "3h", 20, 20, 20)
    w(15744, "1248s", b"\xff" * 1248)
    # Parallel input and output connection metadata for each 26-port token.
    for i, ports in enumerate(
        [
            (),
            (),
            (),
            (0, 0),
            (0, 0),
            (0, 0),
            (0,),
            (0,),
            (0,),
            (0,),
            (0,),
            (0,),
            (),
            (),
            (),
            (0, 1),
            (3, 2),
            (4, 2),
            (5,),
            (0,),
            (3,),
            (4,),
            (6,),
            (2,),
        ]
    ):
        if ports:
            w(15744 + 52 * i, f"{len(ports)}h", *ports)
    w(16992, "h", 21)
    w(17022, "h4hf", 3, -1, -1, -1, -1, 1)
    for i, y in enumerate((891, 3398, 5898, 8398, 10898)):
        w(17036 + 16 * i, "4f", y, 11350, 15330, 2385)
    buf[17116 - 14746 : 18865 - 14746] = scope_tail()[918:2667]
    for pos, v in [(18893, 197), (19095, 197), (19297, 20), (22471, 11)]:
        buf[pos - 14746] = v
    for i in range(12):
        w(22227 + 20 * i, "16s", b" " * 16)
    w(22590, "hh", 1, 1)
    w(22608, "11h", *range(1, 12))
    return buf


def am(mu, fm, fc, count):
    rate = 48000
    require(
        math.isfinite(mu) and 0 <= mu <= 10, "mu must be in [0,10], zero selects DSB-SC"
    )
    require(
        200 <= fm <= 2500 and 2 * fm + 200 <= fc <= 10000,
        "Use 200..2500 Hz baseband and 2*fm+200 <= fc <= 10000 Hz",
    )
    require(
        1201 <= count <= 1000000, "Need 1201..1000000 samples for receiver settling"
    )
    # A fixed 1 V modulating tone with adjustable DC, unit peak carrier.
    dc = 1 / mu if mu else 0
    require(math.isfinite(dc) and dc <= 1000, "Bias would exceed 1000 V")
    b = header(5932)
    put(b, 744, "5h", 11, 3, 5, 1, 0)
    put(b, 780, "di3d", (count - 1) / rate, count, 1 / rate, rate, rate / count)
    put(b, 816, "12h", 0, 0, 0, 2, 6, 6, 4, 7, 7, 7, 7, 7)
    put(b, 840, "3h", 0, 1, 2)
    put(b, 928, "4h", 1, 2, 3, 4)
    b[936:960] = b"\xff" * 24
    edges = ((3, 7), (3,), (4, 5, 11), (4, 8), (5, 9), (6,), (10,))
    for i, out in enumerate(edges):
        put(b, 1176 + 2 * i, "h", len(out))
    put(b, 1224, "h", -1)
    b[1252:1872] = b"\xff" * 620
    b[1872:3120] = b"\xff" * 1248
    for i, out in enumerate(edges):
        put(b, 1248 + 52 * i, f"{len(out)}h", *([0] * len(out)))
        put(b, 1872 + 52 * i, f"{len(out)}h", *out)
    put(b, 3120, "12h", 0, 1, 0, -1, 10, -1, -1, 1, 1, 1, 1, 1)
    b[3144:3160] = b"\xff" * 16
    put(b, 3232, "h", 2)
    b[3236:3332] = b" " * 96
    put(b, 3332, "dd", 1, fm)
    put(b, 3468, "d", dc)
    put(b, 3604, "dd", 1, fc)
    put(b, 4148, "17d", 961, 1, 1, *([0] * 10), 7.865, 0, 1, 0)
    put(b, 4964, "h", 21)
    put(b, 4990, "4I", 0x013FFD3E, 0x00880F7B, 0x000E9EA1, 0x0002B12A)
    xs = [793, 793, 793, 2859, 4926, 6303, 8369] + [10435] * 5
    ys = [1563, 4070, 11570, 4070, 6570, 9070, 9070, 1563, 4070, 6570, 9070, 11570]
    put(b, 5006, "50f", 28800, 16200, *xs, *ys, *[p + 240 for p in xs + ys])
    b[5206:5230] = b"\xff" * 24
    put(b, 5278, "24f", *([480] * 24))
    b[5374:5822] = b" " * 448
    b[5866:5930] = b"Arial".ljust(64)
    put(b, 5930, "h", 8)
    title = "AM | Coherent detector" if mu else "DSB-SC | Coherent detector"
    notes = annotations(
        [
            *title_row(f"{title}    Fs 48000 Hz    N {count}"),
            (1010, 395, 395, 2100, f"{fm:g} Hz"),
            (3300, 160, 410, 2110, f"DC {dc:.6g} V"),
            (12100, 270, 425, 1990, f"{fc:g} Hz"),
            (3350, 2500, 400, 1480, "Bias"),
            (5900, 4430, 400, 1450, "Mod"),
            (8380, 5670, 400, 1710, "Mixer"),
            (8380, 7850, 400, 1630, "BPF"),
            (7900, 2050, 440, 2680, f"mu = {mu:g}" if mu else "DSB-SC"),
            (1000, 9800, 390, 1350, "Base"),
            (3510, 9800, 390, 1350, "Sum"),
            (6010, 9800, 390, 1350, "RF"),
            (8510, 9800, 390, 1350, "Out"),
            (11010, 9800, 390, 1350, "LO"),
        ]
    )
    return (
        b
        + notes
        + struct.pack("<4i961d", 0, 0, 0, 960, *receiver(rate, fm))
        + am_tail()
    )


def inspect_bytes(b):
    require(
        len(b) >= 1024
        and b.startswith(b"SystemView/System File*1.")
        and b[32:64].strip() == b"5.0"
        and b[64:96].strip() == b"046",
        "Expected SystemView 5.0 / 046",
    )
    size = re.fullmatch(rb"SVU_BYTES%([0-9]+)SVU_BYTES_END%", b[672:704].strip())
    require(size and int(size[1]) == len(b), "SVU_BYTES length mismatch")
    n = get(b, 744, "h")[0] + 1
    require(1 <= n <= 1024 and len(b) > 816 + 192 * n, "Unsupported token table")
    end, count, dt, rate, df = get(b, 780, "di3d")
    require(
        count >= 2
        and rate > 0
        and all(map(math.isfinite, [end, dt, rate, df]))
        and math.isclose(dt * rate, 1, rel_tol=1e-7)
        and math.isclose(df * count, rate, rel_tol=1e-7)
        and math.isclose(end * rate, count - 1, rel_tol=1e-7),
        "Unexpected time grid",
    )
    start = 816 + 192 * n
    padding = re.search(rb" {48,}", b[start : start + 64 * n + 256])
    require(padding, "Unsupported token parameter layout")
    params = start + padding.end()
    canvas = params + 136 * n + 18 + 2 * n
    require(canvas + 8 + 16 * n <= len(b), "Short parameter table")
    width, height = get(b, canvas, "2f")
    require(
        0 < width <= 1e6 and 0 < height <= 1e6,
        "Unknown arrangement of parameters and canvas",
    )
    coords = get(b, canvas + 8, f"{2 * n}f")
    kinds = get(b, 816, f"{n}h")
    counts = get(b, 816 + 30 * n, f"{n}h")
    nodes = []
    for i, (kind, k) in enumerate(zip(kinds, counts)):
        require(0 <= k <= 26, "Unsupported port count")
        targets = get(b, 816 + 88 * n + i * 52, f"{k}h")
        require(all(0 <= t < n for t in targets), "Connection outside graph")
        row = get(b, params + 136 * i, "17d")
        require(
            all(math.isfinite(x) for x in (*row, coords[i], coords[i + n])),
            "Non-finite token data",
        )
        nodes.append(
            dict(
                id=i,
                kind=kind,
                to=list(targets),
                xy=[coords[i], coords[i + n]],
                params_nonzero={j: v for j, v in enumerate(row) if v},
            )
        )
    return dict(
        version="5.0/046",
        bytes=len(b),
        samples=count,
        rate_hz=rate,
        end_s=end,
        interval_s=dt,
        bin_hz=df,
        tokens=n,
        wires=sum(counts),
        nodes=nodes,
    )


def generate(args):
    if args.command == "sine":
        b = sine(args.amp, args.hz, args.rate, args.samples)
        expected = [[1, 3], [2], [], []]
    else:
        require(
            args.command == "dsb" or args.mu > 0,
            "Use dsb for suppressed carrier, AM requires mu>0",
        )
        b = am(args.mu, args.fm, args.fc, args.samples)
        expected = [
            [3, 7],
            [3],
            [4, 5, 11],
            [4, 8],
            [5, 9],
            [6],
            [10],
            [],
            [],
            [],
            [],
            [],
        ]
    p = args.output
    named(b, p)
    report = inspect_bytes(b)
    require(
        [v["to"] for v in report["nodes"]] == expected
        and report["samples"] == args.samples,
        "Self-check failed",
    )
    with p.open("xb") as out:
        out.write(b)
    require(p.read_bytes() == b, "Readback mismatch")
    return {
        "created": str(p.resolve()),
        "sha256": hashlib.sha256(b).hexdigest(),
        **{k: v for k, v in report.items() if k != "nodes"},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser(
        "inspect", help="Read timing and token graph without launching SystemView"
    )
    inspect.add_argument("file", type=Path)
    s = sub.add_parser("sine", help="Sine -> square, two scopes")
    s.add_argument("output", type=Path)
    s.add_argument("--hz", type=float, default=6)
    s.add_argument("--amp", type=float, default=2)
    s.add_argument("--rate", type=float, default=600)
    s.add_argument("--samples", type=int, default=601)
    for name in ("am", "dsb"):
        a = sub.add_parser(name, help="Coherent single-tone receiver at 48 kHz")
        a.add_argument("output", type=Path)
        if name == "am":
            a.add_argument("--mu", type=float, default=0.75)
        else:
            a.set_defaults(mu=0)
        a.add_argument("--fm", type=float, default=200)
        a.add_argument("--fc", type=float, default=1000)
        a.add_argument("--samples", type=int, default=1441)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            result = inspect_bytes(args.file.read_bytes())
        else:
            result = generate(args)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, OSError, struct.error, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
