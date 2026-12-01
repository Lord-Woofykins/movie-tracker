"""Tests for main.py routes, using TestClient with fake TMDb and OpenAI."""

import pytest


def test_home_ok(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Movie Tracker" in response.text


def test_search_blank_shows_form(client):
    response = client.get("/search")
    assert response.status_code == 200
    assert 'name="q"' in response.text


def test_search_renders_posters_from_fake(client):
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "Alien" in response.text
    assert "https://image.tmdb.org/t/p/w342/alien.jpg" in response.text

def test_search_tmdb_error_is_shown_not_500(client, monkeypatch):
    monkeypatch.setenv("TMDB_API_KEY", "bad-key")
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "rejected the API key" in response.text