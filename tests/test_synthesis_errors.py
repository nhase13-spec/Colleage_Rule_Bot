import pytest

from synthesis import SynthesisError, parse_llm_answer_content


def test_invalid_json_raises():
    with pytest.raises(SynthesisError, match="not valid JSON"):
        parse_llm_answer_content("not json")


def test_json_list_raises():
    with pytest.raises(SynthesisError, match="not an object"):
        parse_llm_answer_content("[1, 2, 3]")


def test_float_page_coerced():
    answer, pages, quote = parse_llm_answer_content(
        '{"answer": "Rule text", "pages": [1.0], "quote": "line"}'
    )
    assert answer == "Rule text"
    assert pages == [1]
    assert quote == "line"