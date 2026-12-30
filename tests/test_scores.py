"""Reference checks for edit distances and QR mask penalties."""

import struct
from itertools import product
from random import Random

import pytest
from nltk.metrics.distance import edit_distance
from qrcode import QRCode
from qrcode.util import lost_point

from rattle_seqmetrics import scores
from rattle_seqmetrics._worker import InvalidInput, _send
from rattle_seqmetrics.scores import edit_distance_batch, qr_penalties_batch


def test_edits():
    words = ["".join(bits) for n in range(5) for bits in product("ab", repeat=n)]
    words += ["서울", "🚄", "\ud800", "\x00", "e\u0301", "é", "a🚄한"]
    pairs = list(product(words, repeat=2))
    assert edit_distance_batch(iter(pairs)) == [edit_distance(*p) for p in pairs]
    assert edit_distance_batch([("ba", "ab"), ("kitten", "sitting")]) == [2, 3]


def test_edit_limits():
    long = "x" * 4096
    assert edit_distance_batch([("", long), (long, "")]) == [4096, 4096]
    with pytest.raises(TypeError):
        edit_distance_batch([("OK", b"x")])
    with pytest.raises(ValueError):
        edit_distance_batch([(long + "x", "")])
    with pytest.raises(ValueError, match="work"):
        edit_distance_batch([(long, long)] * 9)


def test_qr_patterns():
    rng = Random(43)
    grids = []
    for n in [1, 2, 4, 5, 6, 10, 11, 12, 18, 21, 25, 57, 177]:
        grids.extend([[[v] * n for _ in range(n)] for v in (0, 1)])
        grids.extend(
            [[rng.random() < p for _ in range(n)] for _ in range(n)]
            for p in (0.1, 0.5, 0.85)
        )
    for pattern in ["10111010000", "00001011101", "000010111010000"]:
        rows = [list(map(int, pattern))] * len(pattern)
        grids.extend([rows, list(zip(*rows))])
    assert qr_penalties_batch(iter(grids)) == [lost_point(g) for g in grids]


def test_qr_versions():
    grids = []
    for version in (1, 11, 40):
        for mask in range(8):
            qr = QRCode(version=version, border=0, mask_pattern=mask)
            qr.add_data("서울")
            qr.make(fit=False)
            grids.append(qr.get_matrix())
    assert qr_penalties_batch(grids) == [lost_point(g) for g in grids]


@pytest.mark.parametrize("bad", [[], [[1, 0]], [[2]], [[-1]], [[256]], [[1]] * 178])
def test_qr_invalid(bad):
    with pytest.raises(ValueError):
        qr_penalties_batch([bad])


@pytest.mark.parametrize(
    "words",
    [
        (11, 1, 0, 0x110000),
        (12, 1, 0, 3),
        (12, 1, 1, 1, 0x0101),  # nonzero padding
        (12, 1, 1, 2, 0x02010100),
    ],
)
def test_invalid_records(words):
    with pytest.raises(InvalidInput):
        _send(bytearray(struct.pack(f"<{len(words)}I", *words)))


def test_batch_limits(monkeypatch):
    assert qr_penalties_batch([]) == edit_distance_batch([]) == []
    monkeypatch.setattr(scores, "_MAX_BYTES", 19)
    with pytest.raises(ValueError):
        qr_penalties_batch([[[1]]])
    with pytest.raises(ValueError):
        edit_distance_batch([("a", "b")])
