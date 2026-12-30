import random

import pytest
from openpyxl.utils.cell import coordinate_to_tuple, get_column_letter

from rattle_seqmetrics.cells import coordinates_to_tuples


def test_excel_coordinates():
    assert coordinates_to_tuples([]) == []
    assert coordinates_to_tuples(["A1", "Z9", "Aa10", "xfd1048576", "A1"]) == [
        (1, 1),
        (9, 26),
        (10, 27),
        (1048576, 16384),
        (1, 1),
    ]


def test_excel_every_column():
    rng = random.Random(42)
    labels = []
    for col in range(1, 16385):
        name = get_column_letter(col)
        labels.append(f"{name.lower() if col % 2 else name}{rng.randint(1, 1048576)}")
    assert coordinates_to_tuples(labels) == [coordinate_to_tuple(s) for s in labels]


@pytest.mark.parametrize("label", ["A1", "A10", "A101", "A1001"])
def test_excel_word_padding(label):
    assert coordinates_to_tuples([label]) == [coordinate_to_tuple(label)]


@pytest.mark.parametrize(
    "label",
    [
        "",
        "A",
        "1",
        "1A",
        "A0",
        "B01",
        "A1B",
        "XFE1",
        "AAAA1",
        "A1048577",
        "$A$1",
        "A1:A2",
        "Sheet!A1",
        " A1",
        "A1 ",
        "A1\r",
        "A1\nB2",
        "A1\x00",
        "가1",
        "A１",
    ],
)
def test_excel_rejects_invalid_member(label):
    with pytest.raises(ValueError):
        coordinates_to_tuples(["A1", label, "B2"])
