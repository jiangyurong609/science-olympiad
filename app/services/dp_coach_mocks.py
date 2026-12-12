"""Complementary freshwater papers; historical oceanography supplies no content or keys."""

from __future__ import annotations
import base64
import copy
import hashlib
import io
import json
import random
from pathlib import Path
from collections import Counter
from app.services import dp_exam_assembler as asm, dp_exam_profile as profile, dp_figures
from app.services.dp_written_responses import PRIMARY_SOURCES

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "data/review/dp-coach-2027/tests.json"
INSTRUCTIONS = "50-minute Earth's Fresh Waters written practice for up to two students. Two Class II calculators and one binder of any size are permitted. This online paper permits navigation; it does not enforce a physical station rotation. Shared figures, units and assumptions are part of the questions. Numeric fields use answer-only scoring; written explanations receive rubric-based partial credit. Timing is an estimate pending a student-pair pilot."
# Each case has a prompt and two independently creditable, scientifically grounded elements.
CASES = {
    "hydrologic_cycle": [
        (
            "A catchment water budget leaves a positive residual after measured outputs are subtracted from inputs. Give two possible explanations without assuming the measurements are perfect.",
            "Storage may have increased.",
            "An unmeasured flux or measurement error can also cause a residual.",
        ),
        (
            "Why is reservoir volume divided by annual outflow a turnover timescale rather than the exact age of every water molecule?",
            "It compares bulk storage with the rate of exchange.",
            "Mixing, short-circuit flow and spatially variable residence times produce a distribution of water ages.",
        ),
        (
            "Explain why a water-budget study of the critical zone must consider both vegetation and weathered rock.",
            "Vegetation intercepts water and returns water to the atmosphere through evapotranspiration.",
            "Weathered rock and soil store and transmit water, connecting infiltration, groundwater and runoff.",
        ),
    ],
    "climatic_controls": [
        (
            "Two storms deliver the same rainfall depth. Why can a short intense storm produce more infiltration-excess runoff than a long gentle storm on the same initially unsaturated soil?",
            "The intense rainfall can exceed infiltration capacity.",
            "Water then accumulates at the surface and runs off; equal total depth does not ensure equal runoff.",
        ),
        (
            "A closed arid basin contains fine lake deposits and evaporite minerals. Explain a hydrologic sequence that can produce this association.",
            "Episodic inflow or rainfall creates a shallow lake that deposits fine sediment.",
            "Evaporation exceeds replenishment and concentrates dissolved ions, allowing evaporites to precipitate.",
        ),
        (
            "A snowy mountain basin has a warm dry summer. Explain why river flow can remain substantial after summer rainfall declines.",
            "Winter precipitation can be stored as snow.",
            "Delayed snowmelt releases stored water and can sustain streamflow; the response depends on remaining storage and temperature.",
        ),
    ],
    "drainage_networks": [
        (
            "Explain why a surface drainage divide need not coincide with the groundwater divide in a karst basin.",
            "Surface divides follow topography.",
            "Subsurface conduits and hydraulic-head gradients can carry groundwater across the surface divide.",
        ),
        (
            "In the Strahler system, explain what happens when a third-order tributary joins a fourth-order stream.",
            "The downstream reach remains fourth order.",
            "Order increases only where two streams of equal highest order join.",
        ),
        (
            "Why can the mapped drainage density of one basin change when finer map detail is used?",
            "Finer mapping may include small channels omitted at coarse resolution.",
            "The mapped total channel length per basin area therefore changes even without physical basin change.",
        ),
    ],
    "rivers_streams": [
        (
            "Distinguish an anastomosing river from a typical braided river using channel stability and the material separating channels.",
            "Anastomosing channels are relatively stable and separated by persistent floodplain islands.",
            "Braided channels commonly shift around mobile sediment bars.",
        ),
        (
            "A dam traps sediment while releases remain capable of moving the downstream bed. Explain a possible downstream bed response and its cause.",
            "The channel may incise or degrade.",
            "Transport capacity can exceed replenished sediment supply, causing net removal of bed material.",
        ),
        (
            "Why can a river deposit sediment even while water continues to flow?",
            "A decrease in transport capacity or settling of particles can promote deposition.",
            "Deposition occurs where local sediment supply exceeds the amount that flow can continue transporting.",
        ),
        (
            "A river begins cutting into its valley after a fall in base level. Explain the connection and one reason the response varies along the river.",
            "Lower base level can increase available relief or channel gradient and promote incision.",
            "Bedrock resistance, sediment supply, discharge or upstream propagation of a knickpoint can vary along the profile.",
        ),
    ],
    "floods_hydrographs": [
        (
            "Explain why a 1-percent annual-exceedance flood can occur in consecutive years.",
            "The designation describes annual probability, not a required waiting period.",
            "One occurrence does not prevent another the following year; under the usual independent stationary model each year retains the same annual probability.",
        ),
        (
            "A flood-frequency estimate was fitted before major urban growth. Give two reasons to reassess its use for current planning.",
            "Urbanization can change runoff generation, drainage and flood peaks.",
            "A historic stationary model may no longer describe current conditions; record length and uncertainty also matter.",
        ),
        (
            "Compare a storm hydrograph peak with baseflow: state what each represents.",
            "The peak is the highest discharge during the specified storm response.",
            "Baseflow is the sustained contribution, often largely from groundwater, underlying the event response.",
        ),
    ],
    "groundwater": [
        (
            "Two connected wells at different elevations have equal water pressure at their measurement points. Does equal pressure alone prove no groundwater flow? Explain.",
            "No: groundwater movement depends on hydraulic-head differences, including elevation head.",
            "Equal pressure at different elevations can still correspond to different total hydraulic heads.",
        ),
        (
            "Explain how clay can have high porosity but low hydraulic conductivity.",
            "Numerous small pores can provide substantial total pore volume.",
            "Small pore throats, tortuous paths and restricted connectivity impede water movement.",
        ),
        (
            "A well penetrates a confined aquifer. Explain why it is not necessarily a flowing artesian well.",
            "Confinement can produce a water level above the top of the aquifer.",
            "Flow at the surface requires the potentiometric head to rise above the local ground or well outlet elevation.",
        ),
        (
            "Pumping stops after long-term aquifer compaction. Why might water levels recover while some land subsidence remains?",
            "Reduced pumping can allow hydraulic heads to rise.",
            "Inelastic compaction can permanently reduce pore space, so deformation need not reverse with head recovery.",
        ),
    ],
    "karst": [
        (
            "A dye injected into a sinkhole appears quickly at a spring beyond a surface drainage divide. What two conclusions are supported?",
            "The test demonstrates a hydraulic connection under the observed conditions.",
            "Groundwater can cross the surface divide; the arrival alone does not establish every possible pathway or all-season travel times.",
        ),
        (
            "Explain why a spill entering a sinking stream can reach a karst spring faster than an equal spill infiltrating through thick uniform soil.",
            "The sinking stream can directly enter connected fractures or conduits.",
            "Rapid preferential flow can bypass much soil filtration and shorten travel time and can reduce contaminant attenuation.",
        ),
        (
            "A dry cave passage lies above the present water table. Why does this not prove the passage was always dry?",
            "Past groundwater levels or drainage base levels may have been higher.",
            "A passage formed or occupied by water can become drained after incision or water-table lowering.",
        ),
    ],
    "lakes": [
        (
            "A temperate freshwater lake cools toward 4 degrees C in autumn. Explain how cooling and wind can permit turnover without claiming every lake mixes completely.",
            "Cooling reduces the density contrast between surface and deeper water.",
            "Wind can then mix the weakened stratification; depth, salinity and local conditions can prevent complete mixing.",
        ),
        (
            "Explain why an ice-covered freshwater lake can have colder water near the surface than at depth.",
            "Freshwater is densest near 4 degrees C under ordinary lake conditions.",
            "Water cooled below that temperature remains less dense above deeper water, producing inverse thermal stratification.",
        ),
        (
            "A crescent-shaped lake occupies an abandoned river bend. Identify its likely origin and the evidence supporting that interpretation.",
            "It is likely an oxbow lake formed by meander cutoff.",
            "Its curved shape and position beside a former meandering channel support a fluvial origin.",
        ),
    ],
    "wetlands": [
        (
            "A peatland receives mineral-bearing groundwater. Explain why a fen is a better first hypothesis than a strictly rain-fed bog, and name one observation that could test it.",
            "Fens are minerotrophic: groundwater or surface water supplies dissolved minerals in addition to rain.",
            "Water-level gradients, inflow observations or water chemistry could test the proposed groundwater connection.",
        ),
        (
            "Two wetlands have similar water depths, but one is dominated by trees and the other by emergent grasses. Explain their likely classes and why water depth alone is insufficient.",
            "Woody vegetation supports a swamp interpretation; herbaceous emergent vegetation supports a marsh interpretation.",
            "Wetland classification also depends on vegetation and hydrology rather than a unique water-depth threshold.",
        ),
        (
            "Why can draining a wetland change downstream stormflow as well as conditions within the wetland?",
            "Drainage can lower the wetland water table, shorten its hydroperiod or reduce soil moisture and storage, changing hydraulic connections and routing.",
            "Reduced retention or faster drainage can alter downstream timing and peaks, with the direction depending on the system and antecedent conditions.",
        ),
    ],
    "paleohydrology": [
        (
            "Polygonal shrinkage features occur on an ancient fine-grained lake-margin surface. State one environmental inference supported by these features, and explain one broader climatic or temporal conclusion that these features alone cannot uniquely establish.",
            "The sediment surface likely dried and shrank after wet conditions.",
            "Such features alone do not uniquely prove an arid regional climate, a particular drought or exposure duration, or an exact depositional age; other scientifically valid limitations are also acceptable.",
        ),
        (
            "A river deposit fines upward from gravel to sand to silt. Explain one compatible flow history and one limitation of the interpretation.",
            "Waning transport energy or competence can allow progressively finer particles to settle.",
            "Grading alone does not uniquely establish flood magnitude, event duration or the only depositional process.",
        ),
        (
            "Cross-bed foresets dip east in an undeformed deposit independently identified as fluvial. Give a likely paleoflow direction and a condition needed for this inference.",
            "Migration of the relevant dunes or bars generally indicates eastward paleoflow.",
            "The bed geometry and depositional context must support the interpretation; structural tilting or ambiguous viewing orientation must be considered.",
        ),
    ],
    "water_quality": [
        (
            "After a storm, a stream has lower nitrate concentration but greater discharge. Can its nitrate mass flux still increase? Explain.",
            "Yes: mass flux is concentration multiplied by discharge, with consistent units.",
            "A discharge increase can more than offset a concentration decrease; concentration alone does not determine load.",
        ),
        (
            "A groundwater observation well shows increased electrical conductance. Explain why road salt is one hypothesis rather than a proven cause and name a useful follow-up.",
            "Conductance reflects dissolved ions from multiple possible sources.",
            "Measure ions such as chloride and sodium, compare background wells, or inspect spatial and seasonal patterns to test the road-salt hypothesis.",
        ),
        (
            "A nutrient-rich lake develops low deep-water dissolved oxygen after a bloom. Explain a causal pathway without assuming all oxygen loss has one cause.",
            "Added nutrients can support increased biomass production.",
            "Decomposition and respiration consume oxygen, and restricted mixing can limit its replenishment; temperature and other processes also matter.",
        ),
    ],
    "measurement_maps": [
        (
            "Three wells report depth to water below ground. Explain what additional information is needed before drawing water-table contours.",
            "The ground or measuring-point elevations must be surveyed relative to a common vertical datum.",
            "Convert depths into water-level elevations; verify comparable aquifer conditions and measurement times.",
        ),
        (
            "A flood changes the shape of a gauging cross-section. Why should a previously fitted stage-discharge relation be checked again?",
            "Stage is water-surface height, while discharge depends on channel geometry and flow conditions.",
            "Changed geometry or controls can shift the rating relation, so equal stage need not imply the old discharge.",
        ),
        (
            "A tracer test detects a small concentration increase downstream. Give two quality-control steps before concluding that the injected tracer arrived.",
            "Compare with pre-injection background and a suitable control or blank.",
            "Check sampling times, instrument calibration and the expected tracer signal or travel sequence to exclude contamination or unrelated variation.",
        ),
    ],
}


CASES["rivers_streams"] += [
    (
        "A floodplain is disconnected from a river by a levee. Explain one possible local benefit and one possible downstream hydrologic consequence.",
        "The levee can reduce inundation behind it for flows within its design limits.",
        "Reduced floodplain storage or confinement can increase or accelerate downstream flood stages; the response depends on the reach and flood.",
    ),
    (
        "Why can equal water discharge transport different amounts of sediment in two rivers?",
        "Sediment supply, grain sizes and channel hydraulics can differ.",
        "Discharge alone does not uniquely specify transport capacity or the actual load carried.",
    ),
]
CASES["groundwater"] += [
    (
        "A river loses water through its bed into an unconfined aquifer. Describe the relevant hydraulic relationship and explain why a river can gain water farther downstream.",
        "In a hydraulically connected losing reach, river stage exceeds adjacent groundwater head.",
        "Head relations can change along the channel as groundwater levels, stream stage or geology vary, permitting a gaining reach elsewhere.",
    )
]
CASES["water_quality"] += [
    (
        "Why does a downstream pollutant concentration decrease not by itself prove that pollutant mass was destroyed?",
        "Dilution or mixing can reduce concentration without destroying mass.",
        "Changes in discharge, storage or transfers must be considered in a mass balance to determine removal or transformation.",
    ),
    (
        "Compare a pipe outfall with fertilizer washed from many fields during rainfall as pollution sources.",
        "A discrete identifiable pipe discharge is a point source.",
        "Runoff entering from a distributed land area is a nonpoint source.",
    ),
]
CASES["climatic_controls"] += [
    (
        "Why can two basins with the same annual precipitation have different perennial-stream behavior?",
        "Evapotranspiration, seasonal input timing, geology or groundwater storage can differ.",
        "Those differences change the amount and timing of water available to sustain streamflow between storms.",
    )
]
CASES["drainage_networks"] += [
    (
        "Parallel ridges separate long valleys; short side streams meet the valley streams near right angles. Identify the likely drainage pattern and its geologic control.",
        "A trellis pattern is likely.",
        "Alternating resistant and less resistant rock bands or parallel structures guide the main valleys and tributaries.",
    )
]


def replace_cases(test, used):
    for item in test["items"]:
        if item["kind"] != "concept":
            continue
        topic = item["topic"]
        bank = CASES[topic]
        idx = used[topic]
        used[topic] += 1
        prompt, a, b = bank[idx]
        # All old concept MC items become purpose-built two-part reasoning cases.
        item.update(
            stem=prompt,
            question_type="short_answer",
            choices=[],
            correct_index=None,
            answer=a + " " + b,
            accepted=[a + " " + b],
            rubric=f"{item['points']:g} points total: {item['points'] / 2:g} for each of the two elements, independently. Accept scientifically equivalent wording. Element 1: {a} Element 2: {b}",
            key_value=f"coach-{topic}-{idx}",
            key_text=a + " " + b,
            error_values=[],
            ask=f"coach-{topic}-{idx}",
            explanation=a + " " + b,
            response_format="written_explanation",
            science_source=PRIMARY_SOURCES[topic],
            spec={"coach_case": idx, "source": PRIMARY_SOURCES[topic]},
        )


def add_load_pair(test, variant):
    if variant == 1:
        return
    sc = next(s for s in test["scenarios"] if s["kind"] == "wq_do")
    d = {
        "labels": ["A", "B"],
        "discharge_m3_s": [2, 6] if variant == 0 else [8, 3],
        "nitrate_mg_l": [8, 4] if variant == 0 else [4, 7],
    }
    sc.update(kind="load_pair", data=d, figure_file=asm.figure_name("load_pair", d))
    loads = [q * c for q, c in zip(d["discharge_m3_s"], d["nitrate_mg_l"])]
    target = d["labels"][loads.index(max(loads))]
    for it in test["items"]:
        if it["scenario"] != sc["scenario"]:
            continue
        it.update(kind="load_pair", science_source="https://pubs.usgs.gov/fs/FS-130-01/index2.html")
        if it["question_type"] == "single_choice":
            choices = [
                "grams per second",
                "milligrams per liter",
                "cubic meters per second",
                "grams per liter",
            ]
            random.Random(test["seed"]).shuffle(choices)
            it.update(
                ask="higher_load",
                stem="Use the paired measurements in the figure. Which unit expresses mass flux after correctly converting concentration times discharge?",
                choices=choices,
                correct_index=choices.index("grams per second"),
                answer="grams per second",
                key_text="grams per second",
                key_value="g/s",
                error_values=[],
                rubric="Full credit for the correct mass-per-time unit after conversion.",
            )
        elif it["question_type"] == "numeric":
            value = loads[1]
            it.update(
                ask="load_b",
                stem="Use the paired measurements in the figure. Calculate the instantaneous nitrate mass flux for catchment B in grams per second. Use flux = concentration x discharge, with 1000 liters per cubic meter and 1000 milligrams per gram. Enter the number only.",
                answer=value,
                key_text=str(value),
                key_value=value,
                tolerance=0.01,
                decimals=0,
                error_values=[],
                rubric="Answer-only numeric scoring; correct mass flux in grams per second.",
            )
        else:
            answer = f"A transports {loads[0]} g/s and B transports {loads[1]} g/s. Catchment {target} has the greater mass flux. Lower concentration alone does not establish a smaller mass flux because discharge also matters."
            it.update(
                ask="explain_flux",
                stem="A student claims that lower nitrate concentration always means smaller nitrate mass flux. Evaluate the claim using the figure: calculate both mass fluxes in grams per second, identify the catchment with greater flux, and explain the role of discharge.",
                answer=answer,
                accepted=[answer],
                key_text=answer,
                key_value=target,
                rubric="3 points: 1 for both correct mass fluxes with units; 1 for the correct catchment comparison; 1 for explaining that concentration and discharge jointly determine mass flux. Accept equivalent reasoning and correct unit conversions.",
                explanation=answer,
                explain=True,
                grading_context={"figure_kind": "load_pair", "data": d, "method_key": answer},
            )
        it["explanation"] = (
            f"Mass flux equals C x Q after unit conversion: A={loads[0]} g/s; B={loads[1]} g/s."
        )


def render_load(data, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 3.4), layout="constrained")
    ax.axis("off")
    table = ax.table(
        cellText=[
            [s, str(q), str(c)]
            for s, q, c in zip(data["labels"], data["discharge_m3_s"], data["nitrate_mg_l"])
        ],
        colLabels=["Catchment", "Discharge (m^3/s)", "Nitrate concentration (mg/L)"],
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(12)
    table.scale(1, 2.2)
    ax.set_title(
        "Simultaneous paired measurements in two separate freshwater catchments", fontsize=12
    )
    ax.text(
        0.5,
        0.06,
        "Assume each measurement represents a well-mixed stream cross-section.",
        ha="center",
        transform=ax.transAxes,
        fontsize=10,
    )
    fig.savefig(path, dpi=150)
    plt.close(fig)


def render_network_clarity(d, path):
    import matplotlib.pyplot as plt

    parent = {int(k): v for k, v in d["parent"].items()}
    x = {int(k): v for k, v in d["x"].items()}
    y = {int(k): v for k, v in d["depth"].items()}
    fig, ax = plt.subplots(figsize=(8, 5.6), layout="constrained")
    for n, p in parent.items():
        if p is None:
            ax.annotate(
                "",
                (x[n], y[n] - 1.1),
                (x[n], y[n]),
                arrowprops={"arrowstyle": "->", "color": "#2475a5", "lw": 2},
            )
            ax.text(x[n], y[n] - 1.3, "Outlet", ha="center")
        else:
            ax.annotate(
                "",
                (x[p], y[p]),
                (x[n], y[n]),
                arrowprops={"arrowstyle": "->", "color": "#2475a5", "lw": 1.7},
            )
    for letter, n in d["labels"].items():
        p = parent[n]
        ax.text(
            (x[n] + x[p]) / 2,
            (y[n] + y[p]) / 2,
            letter,
            ha="center",
            va="center",
            bbox={"facecolor": "white", "edgecolor": "#bd7b34", "boxstyle": "circle"},
        )
    ax.set_xlim(min(x.values()) - 0.5, max(x.values()) + 0.5)
    ax.set_ylim(-1.8, max(y.values()) + 0.5)
    ax.axis("off")
    ax.set_title(
        "Stream network: arrows point downstream; upstream terminal endpoints are sources",
        fontsize=11,
    )
    fig.savefig(path, dpi=150)
    plt.close(fig)


def render_aquifer_clarity(d, path):
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(9, 6.7), layout="constrained")
    gs = fig.add_gridspec(2, 1, height_ratios=[4, 1.3])
    ax = fig.add_subplot(gs[0])
    tx = fig.add_subplot(gs[1])
    tx.axis("off")
    land = [(0, 200), (500, 190), (1000, 168), (1500, 150), (2000, 128), (2500, 108), (3000, 104)]
    xs = list(range(0, 3001, 50))
    ly = [dp_figures._interp(land, x) for x in xs]
    ax.fill_between(xs, 95, ly, color="#e4d5af", label="Upper sand/gravel")
    ax.fill_between(xs, 80, 95, color="#b4aa94", label="Clay confining layer")
    ax.fill_between(xs, 55, 80, color="#f0e5bf", label="Lower sand/gravel")
    ax.fill_between(xs, 40, 55, color="#999999")
    ax.plot(xs, ly, color="#222222")
    wt = [(0, 182), (500, 176), (1000, 160), (1500, 138), (2000, 118), (2500, 104), (3000, 100)]
    ax.plot(
        xs, [dp_figures._interp(wt, x) for x in xs], color="#2475a5", label="Unconfined water table"
    )
    conf = [w for w in d["wells"] if w["role"] != "unconfined"]
    w0, w1 = conf
    slope = (w1["level"] - w0["level"]) / (w1["x"] - w0["x"])
    ax.plot(
        [0, 3000],
        [w0["level"] + slope * (x - w0["x"]) for x in [0, 3000]],
        "--",
        color="#c7782f",
        label="Confined potentiometric surface",
    )
    for w in d["wells"]:
        screen = (100, 120) if w["role"] == "unconfined" else (58, 78)
        ax.plot(
            [w["x"]] * 2, [screen[0], max(w["level"], w["ground"]) + 3], color="#222222", lw=1.2
        )
        ax.plot([w["x"]] * 2, screen, color="#222222", lw=5)
        ax.plot([w["x"]] * 2, [screen[1], w["level"]], color="#3c96d2", lw=3)
        ax.annotate(w["name"], (w["x"], max(w["level"], w["ground"]) + 4), ha="center", fontsize=10)
    ax.set(
        xlim=(0, 3000),
        ylim=(40, 225),
        xlabel="Distance (m); vertical scale exaggerated",
        ylabel="Elevation above common datum (m)",
    )
    ax.set_title(
        "Separate aquifers: black bars mark well screens; blue columns show water in wells",
        fontsize=10,
    )
    ax.legend(loc="upper right", fontsize=7, framealpha=0.94)
    tab = tx.table(
        cellText=[
            [w["name"], w["ground"], w["level"]]
            for w in sorted(d["wells"], key=lambda w: w["name"])
        ],
        colLabels=["Well", "Ground elevation (m)", "Water-level elevation (m)"],
        loc="center",
        cellLoc="center",
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(10)
    tab.scale(1, 1.7)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def render_paleoflood_clarity(d, path):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    fig, ax = plt.subplots(figsize=(7, 7.5), layout="constrained")
    y = 0
    for n, t in enumerate(d["thickness_cm"], 1):
        ax.add_patch(Rectangle((0, -y - t), 1, t, facecolor="#e4d5af", edgecolor="#665330"))
        ax.text(1.1, -y - t / 2, f"Bed {n}: {t} cm", va="center", fontsize=10)
        y += t
        if n < len(d["thickness_cm"]):
            ax.add_patch(Rectangle((0, -y - 8), 1, 8, facecolor="#49382b"))
            y += 8
    ax.text(
        -0.1, 0, f"Top charcoal: {d['age_top_bp']} years BP", ha="right", va="bottom", fontsize=9
    )
    ax.text(
        -0.1, -y, f"Basal charcoal: {d['age_base_bp']} years BP", ha="right", va="top", fontsize=9
    )
    ax.set(xlim=(-1.4, 2.3), ylim=(-y - 20, 20))
    ax.axis("off")
    ax.set_title(
        "River-terrace trench: labeled sand thicknesses; dark layers are soils", fontsize=10
    )
    fig.savefig(path, dpi=150)
    plt.close(fig)


def clarify_test(test):
    for sc in test["scenarios"]:
        sc["data"].pop("shown", None)  # generation-time leak detection only, not grading data
        if sc["kind"] in {"aquifer", "strahler", "paleoflood"}:
            if sc["kind"] == "aquifer":
                for w in sc["data"]["wells"]:
                    if w["role"] == "confined_dry":
                        w["role"] = "confined_nonflowing"
            sc["figure_file"] = asm.figure_name(
                sc["kind"], {"data": sc["data"], "render_revision": "clarity-v2"}
            )
    scene = {s["scenario"]: s for s in test["scenarios"]}
    for i in test["items"]:
        stem = i["stem"]
        stem = stem.replace(
            "How many times more precipitation does the wettest station receive than the driest station?",
            "What is the ratio of the wettest station precipitation to the driest station precipitation?",
        )
        stem = stem.replace(
            "What is the hydraulic gradient between them?",
            "What is the magnitude of the hydraulic gradient between them?",
        )
        stem = stem.replace(
            "What is the temperature gradient in the July thermocline?",
            "What is the magnitude of the temperature gradient in the July thermocline?",
        )
        stem = stem.replace(
            " (give the size of the change, whether the lake rose or fell)",
            " (give only the magnitude, without a rise/fall direction)",
        )
        stem = stem.replace("lake level change this year", "lake level change this year")
        stem = stem.replace(
            "by how many mm did the lake level change this year",
            "what was the magnitude of the lake-level change this year in mm",
        )
        if i["kind"] == "calc" and i["spec"]["template"] == "lake_budget":
            stem += " Treat the lake surface area as constant."
        stem = stem.replace("a closed watershed", "a watershed").replace(
            "whether a gain or a loss", "without a gain/loss sign"
        )
        if i["kind"] == "budget":
            stem += " Assume the listed inputs and outputs are the only external fluxes and groundwater exchange is negligible."
        if i["kind"] == "calc" and i["spec"]["template"] == "manning":
            stem += " Assume steady uniform flow, so the energy slope equals the bed slope."
            i["section"] += "; open-channel flow (3.f.iii)"
        if i["kind"] == "crossrose":
            stem = stem.replace("average direction", "circular (unit-vector mean) direction")
        if i["kind"] == "strahler":
            stem = stem.replace(
                "sources at the top", "upstream terminal endpoints as sources"
            ).replace("sources are at the top", "upstream terminal endpoints are sources")
            stem += " Arrows point downstream toward the labeled outlet. Every other terminal upstream endpoint is a source."
        if i["kind"] == "wetland":
            stem += " For this exercise, count a month as flooded when its monthly mean water level is above zero; this is an operational classification, not a soil-saturation diagnosis."
            if i["ask"] == "explain_hydroperiod":
                i["rubric"] = (
                    "3 points: 1.5 for the correct operational class and 1.5 for the correct count of positive-mean months. Equivalent wording accepted. "
                    + i["answer"]
                )
            old = "Saturated, with little or no standing water"
            new = "Rare or brief standing water (fewer than 3 months)"
            stem = stem.replace(
                "otherwise saturated, with little or no standing water",
                "otherwise rare or brief standing water (fewer than 3 months), under this exercise's operational definition",
            )
            i["choices"] = [c.replace(old, new) for c in i["choices"]]
            for k in ["answer", "key_text", "key_value", "rubric", "explanation"]:
                if isinstance(i.get(k), str):
                    i[k] = (
                        i[k]
                        .replace(old, new)
                        .replace("saturated, with little or no standing water", new)
                    )
            i["accepted"] = [a.replace(old, new) for a in i["accepted"]]
        if i["question_type"] == "numeric":
            integer_count = (
                (i["kind"] == "wetland" and i["ask"] == "months_flooded")
                or (i["kind"] == "strahler" and "first" in i["ask"])
                or (i["kind"] == "crossrose" and i["ask"] != "mean_dir")
                or (i["kind"] == "paleoflood" and i["ask"] == "count")
            )
            i["tolerance"] = (
                1e-9 if integer_count else max(1e-9, 0.5 * 10 ** (-i["decimals"]) - 1e-9)
            )
        if i["kind"] == "hydro_compare" and i.get("explain"):
            stem += " Define lag time as the interval from the hour of maximum rainfall intensity to the hour of peak discharge."
        for field in ["rubric", "explanation"]:
            if isinstance(i.get(field), str):
                i[field] = i[field].replace("..", ".")
        if i["kind"] == "wq_do" and i["ask"] == "violations":
            n = len(i["key_value"])
            each = i["points"] / n
            i["rubric"] = (
                f"{i['points']:g} points maximum. Award {each:g} points for each correct station and subtract {each:g} for each incorrect station, with score bounded between zero and the maximum. Full credit requires all and only the correct stations: {', '.join(i['key_value'])}."
            )
        if i["kind"] == "potentio":
            i["science_source"] = "https://pubs.usgs.gov/circ/circ1139/"
            if i["ask"] == "flow_dir":
                stem += " Use the nearest of these eight compass directions: north, northeast, east, southeast, south, southwest, west, northwest."
        if i["kind"] == "karst_section":
            i["rubric"] = (
                "Full credit for the correct feature identification from the diagram and supplied observations; select the keyed choice."
            )

            def barrier(text):
                return (
                    "A relatively low-permeability unit that redirects groundwater and can promote discharge where hydraulic gradients and outcrop geometry permit"
                    if "shale" in str(text).lower()
                    else text
                )

            i["choices"] = [barrier(c) for c in i["choices"]]
            if i["ask"] == "id_shale":
                sc = scene[i["scenario"]]
                letter = sc["data"]["letter_of"]["shale"]
                stem = f"Use the limestone-landscape cross-section. Tests show the unit marked {letter} transmits water much less readily than the overlying fractured limestone. Which statement describes the hydrologic role of this unit?"
                i["answer"] = barrier(i["answer"])
                i["key_text"] = barrier(i["key_text"])
                i["rubric"] = (
                    "Full credit for the relatively low-permeability unit and its conditional role in redirecting flow; no lithologic identification is required."
                )
                i["explanation"] = (
                    "The supplied permeability contrast supports a flow-barrier role, not a unique rock name. Discharge requires suitable head gradients and geometry."
                )
        if i["kind"] == "potentio" and i["ask"] == "darcy":
            k = scene[i["scenario"]]["data"]["K_m_per_day"]
            flux = i["key_value"]
            gradient = flux / k
            i["explanation"] = (
                f"Use the unrounded directional gradient {gradient:.12g} m/m: {k} x {gradient:.12g} = {flux:.12g} m/day, rounded to {i['answer']:.2f}. This is the along-line flux component, not the total vector magnitude."
            )
            stem += " Keep unrounded intermediate measurements; round only the final flux."
        if i.get("grading_context") and i["scenario"]:
            i["grading_context"]["data"] = scene[i["scenario"]]["data"]
        i["stem"] = stem


def attach(test):
    directory = SPEC_PATH.parent / "assets"
    directory.mkdir(parents=True, exist_ok=True)
    for sc in test["scenarios"]:
        path = directory / sc["figure_file"]
        if not path.exists():
            if sc["kind"] == "load_pair":
                render_load(sc["data"], path)
            elif sc["kind"] == "strahler":
                render_network_clarity(sc["data"], path)
            elif sc["kind"] == "aquifer":
                render_aquifer_clarity(sc["data"], path)
            elif sc["kind"] == "paleoflood":
                render_paleoflood_clarity(sc["data"], path)
            else:
                dp_figures.render(sc["kind"], sc["data"], path)
        raw = path.read_bytes()
        from PIL import Image

        with Image.open(io.BytesIO(raw)) as im:
            w, h = im.size
        digest = hashlib.sha256(raw).hexdigest()
        asset = {
            "kind": "figure",
            "url": "data:image/png;base64," + base64.b64encode(raw).decode(),
            "alt": f"Figure {sc['figure_no']}",
            "attribution": "Original synthetic freshwater scenario: Fieldstone Study Lab",
            "license": "CC0",
            "content_type": "image/png",
            "sha256": digest,
            "width": w,
            "height": h,
        }
        sc["figure"] = {
            "file": path.name,
            "sha256": digest,
            "width": w,
            "height": h,
            "kind": sc["kind"],
        }
        for i in test["items"]:
            if i["scenario"] == sc["scenario"]:
                i["assets"] = [copy.deepcopy(asset)]
    for i in test["items"]:
        i.setdefault("assets", [])


def generate_suite():
    tests = []
    taken = set()
    used_cases = Counter()
    for v, base in enumerate(asm.TEST_PLANS):
        plan = copy.deepcopy(base)
        num = v + 4
        plan.update(
            test_id=f"dp-2027-freshwater-mock-{num}",
            seed=2027112740 + v,
            title=f"Dynamic Planet B 2027: Freshwater Mock {num} - "
            + [
                "Watersheds and Field Evidence",
                "Groundwater and Seasonal Systems",
                "Floods and Environmental Decisions",
            ][v],
        )
        test = asm.assemble_test(plan, taken)
        replace_cases(test, used_cases)
        # Retain a measured mix of written and choice tasks: selected figures already
        # carry fair four-option choices, so use those original choices where available.
        deficit = 12 - sum(i["question_type"] == "single_choice" for i in test["items"])
        if deficit > 0:
            # No synthetic choices: restore an original concept MC from the base test
            # only if necessary. At most two per paper; all remaining cases are new.
            original = asm.assemble_test(plan, set())
            for old, new in zip(original["items"], test["items"]):
                if (
                    deficit > 0
                    and old["kind"] == "concept"
                    and old["question_type"] == "single_choice"
                ):
                    new.clear()
                    new.update(old)
                    deficit -= 1
        add_load_pair(test, v)
        clarify_test(test)
        attach(test)
        for i in test["items"]:
            i["science_source"] = i.get("science_source", PRIMARY_SOURCES[i["topic"]])
            i["estimated_seconds"] = {"single_choice": 25, "numeric": 50, "short_answer": 55}[
                i["question_type"]
            ]
        test["instructions"] = INSTRUCTIONS
        test["items"][0]["section"] = INSTRUCTIONS + " " + test["items"][0]["section"]
        test["timing_target"] = {
            "estimated_work_seconds": sum(i["estimated_seconds"] for i in test["items"]),
            "student_calibrated": False,
        }
        test["timing_target"]["review_buffer_seconds"] = (
            3000 - test["timing_target"]["estimated_work_seconds"]
        )
        test["profile"] = profile.summarize(test["items"])
        test["profile_violations"] = profile.check_profile(test["profile"])
        if test["profile_violations"]:
            raise ValueError(test["profile_violations"])
        tests.append(test)
    original = json.loads((ROOT / "data/review/dp-generated-hydrology/tests.json").read_text())
    for n, source in enumerate(original["tests"], 1):
        test = copy.deepcopy(source)
        test["test_id"] = f"dp-2027-freshwater-revised-{n}"
        test["title"] = (
            f"Dynamic Planet B 2027: Original Practice Test {n} - Revised Freshwater Edition"
        )
        test["replaces_exam_id"] = 453 + n
        clarify_test(test)
        attach(test)
        for i in test["items"]:
            i["science_source"] = i.get("science_source", PRIMARY_SOURCES[i["topic"]])
            i["estimated_seconds"] = {"single_choice": 25, "numeric": 50, "short_answer": 55}[
                i["question_type"]
            ]
        test["instructions"] = INSTRUCTIONS
        test["items"][0]["section"] = INSTRUCTIONS + " " + test["items"][0]["section"]
        work = sum(i["estimated_seconds"] for i in test["items"])
        test["timing_target"] = {
            "estimated_work_seconds": work,
            "review_buffer_seconds": 3000 - work,
            "student_calibrated": False,
        }
        test["profile"] = profile.summarize(test["items"])
        test["profile_violations"] = profile.check_profile(test["profile"])
        if test["profile_violations"]:
            raise ValueError(test["profile_violations"])
        tests.append(test)
    return {
        "meta": {
            "generator_version": "dp-freshwater-coach-v1",
            "original": True,
            "key_source_path": str(SPEC_PATH.relative_to(ROOT)),
            "sources": PRIMARY_SOURCES,
            "scope": "2027 Division B rules B20-B21; Earths Fresh Waters; oceanography is format-only",
            "human_sme_approved": False,
        },
        "tests": tests,
    }
