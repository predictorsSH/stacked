from stacked.digest import SentencePair

EN = "The team added rate limiting to keep the API from being overwhelmed by bots."
KO = "팀은 API가 봇에 의해 과부하되지 않도록 요청 속도 제한을 추가했다."

EXPRESSION_IN_SENTENCE = {
    "surface": "rate limiting",
    "base_form": "rate limiting",
    "meaning_ko": "요청 속도 제한",
    "kind": "technical",
}

EXPRESSION_NOT_IN_SENTENCE = {
    "surface": "load balancing",
    "base_form": "load balancing",
    "meaning_ko": "부하 분산",
    "kind": "technical",
}

EXPRESSION_WITH_FORM_CHANGE = {
    "surface": "being overwhelmed by",
    "base_form": "be overwhelmed by",
    "meaning_ko": "~에 압도되다, 감당 못 하게 되다",
    "kind": "general",
}

EXPRESSION_EMPTY_SURFACE = {
    "surface": "",
    "base_form": "rate limiting",
    "meaning_ko": "요청 속도 제한",
    "kind": "technical",
}

EXPRESSION_DIFFERENT_CASE = {
    "surface": "Rate Limiting",
    "base_form": "rate limiting",
    "meaning_ko": "요청 속도 제한",
    "kind": "technical",
}


def make_sentence(expressions: list[dict]) -> dict:
    return {"en": EN, "ko": KO, "expressions": expressions}


def test_sentence_pair_keeps_only_expressions_in_sentence():

    data = make_sentence(expressions=[EXPRESSION_IN_SENTENCE, EXPRESSION_NOT_IN_SENTENCE])

    sentence_pair = SentencePair.model_validate(data)

    assert [e.surface for e in sentence_pair.expressions] == ["rate limiting"]
