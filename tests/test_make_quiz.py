"""第6回宿題: クイズ生成と範囲外引数のテスト。"""

import json

import pytest

from app.tools import load_glossary, make_quiz


@pytest.mark.parametrize("lecture", [2, 6])
def test_make_quiz_valid(lecture):
    """指定した講義回の用語から問題が作成される。"""
    result = json.loads(make_quiz(lecture))

    assert result["lecture"] == lecture
    assert result["question"]
    assert result["answer"]
    assert "error" not in result

    # 問題と正解が用語集に実在することを確認する
    assert any(
        entry["lecture"] == lecture
        and result["question"] == f"「{entry['term']}」の意味は？"
        and result["answer"] == entry["definition"]
        for entry in load_glossary()
    )


@pytest.mark.parametrize("lecture", [99, 0, -1])
def test_make_quiz_invalid(lecture):
    """範囲外の引数には理由と修正候補を返す。"""
    result = json.loads(make_quiz(lecture))

    expected = sorted({
        entry["lecture"] for entry in load_glossary()
    })

    assert "error" in result
    assert result["requested_lecture"] == lecture
    assert result["available_lectures"] == expected
    assert "lecture" in result["error"]
    assert str(lecture) in result["error"]
    assert "question" not in result
    assert "answer" not in result


def test_make_quiz_recovery():
    """エラー応答に含まれる修正候補で再実行できる。"""
    invalid = json.loads(make_quiz(99))

    corrected_lecture = max(invalid["available_lectures"])
    recovered = json.loads(make_quiz(corrected_lecture))

    assert recovered["lecture"] == corrected_lecture
    assert recovered["question"]
    assert recovered["answer"]
    assert "error" not in recovered
