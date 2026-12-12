"""Versioned wetland wording correction shared by authoring and targeted release."""

import copy


def corrected(block):
    def replace(value):
        if isinstance(value, dict):
            return {k: replace(v) for k, v in value.items() if k != "gate"}
        if isinstance(value, list):
            return [replace(v) for v in value]
        if isinstance(value, str):
            return value.replace(
                "Saturated, with little or no standing water",
                "Rare or brief standing water (fewer than 3 months)",
            ).replace(
                "otherwise saturated, with little or no standing water",
                "otherwise rare or brief standing water (fewer than 3 months)",
            )
        return value

    out = replace(copy.deepcopy(block))
    if "These thresholds define an operational standing-water classification" in out["question"]:
        return out
    out["question"] += (
        " For this exercise, count a month as flooded when its monthly mean level is above zero. These thresholds define an operational standing-water classification; they do not diagnose soil saturation."
    )
    out["explanation"] = (
        "Site Y has fewer than three positive-mean months, so it falls in the exercise-specific rare-or-brief-standing-water category. A negative monthly water level does not alone diagnose saturation throughout the soil profile."
    )
    out["revision"] = "freshwater-coach-2026-11-27"
    return out
