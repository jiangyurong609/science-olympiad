"""Written responses modelled on freshwater past-paper tasks, with original wording.

Historical papers inform task structure only. Scientific references and the 2027
manual define content. Keep raw key_value intact for independent oracle checks.
"""
from __future__ import annotations

PRIMARY_SOURCES = {
    "hydrologic_cycle": "https://www.usgs.gov/special-topics/water-science-school/science/water-cycle",
    "climatic_controls": "https://www.weather.gov/safety/winter-lake-effect-snow",
    "drainage_networks": "https://www.usgs.gov/special-topics/water-science-school/science/watersheds-and-drainage-basins",
    "rivers_streams": "https://www.usgs.gov/special-topics/water-science-school/science/sediment-and-suspended-sediment",
    "floods_hydrographs": "https://www.usgs.gov/special-topics/water-science-school/science/100-year-flood",
    "groundwater": "https://pubs.usgs.gov/circ/circ1139/",
    "karst": "https://www.usgs.gov/special-topics/water-science-school/science/sinkholes",
    "lakes": "https://www.usgs.gov/special-topics/water-science-school/science/lakes-and-reservoirs",
    "wetlands": "https://www.epa.gov/wetlands/classification-and-types-wetlands",
    "paleohydrology": "https://cmgds.marine.usgs.gov/data/seds/bedforms/animation.html",
    "water_quality": "https://www.usgs.gov/special-topics/water-science-school/science/contamination-groundwater",
    "measurement_maps": "https://www.usgs.gov/special-topics/water-science-school/science/how-streamflow-measured",
}

# Replacement stems remove dependence on unseen choices. The original table supplies
# the complete reference explanation; these synonyms accept concise identification.
PROMPTS = {
    "transpiration": ("Name the process by which plants release water vapor through their leaves.", ["transpiration"]),
    "rain_shadow": ("Explain why a mountain's leeward slope can receive less precipitation than its windward slope.", []),
    "divide": ("Name the high boundary separating two surface drainage basins.", ["drainage divide", "watershed divide", "divide"]),
    "trellis": ("Identify the drainage pattern in which short tributaries join nearly parallel main valleys at roughly right angles.", ["trellis", "trellis drainage"]),
    "competence": ("What does stream competence describe? Distinguish it from capacity.", []),
    "cutbank": ("On which side of a meander does a cut bank form, and what process maintains it?", []),
    "urban_hydro": ("For the same storm, state two typical changes to a hydrograph after extensive paving and installation of storm drains.", []),
    "water_table": ("Define the water table. Distinguish it from the top of the capillary fringe.", []),
    "karst_origin": ("Explain the chemical process that produces karst in limestone.", []),
    "kettle": ("Explain how a kettle lake basin forms.", []),
    "bog": ("Describe a bog's principal water source and typical nutrient and acidity conditions.", []),
    "raindrop": ("What does a convincing set of preserved raindrop imprints indicate about conditions at the sediment surface?", []),
    "dam_downstream": ("A reservoir traps sediment but releases flows capable of moving bed material. Predict a downstream channel response and explain the sediment-budget mechanism.", []),
    "capillary": ("Define the capillary fringe and explain why it can lie above the water table.", []),
    "ice_residence": ("Explain why water stored in an ice sheet can have a longer residence time than water in a river.", []),
    "lake_effect": ("Explain how cold air passing over a relatively warm, ice-free lake can increase precipitation downwind.", []),
    "dendritic": ("Name the branching, tree-like drainage pattern that commonly develops on relatively uniform substrate.", ["dendritic", "dendritic drainage"]),
    "pointbar": ("On which side of a meander does a point bar form, and what process builds it?", []),
    "braided": ("Describe a braided channel planform and one condition that favors it.", []),
    "second_order": ("Under Strahler ordering, what downstream order results when two first-order tributaries join?", ["2", "second order", "second-order", "order 2"]),
    "do_decay": ("Explain how an input of biodegradable organic waste can lower dissolved oxygen downstream.", []),
    "impervious": ("For similar rainfall, state how replacing permeable forest soil with pavement usually changes infiltration and surface runoff.", []),
    "karst_vulnerable": ("Explain why a spill entering a karst sinkhole can threaten a connected spring quickly.", []),
    "turnover": ("Explain how autumn cooling and wind can produce turnover in a temperate dimictic lake.", []),
    "fen": ("Compare a fen's water and mineral supply with a rain-fed bog's. Avoid assuming every fen has the same pH.", []),
    "crossbed": ("In a river sandstone, what process produces cross-bedding, and what can foreset orientation reveal?", []),
    "nonpoint": ("Give one example of a nonpoint pollution source and explain why it is classified as nonpoint.", []),
    "groundwater_largest": ("Excluding ice, name the largest global freshwater reservoir.", ["groundwater", "ground water"]),
    "continentality": ("Explain one way distance from an ocean can affect a region's freshwater supply.", []),
    "playa": ("Name the flat floor of a closed arid basin that may hold an ephemeral lake and accumulate evaporite deposits.", ["playa", "playa lake bed"]),
    "knickpoint": ("Name an abrupt steepening in a river's longitudinal profile, often expressed as a waterfall or rapids.", ["knickpoint", "knick point"]),
    "levee": ("Explain why natural levees develop beside a channel during overbank floods.", []),
    "channelise": ("Explain how straightening and smoothing a channel can change the timing of a flood wave downstream.", []),
    "intrusion": ("Name a coastal groundwater problem caused by lowering freshwater head through excessive pumping, and explain the mechanism.", []),
    "eutrophic": ("Name two nutrients whose excessive delivery can promote lake eutrophication.", ["nitrogen and phosphorus", "phosphorus and nitrogen", "N and P", "P and N", "nitrate and phosphate", "phosphate and nitrate"]),
    "marsh_swamp": ("Distinguish a swamp from a marsh by its dominant vegetation.", []),
    "paleochannel": ("Define a paleochannel and state one kind of evidence that can help identify it.", []),
    "road_salt": ("Describe one way road deicing salt can affect connected surface water or groundwater.", []),
}

# Some original keys were tailored to multiple choice. Give written tasks the
# additional reasoning their new wording asks for, and keep grading criteria explicit.
REFERENCES = {
    "rain_shadow": "Air rising on the windward slope expands and cools, favoring condensation and precipitation. Descending leeward air compresses and warms, lowering relative humidity; reduced incoming moisture and warming can produce a rain shadow.",
    "lake_effect": "Cold air gains heat and moisture while crossing relatively warm, ice-free water. Enhanced instability and ascent favor condensation and cloud formation, increasing precipitation downwind. The precipitation may be rain or snow depending on temperatures; snow is a common cold-season outcome.",
    "playa": "A playa is the flat floor of a closed, usually arid basin, which may hold an ephemeral lake and accumulate fine sediment and evaporite deposits.",
    "ice_residence": "Large ice sheets can store a large volume relative to the water leaving through melt and ice flow each year, so their storage-to-throughput timescale can be much longer than a river's. Individual water molecules need not have that same age.",
    "continentality": "An inland region can have less direct access to ocean moisture and larger seasonal temperature ranges. Precipitation and evapotranspiration therefore vary with circulation, relief, and season; distance from the sea alone does not determine a water budget.",
    "dendritic": "Dendritic drainage is a branching, tree-like pattern commonly associated with relatively uniform resistance and little structural control.",
    "competence": "Competence is the largest grain size a stream can transport; capacity is the amount of sediment it can transport under the stated conditions.",
    "cutbank": "A cut bank forms on the outside of a meander, where flow erodes the bank.",
    "pointbar": "A point bar grows by sediment deposition on the inside of a meander.",
    "water_table": "The water table is the surface where pore-water pressure equals atmospheric pressure. In an unconfined aquifer it marks the top of the main saturated zone; capillary water can extend above it under negative pressure.",
    "braided": "A braided river has multiple interweaving channels separated by mobile sediment bars; abundant sediment supply relative to transport capacity and erodible banks can favor braiding.",
    "fen": "Fens receive mineral-bearing groundwater or surface inflow as well as precipitation; bogs depend mainly on precipitation. Fens are generally less acidic and more mineral-rich, but their pH varies.",
    "crossbed": "Migrating subaqueous dunes or bars deposit inclined foresets on their lee faces; foresets generally dip downstream and can indicate paleoflow direction in a supported river interpretation.",
    "nonpoint": "Rainfall washing fertilizer from many farm fields is a nonpoint source because the input comes from a diffuse area rather than one discrete discharge outlet.",
    "paleochannel": "A paleochannel is a former river or stream course preserved in sediment or rock. An erosional channel-shaped base with contrasting sand or gravel fill can help identify one; context is needed to distinguish alternatives.",
    "intrusion": "Saltwater intrusion can occur when pumping lowers freshwater hydraulic head and weakens the seaward freshwater gradient, allowing saline water to move toward the well or inland.",
    "road_salt": "Dissolved sodium and chloride can increase specific conductance in streams and groundwater. A rising chloride concentration can affect freshwater organisms or water supplies; conductance alone does not uniquely identify road salt.",
    "dam_downstream": "If releases can entrain bed material while incoming sediment supply is reduced, the channel can lose stored sediment through bed degradation or incision. Bank erosion is also possible but depends on channel and bank conditions.",
    "channelise": "Under otherwise comparable conditions, a shorter flow path can reduce travel time, while smoother lining can reduce resistance. Flood peaks can arrive sooner or undergo less attenuation; downstream conditions and floodplain storage also affect the response.",
    "marsh_swamp": "Swamps are typically dominated by woody trees or shrubs; marshes are typically dominated by herbaceous, often emergent soft-stemmed plants such as reeds and cattails.",
}

# Each pair describes the two independently creditable elements of a written response.
CRITERIA = {
    "ice_residence": ("large storage relative to throughput", "long exchange timescale compared with a river; not every molecule has that age"),
    "rain_shadow": ("windward ascent, cooling, and condensation or precipitation", "leeward descent and warming or reduced relative humidity"),
    "competence": ("competence is the largest transportable grain size", "capacity is transportable sediment quantity"),
    "cutbank": ("outside of the bend", "erosion of the outer bank"),
    "urban_hydro": ("shorter lag time", "higher peak discharge under comparable storm conditions"),
    "water_table": ("water pressure equals atmospheric pressure or upper boundary of the main saturated zone", "capillary water can occur above it under negative pressure"),
    "karst_origin": ("dissolution of soluble carbonate rock", "slightly acidic water, commonly carbonic acid from dissolved CO2"),
    "kettle": ("buried or stranded glacial ice melts", "a depression remains and can fill with water"),
    "bog": ("predominantly precipitation-fed", "typically acidic and nutrient-poor conditions"),
    "raindrop": ("sediment surface exposed to air during rainfall", "soft sediment records impacts and later burial/preservation retains them"),
    "dam_downstream": ("reservoir reduces downstream sediment supply", "competent releases can cause net erosion or incision; bank erosion is optional"),
    "capillary": ("zone above the water table", "capillary forces draw water into small pores"),
    "lake_effect": ("cold air acquires heat and moisture over relatively warm ice-free water", "instability/ascent and condensation can produce enhanced downwind precipitation"),
    "pointbar": ("inside of the meander bend", "sediment deposition"),
    "braided": ("multiple interweaving channels around mobile bars", "abundant sediment supply relative to transport capacity or erodible banks"),
    "do_decay": ("microbial decomposition of organic material", "respiration consumes dissolved oxygen, increasing oxygen demand"),
    "impervious": ("reduced infiltration", "increased surface runoff for comparable rainfall"),
    "karst_vulnerable": ("rapid connection through sinkholes/conduits to groundwater or springs", "limited filtration or short travel time leaves less attenuation opportunity"),
    "turnover": ("surface cooling reduces the density contrast in a dimictic lake", "wind can mix water through the weakened stratification"),
    "fen": ("fen receives mineral-bearing groundwater or surface inflow", "rain-fed bog has lower mineral inputs; pH is variable and not a fixed required value"),
    "crossbed": ("migration of dunes or bars deposits inclined foresets", "foreset dip can indicate downstream paleoflow under the stated river interpretation"),
    "nonpoint": ("valid diffuse example such as runoff from many farm fields", "spread-out source rather than a discrete outfall"),
    "continentality": ("inland location can alter ocean-moisture access or seasonal temperature", "a justified consequence for precipitation or evapotranspiration without claiming distance uniquely sets supply"),
    "levee": ("overbank flow slows outside the channel", "relatively coarse sediment deposits near the bank"),
    "channelise": ("shorter or smoother flow path increases routing speed", "flood wave can arrive downstream sooner with less attenuation"),
    "intrusion": ("saltwater intrusion", "lower freshwater head allows saline water to move inland or toward a pumped well"),
    "eutrophic": ("nitrogen", "phosphorus"),
    "marsh_swamp": ("swamp dominated by woody trees/shrubs", "marsh dominated by herbaceous or soft-stemmed vegetation"),
    "paleochannel": ("preserved former river or stream course", "valid supporting evidence, such as channel-shaped erosion and contrasting fill"),
    "road_salt": ("dissolved ions, chloride, or conductance increase", "a valid freshwater water-quality or organism consequence, without claiming conductance uniquely proves road salt"),
}


def use_written_responses(items: list[dict]) -> None:
    figure_conversions = 0
    for item in items:
        if item["question_type"] != "single_choice":
            continue
        cid = item["ask"]
        concept = item["kind"] == "concept" and cid in PROMPTS
        figure = (item.get("scenario") and figure_conversions < 4
                  and cid in {"shadow", "ai_class", "trunk", "label_order", "flow_dir",
                              "thermo_layer", "peak_month", "dried", "waning"})
        if not concept and not figure:
            continue
        original = item["key_text"]
        if concept:
            stem, synonyms = PROMPTS[cid]
            item["stem"] = stem
            reference = REFERENCES.get(cid, original)
        else:
            synonyms = [str(item["key_value"])]
            reference = original
            figure_conversions += 1
        criteria = CRITERIA.get(cid)
        rubric = (f"Maximum {item['points']:g} points. Accept scientifically equivalent wording. Reference: {reference}. ")
        if criteria and concept:
            rubric += f"Award 1 point for {criteria[0]}; award 1 point for {criteria[1]}. Score each element independently; zero if neither is correct."
        elif figure:
            rubric += "Award 2 points for the correct identification (a correct label alone is sufficient). Award 1 point for a correct relevant figure reading or method with an incomplete or erroneous final label. Zero for an unsupported wrong identification."
        else:
            rubric += "Award 2 points for the correct identification or equivalent term; zero for another identification."
        item.update(question_type="short_answer", choices=[], correct_index=None,
                    answer=reference, accepted=sorted(set([reference, *synonyms])),
                    response_format="written_identification" if figure or synonyms else "written_explanation",
                    rubric=rubric)
        item["science_source"] = PRIMARY_SOURCES[item["topic"]]
