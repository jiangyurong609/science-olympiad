"""Corrections from the independent October 23 science review.

Apply to teaching blocks while retaining historical checkpoint IDs and keys.
Stored lesson versions retain the original text for existing student work.
"""
from __future__ import annotations


def correct_teaching(slug: str, blocks: list[dict]) -> None:
    reviewed = {
        "fw-hydraulic-head-darcy": "Connect gradient, conductivity, and flux",
        "fw-sediment-properties": "Grain size: use diameter and the Wentworth class",
        "fw-paleochannels-preserved-deposits": "Key points",
        "fw-sediment-transport": "Locate a particle in the flow",
        "fw-karst-hydrology": "Time a dye trace",
        "fw-water-pollution-quality-treatment": "Read water-quality indicators",
    }
    for block in blocks:
        heading = block.get("heading")
        if reviewed.get(slug) == heading:
            block["science_correction"] = "independent-review-2026-10-23"
        if slug == "fw-hydraulic-head-darcy" and heading == "Connect gradient, conductivity, and flux":
            block["cards"][2]["detail"] = (
                "No total hydraulic-head gradient means no Darcy flow in this saturated-flow model. "
                "Hydraulic head includes elevation and pressure head. In hydrostatic equilibrium, "
                "the pressure gradient balances gravity; pressure need not be constant.")
            block["scientific_sources"] = ["https://pubs.usgs.gov/circ/circ1186/html/gen_facts.html"]
        elif slug == "fw-sediment-properties" and heading == "Grain size: use diameter and the Wentworth class":
            block["cards"] = [
                {"name": name, "cue": cue, "detail": detail} for name, cue, detail in [
                    ("Boulder", "256 mm and larger", "Use the lower boundary inclusively throughout this table."),
                    ("Cobble", "64 mm to less than 256 mm", "A coarse gravel size class."),
                    ("Pebble", "4 mm to less than 64 mm", "Gravel also includes granules, cobbles and boulders."),
                    ("Granule", "2 mm to less than 4 mm", "The finest gravel class; do not omit it between sand and pebbles."),
                    ("Sand", "0.0625 mm to less than 2 mm", "0.0625 mm = 62.5 micrometers."),
                    ("Silt", "1/256 mm to less than 1/16 mm", "About 3.90625 to less than 62.5 micrometers."),
                    ("Clay", "Smaller than 1/256 mm", "Smaller than about 3.9 micrometers; no 0.98-micrometer lower cutoff."),
                ]]
        elif slug == "fw-paleochannels-preserved-deposits" and heading == "Key points":
            block["points"] = [
                ("In a typical glacial lake, a varve pairs relatively light melt-season silt/sand with "
                 "darker non-melt-season fine clay. Seasonal composition and colors vary in other lakes. "
                 "Establish that a couplet is annual before using it to count years.")
                if p.startswith("Classic varves") else p for p in block["points"]]
            block["points"][1] = "Channel migration, meander cutoff, avulsion, stream capture, or other abandonment processes can preserve a former river course as a paleochannel."
            block["points"][3] = "Lacustrine deposits form in lakes. Quiet, undisturbed deeper-water settings may preserve fine, sorted, laminated sediment; shoreline, deltaic, mass-flow or biologically disturbed lake deposits can look very different."
            block["scientific_sources"] = ["https://varves.as.tufts.edu/Geology/varves.asp.html"]
        elif slug == "fw-sediment-transport" and heading == "Locate a particle in the flow":
            block["steps"][0] = {"label": "1. Compare settling with turbulent mixing", "detail": "Particle size and density affect settling. Flow depth, speed, bed shear and turbulence affect entrainment and mixing. No single upward-velocity threshold defines every transport mode."}
            block["steps"][1] = {"label": "2. Identify bed-load transport", "detail": "Bed load moves near and in frequent contact with the bed by rolling, sliding or saltation. A grain can switch between bed load and suspension as flow changes."}
            block["steps"][2] = {"label": "3. Identify suspended transport", "detail": "Turbulent mixing can offset settling over time, carrying particles within the water column. A particle's instantaneous height or zero mean vertical motion does not by itself define suspension."}
            block["steps"][3]["detail"] = (
                "Turbulence can keep particles suspended against settling. Bed load versus suspended load "
                "describes transport mode. Wash load instead describes sediment sizes poorly represented "
                "in the channel bed, supplied mainly from upstream or the catchment and generally carried "
                "in suspension. Height in the flow alone does not identify wash load.")
            block["scientific_sources"] = ["https://pubs.usgs.gov/of/2001/0050/report.pdf"]
        elif slug == "fw-karst-hydrology" and heading == "Time a dye trace":
            block["scientific_sources"] = ["https://pubs.usgs.gov/wri/2002/4174/les_tracing.html"]
            block["computed"]["additional_results"] = {"apparent_peak_speed_m_per_hour": 200,
                "apparent_detection_speed_lower_m_per_hour": 250,
                "apparent_detection_speed_upper_exclusive_m_per_hour": "4000/12"}
            block["prompt"] = (
                "Dye is injected into a swallow hole and sampled every 4 hours at a spring 4.0 km away "
                "in a straight line. The 12-hour sample is negative; the first positive sample is at "
                "16 hours and the observed concentration peak is at 20 hours. Calculate apparent "
                "straight-line speeds from these observations and explain their limitations.")
            block["steps"] = [
                "Convert the straight-line separation: 4.0 km = 4,000 m. Apparent speed is this separation divided by an observed travel time.",
                "First detection gives 4,000/16 = 250 m/h. Detection onset is after 12 h and by 16 h at this sampling resolution, so the apparent onset speed is at least 250 and strictly less than 4,000/12 m/h (about 333.3 m/h), assuming the dye was detectable when sampled.",
                "The observed concentration peak gives an apparent straight-line speed of 4,000/20 = 200 m/h. A sampled peak need not be the exact peak or the mean water age.",
                "The actual conduit path can be longer than the straight-line separation; neither number measures a unique local groundwater velocity. Compare speeds only with these definitions and limitations stated.",
                "Rapid detection indicates a short warning time at the sampled spring. It does not measure contaminant attenuation, which also depends on chemical properties, dilution and exchange with surrounding rock; it does not prove a unique flow path.",
            ]
        elif slug == "fw-water-pollution-quality-treatment" and heading == "Read water-quality indicators":
            block["cards"][1]["detail"] = (
                "Coliforms are used as contamination indicators. Most indicator organisms are not the "
                "target pathogens, but indicator status does not mean every member is harmless: some "
                "E. coli strains cause illness. E. coli can indicate fecal contamination and possible "
                "pathogens; total coliforms alone are not specific proof of fecal origin.")
            block["scientific_sources"] = ["https://www.epa.gov/system/files/documents/2021-07/parameter-factsheet_e.-coli.pdf"]
