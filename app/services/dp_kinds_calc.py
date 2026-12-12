"""No-figure items: computed calculation templates and a small curated concept bank.

Calculation items: the data is drawn by the generator and printed in the stem, the key is computed.
Their `spec` = {"template": name, "params": {...}} so the test oracle can re-derive each key.
Concept items are NOT computed: each is a standard textbook fact written with one defensible
answer; they are reviewed by reading (see `CONCEPTS`) and tagged with a topic.
"""
from __future__ import annotations

import math

from app.services.dp_core import Refuse, fnum, mc_item, numeric_item, safe_round

TOPIC_OF = {
    "porosity": "groundwater", "darcy_flow": "groundwater", "seepage": "groundwater", "float_gauging": "measurement_maps",
    "manning": "rivers_streams", "residence": "hydrologic_cycle", "rational": "floods_hydrographs",
    "drainage_density": "drainage_networks", "lake_budget": "lakes", "head_gradient": "groundwater",
    "risk_years": "floods_hydrographs", "infiltration": "hydrologic_cycle", "depletion": "groundwater",
}


def _num_or_mc(rng, mode, *, template, params, ask, stem, key, d, errors, unit, points_num, tier, why):
    topic = TOPIC_OF[template]
    if mode == "numeric":
        it = numeric_item(kind="calc", topic=topic, ask=ask, stem=stem, key=key, d=d, points=points_num, tier=tier,
                          errors=errors, needs_figure=False, why=why)
    else:
        answer = safe_round(key, d)
        if answer <= 0:
            raise Refuse(f"{ask}: key {answer} is not positive")
        wrong = [(f"{fnum(v, d)} {unit}".strip(), lbl) for v, lbl in errors]
        for f in (0.5, 2.0, 1.25, 0.8):
            wrong.append((f"{fnum(answer * f, d)} {unit}".strip(), "scaled"))
        it = mc_item(kind="calc", topic=topic, ask=ask, stem=stem, key_text=f"{fnum(answer, d)} {unit}".strip(), key_value=answer,
                     wrong=wrong, rng=rng, points=2.0, tier=tier, needs_figure=False, why=why)
        for v, lbl in errors:
            if abs(safe_round(v, d) - answer) < 10 ** (-d) / 2:
                raise Refuse(f"{ask}: wrong method '{lbl}' equals the key at display precision")
    it["spec"] = {"template": template, "params": params, "mode": mode}
    return it


def calc_porosity(rng, mode):
    vt = rng.choice([200, 250, 400, 500, 800])
    vv = vt * rng.choice([0.12, 0.18, 0.22, 0.28, 0.35, 0.42])
    vv = round(vv, 1)
    p = {"v_total_cm3": vt, "v_void_cm3": vv}
    return _num_or_mc(rng, mode, template="porosity", params=p, ask="porosity", tier="easy", points_num=2, unit="%", d=0,
                      stem=f"A {vt} cm^3 block of sandstone has pores that hold {fnum(vv, 1)} cm^3 of water when completely saturated. What is its porosity, as a percent of the total volume? Give the number only, rounded to the nearest whole percent." if mode == "numeric" else
                      f"A {vt} cm^3 block of sandstone has pores that hold {fnum(vv, 1)} cm^3 of water when completely saturated. What is its porosity, as a percent of the total volume?",
                      key=100 * vv / vt, errors=[(100 * vv / (vt - vv), "void / solid"), (100 * (vt - vv) / vt, "solid / total")],
                      why=f"{vv} / {vt} x 100.")


def calc_darcy_flow(rng, mode):
    k = rng.choice([5, 12, 20, 35, 60])
    dh = rng.choice([2.4, 3.6, 4.8, 6.0, 7.5])
    length = rng.choice([300, 400, 600, 800])
    area = rng.choice([150, 250, 400, 900])
    p = {"K_m_day": k, "dH_m": dh, "L_m": length, "A_m2": area}
    return _num_or_mc(rng, mode, template="darcy_flow", params=p, ask="darcy_flow", tier="hard", points_num=3, unit="m^3/day", d=1,
                      stem=f"Groundwater flows through a sand aquifer with hydraulic conductivity K = {k} m/day. Hydraulic head falls by {dh} m over a flow path of {length} m, and the flow crosses a cross-sectional area of {area} m^2. Use Darcy's law, Q = K x (dH / L) x A. What is the discharge Q?" + (" Give the number only, in m^3/day, rounded to 1 decimal place." if mode == "numeric" else ""),
                      key=k * dh / length * area, errors=[(k * dh * area, "L left out"), (k * dh / length, "area left out"), (k * length / dh * area, "gradient inverted")],
                      why=f"{k} x {dh}/{length} x {area}.")


def calc_seepage(rng, mode):
    k = rng.choice([10, 24, 40, 80])
    i = rng.choice([0.004, 0.006, 0.01, 0.015])
    n = rng.choice([0.2, 0.25, 0.3, 0.4])
    p = {"K_m_day": k, "i": i, "n": n}
    return _num_or_mc(rng, mode, template="seepage", params=p, ask="seepage", tier="hard", points_num=3, unit="m/day", d=2,
                      stem=f"A sand aquifer has hydraulic conductivity K = {k} m/day, a hydraulic gradient i = {i} (m per m) and an effective porosity of {n}. The average linear (seepage) velocity is v = K x i / n. What is v?" + (" Give the number only, in m/day, rounded to 2 decimal places." if mode == "numeric" else ""),
                      key=k * i / n, errors=[(k * i, "specific discharge (porosity ignored)"), (k * i * n, "multiplied by porosity")],
                      why=f"{k} x {i} / {n}.")


def calc_float_gauging(rng, mode):
    dist_m = rng.choice([20, 25, 30, 40])
    t = rng.choice([14, 18, 22, 27, 31])
    w, dep = rng.choice([6, 8, 9, 12]), rng.choice([0.8, 1.0, 1.2, 1.5])
    p = {"distance_m": dist_m, "time_s": t, "width_m": w, "depth_m": dep, "coef": 0.85}
    v = 0.85 * dist_m / t
    return _num_or_mc(rng, mode, template="float_gauging", params=p, ask="float_gauging", tier="hard", points_num=3, unit="m^3/s", d=1,
                      stem=f"A float drifts {dist_m} m down a straight reach in {t} s. Mean velocity of the stream is 0.85 times the surface (float) velocity. The channel is rectangular, {w} m wide and {dep} m deep. What is the discharge (Q = mean velocity x cross-sectional area)?" + (" Give the number only, in m^3/s, rounded to 1 decimal place." if mode == "numeric" else ""),
                      key=v * w * dep, errors=[(dist_m / t * w * dep, "surface velocity used"), (v * w, "depth ignored"), (v, "velocity only")],
                      why=f"0.85 x {dist_m}/{t} x {w} x {dep}.")


def calc_manning(rng, mode):
    n = rng.choice([0.03, 0.035, 0.04, 0.05])
    w = rng.choice([10, 12, 15, 20])
    dep = rng.choice([1.0, 1.5, 2.0])
    s = rng.choice([0.0004, 0.0008, 0.0016])
    area = w * dep
    r = area / (w + 2 * dep)
    p = {"n": n, "width_m": w, "depth_m": dep, "slope": s}
    key = (1 / n) * r ** (2 / 3) * s ** 0.5
    return _num_or_mc(rng, mode, template="manning", params=p, ask="manning", tier="hard", points_num=3, unit="m/s", d=2,
                      stem=f"A rectangular channel is {w} m wide and {dep} m deep (the water fills the channel), with a Manning roughness n = {n} and a bed slope of {s} (m per m). Manning's equation is v = (1/n) x R^(2/3) x S^(1/2), where the hydraulic radius R = area / wetted perimeter and the wetted perimeter is the bed plus both banks. What is the mean velocity?" + (" Give the number only, in m/s, rounded to 2 decimal places." if mode == "numeric" else ""),
                      key=key, errors=[((1 / n) * dep ** (2 / 3) * s ** 0.5, "R taken as depth"), ((1 / n) * (area / w) ** (2 / 3) * s ** 0.5, "bed only as perimeter"), (n * r ** (2 / 3) * s ** 0.5, "n multiplied")],
                      why=f"R = {fnum(r, 3)} m.")


def calc_residence(rng, mode):
    vol = rng.choice([12, 30, 45, 80, 150])
    out = rng.choice([2.0, 3.0, 4.0, 6.0, 7.5])
    p = {"volume_km3": vol, "outflow_km3_yr": out}
    return _num_or_mc(rng, mode, template="residence", params=p, ask="residence", tier="medium", points_num=2, unit="years", d=1,
                      stem=f"A lake holds {vol} km^3 of water and is in steady state, with an outflow of {out} km^3 per year. What is the average residence time of its water?" + (" Give the number only, in years, rounded to 1 decimal place." if mode == "numeric" else ""),
                      key=vol / out, errors=[(out / vol, "flux / volume"), (vol * out, "volume x flux"), (vol - out, "difference")],
                      why=f"{vol} / {out}.")


def calc_rational(rng, mode):
    c = rng.choice([0.2, 0.35, 0.5, 0.7, 0.9])
    i = rng.choice([20, 30, 45, 60])
    a = rng.choice([2.0, 5.0, 8.0, 12.0])
    p = {"C": c, "i_mm_h": i, "A_km2": a}
    return _num_or_mc(rng, mode, template="rational", params=p, ask="rational", tier="hard", points_num=3, unit="m^3/s", d=1,
                      stem=f"The rational method estimates peak runoff as Q = C x i x A / 3.6, where Q is in m^3/s, i is rainfall intensity in mm/h and A is the drainage area in km^2. For a runoff coefficient C = {c}, i = {i} mm/h and A = {a} km^2, what is Q?" + (" Give the number only, in m^3/s, rounded to 1 decimal place." if mode == "numeric" else ""),
                      key=c * i * a / 3.6, errors=[(c * i * a, "conversion left out"), (c * i * a * 3.6, "multiplied by 3.6"), (i * a / 3.6, "C left out")],
                      why=f"{c} x {i} x {a} / 3.6.")


def calc_drainage_density(rng, mode):
    length = rng.choice([84.0, 126.0, 210.0, 315.0])
    area = rng.choice([40.0, 60.0, 90.0, 140.0])
    p = {"stream_length_km": length, "area_km2": area}
    return _num_or_mc(rng, mode, template="drainage_density", params=p, ask="drainage_density", tier="easy", points_num=2, unit="km/km^2", d=2,
                      stem=f"A drainage basin of {area} km^2 contains {length} km of mapped stream channels (all orders). What is the drainage density (total stream length divided by basin area)?" + (" Give the number only, in km/km^2, rounded to 2 decimal places." if mode == "numeric" else ""),
                      key=length / area, errors=[(area / length, "inverted"), (length - area, "difference")],
                      why=f"{length} / {area}.")


def calc_lake_budget(rng, mode):
    area = rng.choice([8.0, 12.0, 20.0, 25.0])
    inflow = rng.choice([6.0, 9.0, 14.0, 18.0])            # 10^6 m3
    outflow = rng.choice([5.0, 8.0, 12.0, 20.0])
    precip = rng.choice([700, 900, 1100])
    evap = rng.choice([800, 1000, 1200, 1400])
    p = {"area_km2": area, "inflow_Mm3": inflow, "outflow_Mm3": outflow, "precip_mm": precip, "evap_mm": evap}
    # depth change in mm: (inflow - outflow) in 10^6 m3 / area in km^2 -> mm ; plus P - E
    key = (inflow - outflow) / area * 1000 + precip - evap
    return _num_or_mc(rng, mode, template="lake_budget", params=p, ask="lake_budget", tier="hard", points_num=3, unit="mm", d=0,
                      stem=f"In one year a lake of {area} km^2 receives {inflow} million m^3 from streams and loses {outflow} million m^3 through its outlet. Rain falling directly on the lake is {precip} mm and evaporation from it is {evap} mm. (1 million m^3 spread over 1 km^2 is 1000 mm.) Assuming no seepage, by how many mm did the lake level change this year (give the size of the change, whether the lake rose or fell)?" + (" Give the number only, a positive number, rounded to the nearest whole mm." if mode == "numeric" else ""),
                      key=abs(key), errors=[(abs((inflow - outflow) / area * 1000), "streams only"), (abs(precip - evap), "direct rain and evaporation only")],
                      why=f"({inflow} - {outflow})/{area} x 1000 + {precip} - {evap}.")


def calc_head_gradient(rng, mode):
    h1 = round(rng.uniform(120.0, 160.0), 1)
    dh = rng.choice([2.4, 3.6, 4.8, 6.4])
    dist_m = rng.choice([400, 640, 800, 1200])
    p = {"h_up_m": h1, "h_down_m": round(h1 - dh, 1), "distance_m": dist_m}
    return _num_or_mc(rng, mode, template="head_gradient", params=p, ask="head_gradient", tier="medium", points_num=2, unit="m/km", d=1,
                      stem=f"Two observation wells {dist_m} m apart along a groundwater flow line have hydraulic heads (water-level elevations) of {fnum(h1, 1)} m and {fnum(h1 - dh, 1)} m above sea level. What is the hydraulic gradient between them?" + (" Give the number only, in m/km, rounded to 1 decimal place." if mode == "numeric" else ""),
                      key=dh / dist_m * 1000, errors=[(dh, "head difference only"), (dh / dist_m, "m/m, not m/km"), (dist_m / dh, "inverted")],
                      why=f"{dh} m / {dist_m} m.")


def calc_risk_years(rng, mode):
    t = rng.choice([25, 50, 100])
    n = rng.choice([10, 20, 30])
    p = {"T_years": t, "n_years": n}
    key = 100 * (1 - (1 - 1 / t) ** n)
    return _num_or_mc(rng, mode, template="risk_years", params=p, ask="risk_years", tier="hard", points_num=3, unit="%", d=0,
                      stem=f"A flood with a recurrence interval of {t} years has a 1/{t} chance of being equalled or exceeded in any one year, independently each year. What is the chance that at least one such flood occurs in the next {n} years?" + (" Give the number only, as a percentage rounded to the nearest whole percent." if mode == "numeric" else ""),
                      key=key, errors=[(100 * n / t, "n / T"), (100 / t, "one year only")],
                      why=f"1 - (1 - 1/{t})^{n}.")


def calc_infiltration(rng, mode):
    rain = rng.choice([60, 80, 100, 120])
    hours = rng.choice([3, 4, 5])
    cap = rng.choice([8, 10, 12, 15])
    p = {"rain_mm": rain, "hours": hours, "capacity_mm_h": cap}
    key = rain - cap * hours
    return _num_or_mc(rng, mode, template="infiltration", params=p, ask="infiltration", tier="medium", points_num=2, unit="mm", d=0,
                      stem=f"A steady storm drops {rain} mm of rain in {hours} hours on bare soil that can absorb water at a constant {cap} mm per hour. Rain that cannot infiltrate becomes surface runoff. How much surface runoff (depth) is produced?" + (" Give the number only, in mm." if mode == "numeric" else ""),
                      key=key, errors=[(rain - cap, "one hour of infiltration"), (cap * hours, "infiltrated depth")],
                      why=f"{rain} - {cap} x {hours}.")


def calc_depletion(rng, mode):
    area = rng.choice([40.0, 80.0, 150.0, 220.0])
    drop = rng.choice([1.5, 2.0, 3.5, 5.0])
    sy = rng.choice([0.1, 0.15, 0.2, 0.25])
    p = {"area_km2": area, "drop_m": drop, "specific_yield": sy}
    return _num_or_mc(rng, mode, template="depletion", params=p, ask="depletion", tier="hard", points_num=3, unit="million m^3", d=1,
                      stem=f"Pumping lowers the water table of an unconfined aquifer by {drop} m over an area of {area} km^2. The aquifer's specific yield is {sy}, so only that fraction of the drained volume is water. (1 km^2 x 1 m = 1 million m^3.) How much water was removed from storage?" + (" Give the number only, in million m^3, rounded to 1 decimal place." if mode == "numeric" else ""),
                      key=area * drop * sy, errors=[(area * drop, "specific yield ignored"), (area * drop / sy, "divided by specific yield")],
                      why=f"{area} x {drop} x {sy}.")


CALCS = {
    "porosity": calc_porosity, "darcy_flow": calc_darcy_flow, "seepage": calc_seepage, "float_gauging": calc_float_gauging,
    "manning": calc_manning, "residence": calc_residence, "rational": calc_rational, "drainage_density": calc_drainage_density,
    "lake_budget": calc_lake_budget, "head_gradient": calc_head_gradient, "risk_years": calc_risk_years,
    "infiltration": calc_infiltration, "depletion": calc_depletion,
}

# =============================================================== concept bank (curated, not computed)

BOTH_I = ["Both statements are true, and II explains I", "Both statements are true, but II does not explain I",
          "Statement I is true and statement II is false", "Statement I is false and statement II is true"]

# (id, topic, tier, stem, key, [wrong x3], one-line reason)
CONCEPTS = [
    ("transpiration", "hydrologic_cycle", "easy", "Which process returns water vapor to the atmosphere from the leaves of plants?",
     "Transpiration", ["Infiltration", "Percolation", "Condensation"], "Plants move soil water to their leaves, where it evaporates."),
    ("ice_residence", "hydrologic_cycle", "medium", "Which of these reservoirs has the longest average residence time for water?",
     "Large ice sheets", ["The atmosphere", "Rivers", "Soil moisture"], "Ice sheets hold water for thousands of years; the atmosphere for about a week."),
    ("groundwater_largest", "hydrologic_cycle", "easy", "Excluding ice, which is the largest reservoir of fresh water on the continents?",
     "Groundwater", ["Freshwater lakes", "Rivers and streams", "Soil moisture"], "Groundwater far exceeds all lakes, rivers and soil moisture."),
    ("rain_shadow", "climatic_controls", "medium", "Why is the leeward side of a mountain range usually much drier than the windward side?",
     "Air has lost most of its moisture on the windward side and warms as it descends",
     ["Air is forced upward on the leeward side, which dries it", "Winds blow from the leeward side toward the sea", "Mountains absorb water vapor from the air"],
     "Orographic lift wrings out moisture on the windward slope; descending air warms and dries."),
    ("continentality", "climatic_controls", "medium", "Compared with a coastal city at the same latitude, a city deep in the interior of a large continent usually has",
     "a larger annual temperature range", ["a smaller annual temperature range", "milder winters", "higher humidity all year"],
     "Land heats and cools faster than water, which moderates coastal climates."),
    ("lake_effect", "climatic_controls", "medium", "Lake-effect snow forms when",
     "cold dry air crosses a relatively warm lake, picks up moisture and heat, and drops snow on the downwind shore",
     ["warm moist air rises over a mountain range beside the lake", "a lake freezes and releases stored heat to the air", "snow melted on the lake is evaporated and falls back on the lake only"],
     "The lake supplies the moisture and heat."),
    ("playa", "climatic_controls", "medium", "A playa is best described as",
     "a dry lake bed in a closed desert basin that holds shallow water only after heavy rain",
     ["a permanent freshwater lake in a karst sinkhole", "a ridge of sediment built beside a river channel", "a cutoff meander lake on a floodplain"],
     "Runoff and wind supply fine sediment; evaporation concentrates dissolved ions and can precipitate salts on the playa floor."),
    ("ephemeral", "climatic_controls", "easy", "An ephemeral stream is one that",
     "flows only briefly in direct response to rainfall or snowmelt", ["flows year-round fed by groundwater", "flows for some months each year fed by the water table", "is a first-order stream"],
     "Ephemeral channels are usually above the water table."),
    ("divide", "drainage_networks", "easy", "A drainage divide is",
     "the high ground that separates two adjacent drainage basins", ["the point where a tributary joins the main stream", "the lowest point of a basin", "the line along which a river changes order"],
     "Rain falling on opposite sides of a divide goes to different basins."),
    ("trellis", "drainage_networks", "medium", "Which drainage pattern is typical of alternating belts of resistant and weak rock in folded mountains?",
     "Trellis", ["Dendritic", "Radial", "Rectangular"], "Main streams follow the weak belts and short tributaries join at right angles."),
    ("dendritic", "drainage_networks", "medium", "A dendritic (tree-like) drainage pattern most often develops on",
     "rock or sediment of fairly uniform resistance with little structural control", ["a single volcanic cone", "parallel fault-bounded valleys", "alternating folded rock layers"],
     "Relatively uniform resistance and weak structural control allow a tree-like network guided by local slopes and drainage processes."),
    ("second_order", "drainage_networks", "easy", "In Strahler stream ordering, the stream formed where two first-order streams join is",
     "a second-order stream", ["a third-order stream", "still a first-order stream", "a tributary with no order"],
     "Two streams of equal order n join to make order n + 1."),
    ("road_salt", "water_quality", "medium", "Runoff carrying road salt into a stream most directly increases the stream's",
     "dissolved ion content (specific conductance)", ["bed load", "dissolved oxygen demand from algae", "channel sinuosity"],
     "Salt dissolves into sodium and chloride ions."),
    ("competence", "rivers_streams", "medium", "A stream's competence is",
     "the largest particle size it can move", ["the total mass of sediment it can carry", "the volume of water it carries per second", "the slope of its channel"],
     "Competence depends on velocity; capacity is the total load."),
    ("cutbank", "rivers_streams", "easy", "Where along a meander bend is the stream bank eroded fastest?",
     "On the outside of the bend (the cut bank), where the current is fastest", ["On the inside of the bend, where the water is shallowest", "In the straight reaches between bends only", "On the point bar"],
     "The fastest flow swings toward the outer bank."),
    ("pointbar", "rivers_streams", "easy", "Point bars are deposited",
     "on the inside of meander bends, where the current is slow", ["on the outside of meander bends", "only in braided streams", "at the mouth of a stream where it enters the sea"],
     "Slower water drops sediment on the inner bank."),
    ("braided", "rivers_streams", "medium", "Braided channels are most likely where a stream has",
     "an abundant coarse bed load and easily eroded banks", ["a very low gradient and cohesive muddy banks", "a clear-water discharge from a dam", "a single deep channel in bedrock"],
     "Excess load builds bars that split the flow."),
    ("oxbow", "rivers_streams", "easy", "An oxbow lake forms when",
     "a meander loop is cut off from the main channel after the neck of the bend is breached", ["a glacier leaves a block of ice that melts", "a landslide dams a river valley", "a sinkhole fills with water"],
     "The abandoned loop becomes a crescent-shaped lake."),
    ("fan", "rivers_streams", "medium", "Alluvial fans form where",
     "a steep mountain stream emerges onto a flat plain and loses velocity abruptly", ["a river enters a standing body of water", "a meander is cut off", "groundwater discharges at the base of a cliff"],
     "A delta forms where a river enters standing water."),
    ("knickpoint", "rivers_streams", "medium", "A waterfall or rapids where a stream's longitudinal profile steepens abruptly is called a",
     "knickpoint", ["point bar", "base level", "meander scar"], "Knickpoints can migrate upstream by erosion, depending on the controlling geology and flow."),
    ("graded", "rivers_streams", "hard", "A graded stream is one that",
     "has adjusted its slope and channel so that it just transports the sediment supplied to it", ["has a perfectly straight channel", "has no sediment load", "flows only over bedrock"],
     "Grade is a dynamic equilibrium."),
    ("levee", "rivers_streams", "medium", "Natural levees form because",
     "floodwater leaving the channel slows and drops its coarsest sediment next to the bank", ["rivers erode their banks upward during floods", "wind piles sand along rivers", "tributaries deposit gravel at junctions"],
     "Levees are ridges built from overbank deposits."),
    ("midchannel", "rivers_streams", "medium", "In a straight stream channel, where is the water velocity greatest?",
     "Near the center of the channel, a little below the surface", ["Along the bed", "Along the banks", "At the surface next to the bank"],
     "Friction slows the water along the bed and banks."),
    ("urban_hydro", "floods_hydrographs", "medium", "Compared with its hydrograph before development, the storm hydrograph of a watershed after urbanisation typically has",
     "a shorter lag time and a higher peak discharge", ["a longer lag time and a lower peak discharge", "a longer lag time and a higher peak discharge", "an unchanged peak discharge and a lower baseflow only"],
     "Pavement and storm drains speed runoff."),
    ("baseflow", "floods_hydrographs", "easy", "Between storms, the flow of a perennial stream is supplied mainly by",
     "groundwater discharge (baseflow)", ["overland flow", "direct rainfall on the channel", "snow on the channel banks"], "Baseflow comes from the water table."),
    ("channelise", "floods_hydrographs", "medium", "Straightening and lining a river channel to move water quickly tends to",
     "send flood peaks downstream faster and with less attenuation", ["reduce flood peaks everywhere downstream", "raise the water table beside the channel", "increase sinuosity"],
     "A shorter, smoother channel increases velocity."),
    ("porosity_perm", "groundwater", "medium", "Clay can have high porosity but very low permeability because",
     "its pores are tiny and poorly connected, so water moves through it extremely slowly", ["it has no pore space", "its grains are cemented into solid rock", "water is chemically bound to every grain"],
     "Porosity is the pore fraction; permeability is how easily water moves."),
    ("water_table", "groundwater", "easy", "The water table is",
     "the upper surface of the zone of saturation", ["the base of the zone of aeration only", "the top of the capillary fringe", "the surface of the nearest stream"],
     "Below it, all pores are filled with water."),
    ("best_aquifer", "groundwater", "easy", "Which material makes the best aquifer?",
     "Well-sorted sand and gravel", ["Clay", "Shale", "Unfractured granite"], "It has both high porosity and high permeability."),
    ("intrusion", "groundwater", "medium", "Heavy pumping of wells in a coastal aquifer can cause",
     "saltwater intrusion into the freshwater aquifer", ["a higher water table near the coast", "more springs along the shore", "a thicker confining layer"],
     "Lower freshwater heads let denser seawater move inland."),
    ("subsidence", "groundwater", "medium", "Withdrawing groundwater faster than it is recharged from thick, clay-rich sediments can cause",
     "land subsidence", ["a rise in the land surface", "a flowing artesian well at the surface", "a new spring"], "The clay compacts as water pressure falls."),
    ("gaining", "groundwater", "medium", "A gaining stream is one that",
     "receives groundwater because the water table is higher than the stream surface", ["loses water to the aquifer", "has no connection with groundwater", "flows only after storms"],
     "Groundwater seeps into the channel."),
    ("capillary", "groundwater", "medium", "The capillary fringe is",
     "the zone just above the water table where water is drawn upward into small pores", ["the zone below the water table filled with air", "the confining layer of an aquifer", "the surface of a perched water table"],
     "Surface tension lifts water above the water table."),
    ("karst_origin", "karst", "easy", "Karst landscapes form chiefly when",
     "slightly acidic water dissolves soluble rock such as limestone", ["rivers deposit thick sand layers", "glaciers scour bedrock", "lava flows crack as they cool"],
     "Carbonic acid in rain and soil water dissolves calcium carbonate."),
    ("karst_vulnerable", "karst", "medium", "Groundwater in karst aquifers is especially vulnerable to contamination because",
     "sinkholes and conduits let surface water reach the aquifer quickly with little filtering", ["limestone neutralises every pollutant", "karst has no water table", "the water moves too slowly to carry pollutants"],
     "Water moves through open conduits, not slowly through soil."),
    ("sinkhole_pump", "karst", "hard", "Sinkholes are most likely to collapse suddenly where",
     "soluble rock lies under thin cover and the water table falls, removing buoyant support of the cavity roof", ["clay-rich soils rest on thick granite", "a glacier lies over the surface", "the water table rises above the surface"],
     "Water helps support cavity roofs."),
    ("kettle", "lakes", "easy", "A kettle lake forms when",
     "a block of stagnant glacial ice buried in sediment melts and leaves a depression", ["a river meander is cut off", "a volcano's crater fills with water", "a fault drops a valley floor"],
     "Kettles are pits left by buried ice."),
    ("turnover", "lakes", "medium", "Fall turnover in a temperate lake occurs when",
     "the surface water cools until its density matches the deeper water, and wind can mix the whole lake", ["ice forms over the surface", "the thermocline becomes steeper", "inflowing streams stop flowing"],
     "Mixing is possible when density differences vanish."),
    ("eutrophic", "lakes", "easy", "Eutrophication of a lake is usually driven by an excess of",
     "nutrients such as phosphorus and nitrogen", ["dissolved oxygen", "calcium carbonate", "cold water"], "Nutrients feed algal blooms that later consume oxygen when they decay."),
    ("crater_lake", "lakes", "easy", "A lake that fills the bowl left by a volcanic eruption or collapse is classified as a",
     "volcanic lake", ["tectonic (rift) lake", "glacial lake", "fluvial (oxbow) lake"], "Crater and caldera lakes are volcanic."),
    ("bog", "wetlands", "medium", "A bog is best described as",
     "an acidic, nutrient-poor wetland fed mainly by precipitation, where peat accumulates", ["a wetland fed by mineral-rich groundwater with neutral water", "a forested wetland on a river floodplain", "a wetland dominated by cattails along a lake shore"],
     "Rain-fed bogs are low in minerals and acidic."),
    ("fen", "wetlands", "medium", "Compared with a bog, a fen",
     "is fed by groundwater or surface water, so it is less acidic and richer in nutrients", ["receives water only from rain", "has no peat", "is always forested"],
     "Mineral-bearing inflow supports a more diverse community."),
    ("marsh_swamp", "wetlands", "easy", "A swamp differs from a marsh in that a swamp is dominated by",
     "trees and shrubs, while a marsh is dominated by soft-stemmed plants such as reeds and cattails", ["peat moss, while a marsh is dominated by trees", "open water with no plants", "salt-tolerant grasses only"],
     "Woody vegetation marks swamps."),
    ("wetland_flood", "wetlands", "medium", "Wetlands reduce downstream flood peaks mainly by",
     "storing floodwater and releasing it slowly", ["increasing runoff velocity", "channelising flow", "blocking infiltration"],
     "Their storage attenuates flood peaks."),
    ("raindrop", "paleohydrology", "medium", "Raindrop imprints preserved on a bedding surface show that",
     "the muddy surface was exposed to air during a rain shower and then buried", ["the surface was deep underwater", "the sediment was deposited by wind", "a glacier covered the surface"],
     "They record subaerial exposure."),
    ("crossbed", "paleohydrology", "medium", "Large-scale cross-bedding in a river sandstone records",
     "migrating dunes or bars in a current of water", ["quiet settling of clay in a deep lake", "drying and shrinkage of mud", "the growth of stalagmites"],
     "Foresets are the former lee faces of bedforms."),
    ("paleochannel", "paleohydrology", "medium", "A paleochannel is",
     "an ancient stream channel preserved, filled with sediment, in the sediment or rock record", ["a channel dug by people for irrigation", "a channel cut by a modern flood", "a cave passage in limestone"],
     "Its sand and gravel fill marks a former river course."),
    ("varves", "paleohydrology", "hard", "Varves in a lake deposit are",
     "annual couplets, typically a lighter coarser summer layer and a darker finer winter layer", ["layers of volcanic ash from single eruptions", "cracks formed by drying mud", "ripple marks formed by waves"],
     "Counting varves counts years."),
    ("dam_downstream", "water_quality", "medium", "Immediately downstream of a large dam, a river typically",
     "erodes its bed and banks, because the reservoir traps most of the sediment", ["builds up its bed with extra sediment", "becomes more turbid with fine silt", "loses all of its flow"],
     "Clear, sediment-starved water regains its load by erosion."),
    ("nonpoint", "water_quality", "easy", "Which is a nonpoint source of water pollution?",
     "Fertiliser washed off farm fields by rain", ["Effluent from a sewage-plant outfall pipe", "A factory's discharge pipe", "A leaking tank at a single industrial site"],
     "Nonpoint pollution comes from diffuse areas, not a single pipe."),
    ("do_decay", "water_quality", "medium", "Why does dissolved oxygen fall in a river downstream of an outfall carrying organic waste?",
     "Bacteria that decompose the waste use up dissolved oxygen", ["The waste heats the water, which makes it denser", "Oxygen is absorbed by clay minerals", "Fish remove oxygen faster than it enters"],
     "Biochemical oxygen demand."),
    ("impervious", "water_quality", "easy", "Replacing forest with paved surfaces most directly",
     "reduces infiltration and increases surface runoff", ["increases groundwater recharge", "reduces the speed of runoff", "lowers peak discharge"], "Pavement is impermeable."),
    ("tracer", "measurement_maps", "easy", "Tracer tests with dye in sinking streams are used mainly to",
     "find where water flows underground and how long it takes", ["measure the age of the rock", "find the depth of the zone of aeration", "map the thickness of ice"], "The dye reappears at a spring."),
    ("tf_losing", "groundwater", "hard",
     "Statement I: In a losing stream, water moves from the stream into the aquifer. Statement II: A stream loses water when the water table beneath it lies below the streambed. Which choice is correct?",
     BOTH_I[0], BOTH_I[1:], "A water table lower than the stream surface drives seepage out of the channel."),
    ("tf_cone", "groundwater", "hard",
     "Statement I: Pumping a well in an unconfined aquifer produces a cone of depression in the water table. Statement II: Water-table elevation is the same everywhere in an aquifer. Which choice is correct?",
     BOTH_I[2], [BOTH_I[0], BOTH_I[1], BOTH_I[3]], "The cone is a local lowering; the water table normally slopes toward discharge areas."),
    ("tf_limestone", "karst", "hard",
     "Statement I: Streams draining limestone terrain often carry a large dissolved load. Statement II: Limestone is mainly calcium carbonate, which dissolves in slightly acidic water. Which choice is correct?",
     BOTH_I[0], BOTH_I[1:], "Dissolution of calcium carbonate supplies dissolved ions."),
]


def concept_item(cid, rng, points=2.0):
    row = next(c for c in CONCEPTS if c[0] == cid)
    _, topic, tier, stem, key, wrong, why = row
    it = mc_item(kind="concept", topic=topic, ask=cid, stem=stem, key_text=key, key_value=key, wrong=[(w, "distractor") for w in wrong],
                 rng=rng, points=points, tier=tier, needs_figure=False, why=why, rubric="Curated textbook fact (not computed).")
    if cid.startswith("tf_"):
        # fixed option order for the I / II pattern
        it["choices"] = list(BOTH_I)
        it["correct_index"] = BOTH_I.index(key)
    it["spec"] = {"template": "concept", "concept_id": cid}
    return it
