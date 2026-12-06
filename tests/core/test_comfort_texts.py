"""The one-sentence comfort advice. SYNTHETIC values."""

import importlib.util
import pathlib

_PATH = pathlib.Path(__file__).parents[2] / "custom_components" / "heating_optimizer" / "comfort_texts.py"
_spec = importlib.util.spec_from_file_location("comfort_texts", _PATH)
texts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(texts)


def adv(**kw):
    return {"status": "ready", "days": 92, "advice": 18.0, "reason": "minimum", "room_type": "circulation",
            "cost_per_degree_month": None, "details": {}, **kw}


def test_ready_texts_are_short_and_localised():
    nl = texts.advice_text(adv(cost_per_degree_month=1.4), "de gang", "nl")
    assert nl == ("Na 92 dagen meten: 18 °C geeft in de gang de beste verhouding tussen comfort en stookkosten. "
                  "Elke graad warmer kost ongeveer € 1,40 per maand.")
    en = texts.advice_text(adv(advice=17.5, reason="free"), "the hall", "en")
    assert en.startswith("After 92 days of measuring: 17.5 °C") and "by itself" in en
    assert "stap vanuit de woonkamer" in texts.advice_text(adv(details={"step_rule": True}), "de gang", "nl")


def test_learning_and_insufficient():
    assert texts.advice_text({"status": "learning", "days": 10, "days_needed": 90}, "x", "nl") == (
        "Nog aan het meten: advies over 80 dagen (10 van 90 dagen gemeten)."
    )
    assert "te weinig koude dagen" in texts.advice_text(
        {"status": "insufficient", "days": 95, "reason": "too_few_heating_days"}, "x", "nl"
    )
    assert texts.advice_text(None, "x", "nl") is None
