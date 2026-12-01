"""Tests for recommend.py using a monkeypatched _call_model."""

import openai
import pytest

import recommend

SAMPLE_RATED = [{"title": "Alien", "year": "1979", "stars": 5, "review": "Tense"}]


def test_missing_key_raises_recommend_error(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(recommend.RecommendError, match="OPENAI_API_KEY"):
        recommend.get_recommendations(SAMPLE_RATED)


def test_parses_fenced_json_and_caps_at_five(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    items = [{"title": f"Movie {i}", "year": "2020", "reason": "Good."} for i in range(7)]
    import json
    monkeypatch.setattr(recommend, "_call_model",
                        lambda prompt: f"```json\n{json.dumps(items)}\n```")
    recs = recommend.get_recommendations(SAMPLE_RATED)
    assert len(recs) == 5
    assert recs[0]["title"] == "Movie 0"


def test_bad_json_raises_recommend_error(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(recommend, "_call_model", lambda prompt: "Not JSON at all")
    with pytest.raises(recommend.RecommendError, match="valid JSON"):
        recommend.get_recommendations(SAMPLE_RATED)


def test_openai_error_wrapped_as_recommend_error(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    def boom(prompt):
        raise openai.APITimeoutError(request=None)

    monkeypatch.setattr(recommend, "_call_model", boom)
    with pytest.raises(recommend.RecommendError, match="APITimeoutError"):
        recommend.get_recommendations(SAMPLE_RATED)
