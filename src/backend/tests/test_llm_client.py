import pytest

from core.llm_client import DEFAULT_TEXT_MODEL, UnusableReplyError, generate_text
from tests.fake_openai import (
    ANSWERING_MODEL,
    CUT_OFF_REPLY,
    EMPTY_REPLY,
    FAKE_REPLY,
    FakeModel,
    Reply,
)

# https://developers.openai.com/api/docs/guides/reasoning
RECOMMENDED_ROOM_FOR_REASONING = 25_000


def sent_request(fake_model: FakeModel) -> dict:
    generate_text("Any prompt")
    return fake_model.requests[-1]


def test_default_model_is_requested_when_none_is_set(fake_model: FakeModel):
    assert sent_request(fake_model)["model"] == DEFAULT_TEXT_MODEL


def test_model_setting_replaces_the_default(
    fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("OPENAI_MODEL", "another-model")

    assert sent_request(fake_model)["model"] == "another-model"


@pytest.mark.parametrize("parameter", ["temperature", "max_tokens"])
def test_parameters_reasoning_models_can_reject_are_not_sent(
    fake_model: FakeModel, parameter: str
):
    assert parameter not in sent_request(fake_model)


def test_output_limit_leaves_room_for_reasoning(fake_model: FakeModel):
    limit = sent_request(fake_model)["max_completion_tokens"]

    assert limit >= RECOMMENDED_ROOM_FOR_REASONING


def test_reply_holds_the_text(fake_model: FakeModel):
    assert generate_text("Any prompt").text == FAKE_REPLY


def test_reply_names_the_model_that_answered(fake_model: FakeModel):
    assert generate_text("Any prompt").model == ANSWERING_MODEL


@pytest.mark.parametrize(
    "reply", [EMPTY_REPLY, Reply(content=None), Reply(content=" \n")], ids=["empty", "null", "blank"]
)
def test_empty_reply_is_an_error(fake_model: FakeModel, reply: Reply):
    fake_model.queue(reply)

    with pytest.raises(UnusableReplyError, match="empty reply"):
        generate_text("Any prompt")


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
        generate_text("Any prompt")
