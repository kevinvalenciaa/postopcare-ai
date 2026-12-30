from typing import Callable

import pytest
from openai import APITimeoutError

from core.ai_check.checker import check_or_say_why_not
from core.ai_check.shown import ShownGuide
from core.drafting.drafter import draft_guide
from core.llm_client import (
    ModelReply,
    RefusedError,
    UnusableReplyError,
    generate_json,
)
from core.sheets.sorter import sort_sheet
from ingestion.source_importer import packet_for
from tests.fake_openai import (
    ANSWERING_MODEL,
    CUT_OFF_REPLY,
    EMPTY_REPLY,
    FAKE_REPLY,
    REFUSAL,
    FakeModel,
    Reply,
)

# https://developers.openai.com/api/docs/guides/reasoning
RECOMMENDED_ROOM_FOR_REASONING = 25_000
TASK_MODEL = "model-for-this-task"

SCHEMA = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}


def ask(timeout_seconds: float = 5) -> ModelReply:
    return generate_json(
        "Any prompt", "Any role", "answer", SCHEMA, timeout_seconds, default_model=TASK_MODEL
    )


def sent_request(fake_model: FakeModel) -> dict:
    ask()
    return fake_model.requests[-1]


def test_model_of_the_task_is_requested_when_none_is_set(fake_model: FakeModel):
    assert sent_request(fake_model)["model"] == TASK_MODEL


def test_model_setting_replaces_the_model_of_the_task(
    fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("OPENAI_MODEL", "another-model")

    assert sent_request(fake_model)["model"] == "another-model"


@pytest.mark.parametrize(
    ("do_task", "model"),
    [
        (lambda: sort_sheet("Walk a little every day."), "gpt-6-luna"),
        (lambda: draft_guide(packet_for("knee-replacement")), "gpt-6.1-terra"),
        (lambda: check_or_say_why_not(ShownGuide("Walk a little every day.", ())), "gpt-6.1-terra"),
    ],
    ids=["sort", "draft", "check"],
)
def test_each_task_has_a_model_of_its_own(
    fake_model: FakeModel, do_task: Callable[[], object], model: str
):
    do_task()
    assert fake_model.requests[-1]["model"] == model


@pytest.mark.parametrize("parameter", ["temperature", "max_tokens"])
def test_parameters_reasoning_models_can_reject_are_not_sent(
    fake_model: FakeModel, parameter: str
):
    assert parameter not in sent_request(fake_model)


def test_output_limit_leaves_room_for_reasoning(fake_model: FakeModel):
    limit = sent_request(fake_model)["max_completion_tokens"]

    assert limit >= RECOMMENDED_ROOM_FOR_REASONING


def test_model_is_asked_to_think_a_little(fake_model: FakeModel):
    assert sent_request(fake_model)["reasoning_effort"] == "low"


def test_reply_holds_the_text(fake_model: FakeModel):
    fake_model.queue(Reply(content=FAKE_REPLY))

    assert ask().text == FAKE_REPLY


def test_reply_names_the_model_that_answered(fake_model: FakeModel):
    assert ask().model == ANSWERING_MODEL


@pytest.mark.parametrize(
    "reply", [EMPTY_REPLY, Reply(content=None), Reply(content=" \n")], ids=["empty", "null", "blank"]
)
def test_empty_reply_is_an_error(fake_model: FakeModel, reply: Reply):
    fake_model.queue(reply)

    with pytest.raises(UnusableReplyError, match="empty reply"):
        ask()


@pytest.mark.parametrize(
    "reply",
    [
        CUT_OFF_REPLY,
        Reply(content="", finish_reason="length"),
        Reply(content="Call your", finish_reason="content_filter"),
    ],
    ids=["part-way", "before-any-text", "by-content-filter"],
)
def test_cut_off_reply_is_an_error(fake_model: FakeModel, reply: Reply):
    fake_model.queue(reply)

    with pytest.raises(UnusableReplyError, match=f"did not finish.*{reply.finish_reason}"):
        ask()


def test_refusal_is_not_reported_as_an_empty_reply(fake_model: FakeModel):
    fake_model.queue(REFUSAL)

    with pytest.raises(RefusedError, match="refused"):
        ask()


def test_words_of_a_refusal_are_not_repeated(fake_model: FakeModel):
    fake_model.queue(REFUSAL)

    with pytest.raises(RefusedError) as refused:
        ask()
    assert REFUSAL.refusal not in str(refused.value)


def test_json_is_requested_with_a_strict_schema(fake_model: FakeModel):
    assert sent_request(fake_model)["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "answer", "strict": True, "schema": SCHEMA},
    }


def test_openai_is_asked_not_to_keep_the_request(fake_model: FakeModel):
    assert sent_request(fake_model)["store"] is False


def test_slow_answer_is_given_up_after_one_attempt(fake_model: FakeModel):
    fake_model.queue(Reply(seconds=0.5))

    with pytest.raises(APITimeoutError):
        ask(timeout_seconds=0.1)
    assert len(fake_model.requests) == 1
