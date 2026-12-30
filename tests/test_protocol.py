"""The engine refuses invalid or truncated input without publishing partial output."""

import struct
import subprocess

import pytest

import rattle_seqmetrics as rs


def packet(*nums):
    return struct.pack(f"<{len(nums)}I", *nums)


@pytest.mark.parametrize(
    "bad",
    [
        b"x",
        packet(1),
        packet(0, 9, 0),
        packet(3, 0, 0),
        packet(1, 4097, 0, *([1] * 4097)),
        packet(2, 2, 2, 0, 0, 0, 0),
        packet(2, 4, 4, 40001, 0, 0, 0, 0, 0, 0, 0),
        packet(2, 4, 6, *([0] * 10)),
        packet(2, 5, 5, *([0] * 10)),
    ],
)
def test_rejects_malformed_record(bad):
    proc = subprocess.run(
        [str(rs._engine())],
        check=False,
        input=packet(0, 1, 1, 8, 8) + bad,
        capture_output=True,
        timeout=10,
    )
    assert proc.returncode == 2
    assert proc.stdout == b""


def test_limited_request(monkeypatch):
    monkeypatch.setattr(rs, "_MAX_BYTES", 19)
    with pytest.raises(ValueError):
        rs.lcsseq_batch([("x", "y")])


def test_missing_binary(monkeypatch, tmp_path):
    monkeypatch.setenv("RATTLE_SEQMETRICS_BIN", str(tmp_path / "missing"))
    with pytest.raises(FileNotFoundError):
        rs.lcs_length_batch([("a", "b")])


def test_bad_response(monkeypatch):
    monkeypatch.setattr(rs, "_send", lambda _: b"")
    for fn in (rs.rouge_l_batch, rs.lcsseq_batch):
        with pytest.raises(RuntimeError):
            fn([("abc", "a")])
