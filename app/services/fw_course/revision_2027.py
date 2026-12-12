"""2027 freshwater course revision: explicit mechanisms, limits, and guided reading.

The coach's handbook supplies teaching sequence and assignments. Primary sources
support the science; past papers supply assessment form, never scientific authority.
This is authored teaching material, not a claim of human SME certification.
"""
from __future__ import annotations

import copy
from app.services.fw_course.science_corrections import correct_teaching

REVISION = "freshwater-2027-2026-10-22"
DOC_URL = "/static/media/dynamic-planet-2027-reading"

# chapter, printed handbook pages, weekly practice, source, scientific synthesis
UNITS = {
    "fw-water-budget": (1, "5–8", 1,
        "https://www.usgs.gov/special-topics/water-science-school/science/water-cycle",
        "Choose the boundary before the equation",
        "A lake receives 15,000 m³ and loses 12,000 m³ during one month. Both totals include all boundary-crossing water transfers. What changes, and what remains unknown?",
        ["Storage increases by 3,000 m³: change in storage equals total inflow minus total outflow over the same interval.",
         "Infiltration is entry through the soil surface; recharge is addition to saturated groundwater. Water can infiltrate and later evapotranspire without recharging an aquifer.",
         "A residual is not automatically recharge. If a boundary flux is unmeasured, it may include groundwater exchange and measurement error. V/Q is a representative residence timescale under stated storage and throughput assumptions, not every molecule's age."]),
    "fw-where-water-falls": (2, "9–12", 4,
        "https://www.weather.gov/safety/winter-lake-effect-snow",
        "Annual rainfall alone does not predict runoff",
        "Two basins each receive 650 mm in a year. One receives intense storms on wet soil; the other receives gentle rain during a warm growing season. Must their streamflow totals match?",
        ["No. Rainfall intensity relative to infiltration capacity and antecedent saturation change how water partitions into overland flow, soil storage, and groundwater.",
         "Seasonal evapotranspiration and storage changes can differ even when annual precipitation totals match. Use a water budget rather than rainfall alone.",
         "Orographic ascent favors cooling and condensation; descending leeward air warms. Lake effect requires a heat and moisture contrast and a suitable wind fetch. These mechanisms modify patterns; neither proves that every inland or leeward site is dry."]),
    "fw-drainage-basins": (3, "13–16", 4,
        "https://www.usgs.gov/special-topics/water-science-school/science/watersheds-and-drainage-basins",
        "Separate network topology from water quantity",
        "Four first-order headwaters join. Can you assign the outlet's Strahler order from that count alone?",
        ["No. Two pairs can join into two second-order streams, which then make a third-order outlet.",
         "If the tributaries enter successively, the first equal-order junction produces order 2; later first-order additions leave the outlet at order 2. Shreve magnitude is 4 in either loop-free network.",
         "Stream order describes branching, not measured discharge. Drainage density is total mapped channel length divided by basin area; map resolution and the chosen channel definition affect it. A surface divide need not be a groundwater divide in karst."]),
    "fw-sediment-channel-form": (4, "17–20", 5,
        "https://www.usgs.gov/special-topics/water-science-school/science/sediment-and-suspended-sediment",
        "Entrainment and suspension ask different questions",
        "A cohesive clay bed resists erosion, but a downstream water sample contains abundant suspended clay. Is that contradictory?",
        ["No. Detaching grains from a cohesive bed requires overcoming interparticle forces; tiny grains are not always the easiest to erode.",
         "Once dispersed, fine particles settle slowly and can remain suspended under weaker flow. Erosion and deposition thresholds therefore differ.",
         "Competence concerns the largest particles transportable; capacity concerns the quantity transportable under stated conditions. Turbid water alone does not show high competence. A bedform inference also needs grain size and flow regime, not velocity alone."]),
    "fw-river-landforms": (5, "21–24", 6,
        "https://www.usgs.gov/special-topics/water-science-school/science/sediment-and-suspended-sediment",
        "Use sediment balance to predict adjustment",
        "A dam traps much of a river's sediment. Its releases still have enough shear stress to entrain the downstream sand bed. Predict a possible channel response.",
        ["Sediment export can exceed supply, so the bed can degrade and banks can erode as the reach adjusts.",
         "The prediction depends on competent releases, erodible material, sediment replenishment, and timescale. A dam does not guarantee incision everywhere downstream.",
         "A graded stream maintains a dynamic balance between sediment supply and transport. It can still erode and deposit locally; equilibrium does not mean a motionless bed or a perfectly smooth profile."]),
    "fw-streamflow-floods": (6, "25–28", 6,
        "https://www.usgs.gov/special-topics/water-science-school/science/100-year-flood",
        "Peak flow, volume, and probability are distinct",
        "Two triangular stormflow hydrographs above baseflow have durations of 2 h and 4 h and peaks of 100 m³/s and 50 m³/s, respectively. Compare their volumes.",
        ["The first volume is 0.5 × 7,200 s × 100 m³/s = 360,000 m³. The second is 0.5 × 14,400 s × 50 m³/s = 360,000 m³.",
         "Equal stormflow volume can accompany different peaks and lag times. State the baseflow assumption and integration interval before converting a hydrograph to volume.",
         "A 1% annual-exceedance flood is a probability, not a schedule. The 30-year chance is 1 − 0.99^30 ≈ 26% only under independent years and constant annual probability. Manning's equation assumes an appropriate roughness and energy slope; stage is not discharge."]),
    "fw-groundwater-karst": (7, "29–32", 3,
        "https://pubs.usgs.gov/circ/circ1139/",
        "Use head and connectivity, then state the flow model",
        "Well A has ground elevation 100 m and depth to water 8 m. Well B has ground elevation 110 m and depth to water 22 m. The wells tap the same connected aquifer and lie 200 m apart along flow. K = 12 m/day and flow area = 300 m². Estimate discharge.",
        ["Head is water-level elevation above one datum: A = 100 − 8 = 92 m, B = 110 − 22 = 88 m. Flow goes A to B despite the higher land surface at B.",
         "Gradient magnitude = (92 − 88)/200 = 0.020. Darcy flux = K i = 0.24 m/day and discharge = K i A = 72 m³/day. Pore-water velocity is flux divided by effective porosity, not discharge divided by porosity.",
         "This calculation assumes suitable saturated porous flow and representative K. Karst conduits, fractures, anisotropy, and mixing can defeat a uniform travel-time prediction. Pumping can reduce discharge to a stream or induce leakage from it; the effect may persist after pumping stops."]),
    "fw-lakes-wetlands": (8, "33–37", 7,
        "https://www.epa.gov/wetlands/classification-and-types-wetlands",
        "Classify using water source, vegetation, and evidence",
        "Site A has peat, sedges, and mineral-bearing groundwater inflow. Site B has woody vegetation and seasonal river flooding. A nearby lake has a summer temperature profile but no oxygen or nutrient measurements. Which wetland identifications and lake conclusions are justified?",
        ["Site A is consistent with a fen; Site B is a swamp. A marsh is typically dominated by herbaceous vegetation, often emergent soft-stemmed plants. Bogs depend mainly on precipitation; peat alone does not distinguish bog from fen.",
         "Groundwater influence varies, so a fen need not have one fixed pH. Water level and its seasonal duration describe hydroperiod; vegetation provides a different classification clue.",
         "In lakes, a temperature profile can show stratification but does not measure oxygen. Mixing regime depends on climate, depth, salinity, and wind; two turnovers per year apply to dimictic lakes. Nutrient status cannot be inferred from shoreline shape alone."]),
    "fw-geologic-record": (9, "38–41", 8,
        "https://cmgds.marine.usgs.gov/data/seds/bedforms/animation.html",
        "Separate an observation from a unique history",
        "An outcrop contains inclined cross-beds, an erosional channel-shaped base, rounded gravel, and overlying mud with desiccation cracks. How strong is a river interpretation?",
        ["A river interpretation is reasonably strong but not unique: the channel-shaped erosional base, gravel, migrating bedforms, and later drying together support channel deposition followed by exposure. Cross-bed foreset dip can support paleoflow direction when the bedform interpretation and orientation are secure.",
         "The channel geometry and gravel add support for a fluvial deposit; mud cracks indicate drying of wet sediment. Combine these observations into a history rather than identifying the environment from one structure.",
         "Wind-blown dunes are an alternative explanation for the cross-beds alone. Map lateral bed geometry and look for the bounding channel surface and associated deposits: a channel-confined gravel fill supports a river interpretation over a dune-only interpretation. A fining-upward bed can suggest waning transport; several layers are not automatically separate floods."]),
    "fw-human-impacts": (10, "42–45", 8,
        "https://www.usgs.gov/special-topics/water-science-school/science/contamination-groundwater",
        "Distinguish concentration from transported mass",
        "Before a storm, concentration is 10 mg/L and discharge is 2 m³/s. During the storm, concentration falls to 6 mg/L while discharge rises to 5 m³/s. Does pollutant delivery fall?",
        ["Before the storm: 10 mg/L × 2,000 L/s = 20,000 mg/s = 20 g/s.",
         "During the storm: 6 mg/L × 5,000 L/s = 30,000 mg/s = 30 g/s. Concentration falls 40%, yet instantaneous load rises 50%.",
         "Event mass requires integrating load over time. Two samples do not establish an annual trend or identify a pollution source uniquely. Explain land-use effects through changed pathways, timing, and storage; a flood-control structure can redistribute risk rather than remove it."]),
    "fw-measuring-monitoring": (11, "46–49", 9,
        "https://www.usgs.gov/special-topics/water-science-school/science/how-streamflow-measured",
        "Match the observation to the quantity inferred",
        "A flood reshapes a gauging cross-section, but stage is unchanged. Can discharge be assumed unchanged, and how would you check? Nearby well logs report depth to water. What additional information is needed to infer groundwater flow?",
        ["No. Stage is water-surface height above a gauge datum; discharge is volume per time. Channel geometry, roughness, backwater, and control changes can alter their relationship.",
         "Re-measure velocity and cross-sectional area or check the rating with new discharge observations. Surface-float speed needs an appropriate correction before use as cross-section mean speed.",
         "Convert each well's depth to water into water-level elevation using surveyed measuring-point elevations above a common datum. Compare measurements from a similar time and screens tapping the same hydraulically connected aquifer. Flow is perpendicular to head contours under an isotropic hydraulic-conductivity model; anisotropy can change the direction. A map alone does not establish a unique pathway."]),
}

# New visual scenarios use a different seed from every exam so learning does not
# disclose the data or answers students will meet in the assessment.
VISUALS = {
    "fw-reservoirs-residence-time-budgets": ("budget", "worst"),
    "fw-precipitation-climatic-controls": ("climate", "shadow"),
    "fw-stream-order-networks": ("strahler", "trunk"),
    "fw-longitudinal-profile-base-level": ("longprofile", "steepest"),
    "fw-floods-recurrence-intervals": ("floodfreq", "kth_year"),
    "fw-zones-water-table-aquifers": ("aquifer", "aquifer_type"),
    "fw-karst-dissolution-landforms": ("karst_section", "id_sinkhole"),
    "fw-lake-budgets-stratification": ("lakestrat", "thermo_layer"),
    "fw-wetlands-types-hydrology": ("wetland", "class_y"),
    "fw-sedimentary-structures-flow": ("sedstruct", "dried"),
    "fw-water-pollution-quality-treatment": ("wq_do", "min_station"),
    "fw-topographic-maps-freshwater": ("topo", "gradient"),
}


def reading_block(lesson: dict) -> dict:
    chapter, pages, week, source, *_ = UNITS[lesson["unit_slug"]]
    block = {"type": "reading", "id": f"{lesson['slug']}-reading", "heading": "Read, explain, then apply",
            "body": f"Week {week} · Handbook chapter {chapter}, printed pages {pages}. Read the sections for this lesson's objective; the handbook is the core reading and weekly packets are optional practice. Close the text and explain the mechanism before checking your answers.",
            "resources": [
                {"title": f"Study handbook · chapter {chapter}, pp. {pages}",
                 "url": f"{DOC_URL}/study-handbook.pdf#page={pages.split('–')[0]}", "note": "Core reading"},
                {"title": "Glossary and formulas", "url": f"{DOC_URL}/glossary-formulas.pdf",
                 "note": "Lookup aid: check quantities, units, assumptions, and core versus extension labels"},
                {"title": "Primary scientific reference", "url": source,
                 "note": "Read the relevant topic; explain an observation, its mechanism, and a limitation"}],
            "revision": REVISION}
    if lesson["slug"] == "fw-data-displays-practice":
        block["resources"].append({"title": "Week 10 rehearsal and repair",
                                  "url": f"{DOC_URL}/week-10-rehearsal.pdf",
                                  "note": "Optional practice; corrected to a 50-minute allocation with matching worked solutions"})
    return block


def revise_blocks(lesson: dict, visuals: dict, *, anchor=False) -> list[dict]:
    blocks = copy.deepcopy(lesson["blocks"])
    blocks = [b for b in blocks if b.get("revision") != REVISION and b.get("generated_by") != "fw_visual_transfer_v1"]
    correct_teaching(lesson["slug"], blocks)
    blocks.insert(1, reading_block(lesson))
    # Keep the existing checkpoint IDs and keys so saved results retain their meaning.
    first_check = next(i for i, b in enumerate(blocks) if b["type"] == "checkpoint")
    if anchor:
        _, _, _, url, heading, prompt, steps = UNITS[lesson["unit_slug"]]
        blocks.insert(first_check, {"type": "worked_example", "id": f"{lesson['slug']}-reasoning",
            "heading": heading, "prompt": prompt, "steps": steps,
            "scientific_sources": [url], "revision": REVISION})
    if lesson["slug"] in visuals:
        blocks.insert(len(blocks) - 1, copy.deepcopy(visuals[lesson["slug"]]))
    if lesson["slug"] == "fw-data-displays-practice":
        blocks.insert(len(blocks) - 1, {
            "type": "steps", "id": "fw-full-event-rehearsal", "heading": "A 50-minute rehearsal and repair loop",
            "steps": [
                {"label": "0–3 min: scan and divide", "detail": "Identify shared-figure clusters, point values, and tiebreakers. Agree who starts each cluster and when to request a cross-check."},
                {"label": "3–23 min: secure points", "detail": "Solve quick identifications and familiar calculations. Show the equation, substitutions, and units; leave uncertain items visibly marked."},
                {"label": "23–38 min: interpret evidence", "detail": "Work map and graph clusters and explanations. Quote the relevant measurement and connect it to a process. Check units independently with your partner."},
                {"label": "38–45 min: finish and revisit", "detail": "Return to high-value incomplete responses and tiebreakers. Adjust these example allocations to the actual paper."},
                {"label": "45–50 min: final check", "detail": "Check axes, skipped subparts, signs, units, and the exact quantity requested. The total rehearsal is 50 minutes; follow the current tournament's instructions."},
                {"label": "Afterward: diagnose and transfer", "detail": "Tag each loss as concept, visual evidence, setup, units, or incomplete explanation. Repair the smallest gap, then solve a new version after 24–48 hours. Do not treat memorizing a key as mastery."}],
            "revision": REVISION})
    return blocks
