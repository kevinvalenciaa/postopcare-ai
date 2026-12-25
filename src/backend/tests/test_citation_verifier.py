from core.citation_verifier import verify_claim
from tests.fake_openai import FakeModel, Reply


def test_verdict_comes_from_the_model_reply(fake_model: FakeModel):
    fake_model.queue(
        Reply(content='{"verdict": "support", "confidence": 0.9, "rationale": "Same advice."}')
    )

    result = verify_claim("Keep the wound dry.", "Keep the wound dry.", "source-1")

    assert result.verdict == "support"
