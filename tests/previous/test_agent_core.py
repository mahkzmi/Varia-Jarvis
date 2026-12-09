import pytest
from jarvis.agent import VariaJarvisAgent, AgentRequest
from jarvis.agent.api import handle_chat_payload


def test_help_persian():
    out = VariaJarvisAgent().respond(AgentRequest("سلام", language="fa"))
    assert out.intent == "help" and "می‌توانم" in out.message


def test_profile_update_and_persistence():
    agent = VariaJarvisAgent()
    payload = {"message": "مشخصات مزرعه", "farm_id": "bam-1", "language": "fa",
               "context": {"profile_updates": {"crop": "date palm", "cultivar": "Mazafati",
               "theta_fc": 0.30, "theta_wp": 0.14, "root_depth_m": 0.8, "depletion_fraction_p": 0.4}}}
    out = handle_chat_payload(agent, payload)
    assert out["status"] == "ok"
    assert out["data"]["farm_profile"]["cultivar"] == "Mazafati"
    second = agent.respond(AgentRequest("وضعیت خاک", farm_id="bam-1", language="fa", context={"depletion_mm": 60}))
    assert second.data["taw_mm"] == pytest.approx(128)


def test_invalid_profile_rejected():
    agent = VariaJarvisAgent()
    out = agent.respond(AgentRequest("مشخصات مزرعه", context={"profile_updates": {"theta_fc": 0.1, "theta_wp": 0.2}}))
    assert out.status == "invalid_input"


def test_etc_requires_kc_and_et0():
    agent = VariaJarvisAgent()
    out = agent.respond(AgentRequest("calculate ETc", context={"et0_mm_day": 5}))
    assert out.status == "needs_input" and "kc (crop coefficient with a documented source)" in out.missing_fields


def test_etc_calculation_deterministic():
    agent = VariaJarvisAgent()
    out = agent.respond(AgentRequest("calculate ETc", context={"et0_mm_day": 5, "kc": 0.9, "kc_source": "trial reference"}))
    assert out.data["etc_mm_day"] == pytest.approx(4.5)
    assert out.data["unit"] == "mm/day"


def test_irrigation_advice_missing_soil_data():
    out = VariaJarvisAgent().respond(AgentRequest("when should I irrigate", context={"depletion_mm": 20}))
    assert out.status == "needs_input"
    assert "theta_fc" in out.missing_fields


def test_irrigation_advice_threshold():
    agent = VariaJarvisAgent()
    agent.respond(AgentRequest("farm profile", farm_id="f1", context={"profile_updates": {
        "theta_fc": 0.30, "theta_wp": 0.15, "root_depth_m": 1.0, "depletion_fraction_p": 0.4}}))
    out = agent.respond(AgentRequest("when should I irrigate", farm_id="f1", context={"depletion_mm": 65}))
    assert out.data["taw_mm"] == pytest.approx(150)
    assert out.data["raw_mm"] == pytest.approx(60)
    assert out.data["irrigate_now"] is True


def test_api_rejects_bad_payload():
    with pytest.raises(ValueError):
        handle_chat_payload(VariaJarvisAgent(), {"message": "  "})


def test_unknown_intent_does_not_make_up_advice():
    out = VariaJarvisAgent().respond(AgentRequest("Will my yield double next month?"))
    assert out.status == "needs_clarification"
    assert "Please be more specific" in out.message
