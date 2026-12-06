"""A request to make a game builds, in Bulgarian or English, short or long.

Found 2026-12-06: the small-talk check matched substrings ("hi" in "this", "ship" and "high"; "ок" in "покриви"), every
message under 40 characters was small talk, and the game detector knew no Bulgarian genre and no inflected form
("играта", "тетрис", "шутър", "платформър"). Most real game asks were answered as chat and nothing was built.
"""
from __future__ import annotations

import pytest

from daedalus.game_engineer import looks_like_game, wants_game_build
from daedalus.playground_agent_routing import treat_as_conversational
from daedalus.tool_router import match_playbook

GAME_ASKS = [
    "Make a snake game",
    "направи тетрис",
    "Създай космически шутър",
    "направи играта по-бърза",
    "Искам игра с коли",
    "Направи ми платформър с лисица, която скача по покриви и събира фенери",
    "Make a platformer where the fox jumps over high rooftops and collects lanterns",
    "Build a space shooter with this neon ship and three waves of enemies",
    "Направи стрелялка с извънземни",
    "създай пъзел с цветни блокчета",
    "make a tower defense",
]


@pytest.mark.parametrize("ask", GAME_ASKS)
def test_a_game_request_is_a_build_not_chat(ask):
    assert looks_like_game(ask), ask
    assert wants_game_build(ask), ask
    assert treat_as_conversational(ask) is False, ask
    assert match_playbook(ask).id != "talk", ask


@pytest.mark.parametrize("ask", [
    "здравей, как си?",
    "hi",
    "благодаря!",
    "Обясни ми какво е Python",
    "this is high quality",
])
def test_small_talk_stays_small_talk(ask):
    assert wants_game_build(ask) is False
    assert treat_as_conversational(ask) is True


def test_a_question_about_a_game_is_not_a_build_order():
    ask = "What do you think about Tetris?"
    assert looks_like_game(ask)
    assert not wants_game_build(ask)


@pytest.mark.parametrize("ask", [
    "Build a space shooter with this neon ship and three waves of enemies and make it hard",
    "Направи ми платформър с лисица, която скача по покриви и събира фенери",
])
def test_smalltalk_words_inside_other_words_do_not_count(ask):
    """"hi" inside "this"/"ship", "ок" inside "покриви": not a greeting."""
    from daedalus.playground_agent_routing import _SMALLTALK_RE

    assert _SMALLTALK_RE.search(ask) is None


@pytest.mark.parametrize("ask", ["направи тетрис", "Направи змийка", "make a breakout clone"])
def test_named_arcade_titles_pick_the_arcade_playbook(ask):
    assert match_playbook(ask).id == "playground.arcade"


def test_ordinary_bulgarian_words_are_not_games():
    for text in ("Обясни ми какво е Python", "мобилна платформа за поръчки", "боса по плажа"):
        assert not looks_like_game(text), text
