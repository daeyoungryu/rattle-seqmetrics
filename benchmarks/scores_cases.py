"""Fixed inputs for edit distance and QR penalty benchmarks."""

from random import Random

from nltk.metrics.distance import edit_distance
from qrcode import QRCode
from qrcode.util import lost_point

from rattle_seqmetrics.scores import edit_distance_batch, qr_penalties_batch


def _qr(index, version):
    code = QRCode(version=version, border=0, mask_pattern=index % 8)
    code.add_data(f"order-{index:04d}")
    code.make(fit=False)
    return code.get_matrix()


def edit_inputs():
    rng = Random(7413)
    for n, length in [(1, 16), (16, 128)]:
        pairs = [
            tuple("".join(rng.choices("abcd한글🚂", k=length)) for _ in range(2))
            for _ in range(n)
        ]
        yield n, pairs


def native_control(batch_size):
    from rapidfuzz.distance import Levenshtein

    pairs = dict(edit_inputs())[batch_size]
    return lambda: [Levenshtein.distance(a, b) for a, b in pairs]


def cases():
    for n, pairs in edit_inputs():
        yield (
            "nltk",
            n,
            lambda p=pairs: [edit_distance(a, b) for a, b in p],
            lambda p=pairs: edit_distance_batch(p),
        )
    for n, version in [(1, 1), (32, 20)]:
        grids = [_qr(i, version) for i in range(n)]
        yield (
            "qrcode",
            n,
            lambda g=grids: [lost_point(grid) for grid in g],
            lambda g=grids: qr_penalties_batch(g),
        )
