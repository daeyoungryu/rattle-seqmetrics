"""Differential tests against unmodified Python releases and an LCS oracle."""

from itertools import product
from random import Random

import pytest
import textdistance
from rouge_score.rouge_scorer import RougeScorer

from rattle_seqmetrics import (
    Score,
    frechet_batch,
    lcs_length_batch,
    lcsseq_batch,
    rouge_l_batch,
    score_from_length,
)


def strings():
    return ["".join(chars) for n in range(6) for chars in product("ab", repeat=n)]


def subsequences(s):
    out = {""}
    for c in s:
        out |= {x + c for x in out}
    return out


def test_exhaustive_short_strings():
    words = strings()
    choices = {w: subsequences(w) for w in words}
    pairs = list(product(words, repeat=2))
    values = lcsseq_batch(pairs)
    lengths = lcs_length_batch(pairs)
    for (a, b), value, length in zip(pairs, values, lengths, strict=True):
        valid = choices[a] & choices[b]
        assert value in valid
        assert len(value) == length == max(map(len, valid))
        assert value == textdistance.lcsseq(a, b)


def test_lcs_unicode_and_ties():
    rng = Random(177)
    alphabet = "aé\u0301\t\n\x00🚄한글 \u200d\ud800\udfff"
    pairs = [("ab", "ba"), ("ba", "ab"), ("banana", "cabana"), ("", "abc")]
    for _ in range(250):
        pairs.append(
            tuple("".join(rng.choices(alphabet, k=rng.randrange(40))) for _ in range(2))
        )
    expected = [textdistance.lcsseq(a, b) for a, b in pairs]
    assert expected[:2] == ["a", "b"]
    assert lcsseq_batch(iter(pairs)) == expected
    assert lcs_length_batch(pairs) == list(map(len, expected))


def test_rouge_default_tokenizer_and_score():
    rng = Random(283)
    reference = RougeScorer(["rougeL"], use_stemmer=False)
    pairs = [("", ""), ("한글", "한글"), ("İK foo12", "IK foo 12"), ("123", "")]
    atoms = [
        "a",
        "123",
        "Blue.",
        "ROUGE-L!",
        "a",
        "한글",
        "x3",
        "\r\n",
        "'s",
        "가\x00a",
    ]
    for _ in range(500):
        pairs.append(
            tuple(" ".join(rng.choices(atoms, k=rng.randrange(50))) for _ in range(2))
        )
    assert rouge_l_batch(pairs) == [reference.score(a, b)["rougeL"] for a, b in pairs]


def test_rouge_custom_tokenizer():
    class Korean:
        tokenize = staticmethod(str.split)

    reference = RougeScorer(["rougeL"], tokenizer=Korean())
    pairs = [("서울 출발 오늘", "서울 도착"), ("알림", "알림"), ("", "A")]
    got = rouge_l_batch(pairs, tokenizer=str.split)
    assert got == [reference.score(a, b)["rougeL"] for a, b in pairs]
    assert got[0].precision == 0.5
    assert got[0].recall == 1 / 3
    assert got[1] == Score(1, 1, 1)
    assert rouge_l_batch([("한글", "한글")]) == [Score(0, 0, 0)]


def test_limits():
    s = "🧩" * 4096
    assert lcs_length_batch([(s, s)]) == [4096]
    assert lcsseq_batch([(s, s)]) == [s]
    assert rouge_l_batch([("x " * 4096, "x")])[0].recall == 1 / 4096
    with pytest.raises(ValueError):
        lcsseq_batch([(s + "a", "b")])
    with pytest.raises(ValueError):
        rouge_l_batch([("x " * 4097, "x")])
    with pytest.raises(ValueError):
        score_from_length(3, 2, 3)
    with pytest.raises(TypeError):
        lcsseq_batch([(b"X", "Y")])


@pytest.mark.parametrize(
    "fn", [lcs_length_batch, lcsseq_batch, rouge_l_batch, frechet_batch]
)
def test_empty_batch(monkeypatch, fn):
    monkeypatch.setenv("RATTLE_SEQMETRICS_BIN", "/no/worker/needed")
    assert fn([]) == []
