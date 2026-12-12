"""Readings of the 2027 Roller Coaster B rules (and physics modelling choices) the course does NOT assert.

Each entry says what is uncertain, the reading the course uses where it must use one (stated as a reading, never as a
rule), and what a human expert (an Event Supervisor or a physics teacher) should confirm. `forbidden` are regular
expressions that must not appear in any served lesson text or practice/exam item: they are phrasings that would
state the uncertain thing as settled. tests/test_rc_course_2027.py enforces it.
"""
from __future__ import annotations

CANONICAL = [
    {"id": "C1", "topic": "'every full second' in 5.e",
     "uncertainty": "5.e.i and 5.e.ii award points 'for every full second of Run Time'. The manual gives no worked example, so whole seconds completed (round down) is the plain reading; nearest-second rounding is the other.",
     "reading_used": "Lessons call it the plain reading and say to confirm with the Event Supervisor. Every keyed item uses run times where both readings give the same score, or states 'round down' in the stem.",
     "confirm": "An Event Supervisor or the Science Olympiad FAQ.", "forbidden": [r"the manual (says|states) that (a )?run (is )?rounded"]},
    {"id": "C2", "topic": "'Height' score in 4.k",
     "uncertainty": "4.k says a run that does not finish 'will still receive scores for the Height, Elevator(s), and Loop', but the Run Score (5.c) has Size, Time, Elevator and Loop. No Height score is defined.",
     "reading_used": "Read as the Size Score; flagged, not asserted.", "confirm": "Event Supervisor or the rules clarification.", "forbidden": [r"Height Score (of|is|=) ?\d"]},
    {"id": "C3", "topic": "Which IMA must be below 1 (3.j.i)",
     "uncertainty": "'with an IMA of less than 1' may modify the whole lever-plus-machine combination or only the wheel-and-axle / pulley. A second-class lever alone always has IMA above 1.",
     "reading_used": "Lessons teach IMA arithmetic (the compound IMA is the product of the parts) and never say which reading an Event Supervisor applies.", "confirm": "Event Supervisor.",
     "forbidden": [r"the Event Supervisor (will|must) (measure|check|accept) the (combined )?IMA"]},
    {"id": "C4", "topic": "An oversize device",
     "uncertainty": "3.b makes an oversize device a construction violation (Tier 2 under 5.h.ii). The manual defines no negative or reduced Size Score.",
     "reading_used": "The calculator refuses an oversize device instead of computing through it.", "confirm": "Event Supervisor.", "forbidden": [r"negative Size Score"]},
    {"id": "C5", "topic": "How the tiers rank",
     "uncertainty": "5.h lists Tier 1, 2 and 3 without saying how they rank against each other in this event's text.", "reading_used": "Lessons describe what each tier is and do not rank them.",
     "confirm": "General Science Olympiad tier policy / Event Supervisor.", "forbidden": [r"Tier 1 (always )?(beats|ranks above)"]},
    {"id": "C6", "topic": "Which run feeds the 5.i tie-breakers",
     "uncertainty": "5.b uses the higher Run Score, but 5.i does not say which run's Loop, Size and Time Scores break a tie when the two runs differ.",
     "reading_used": "Keyed tie-break items give each team one counted run.", "confirm": "Event Supervisor.", "forbidden": []},
    {"id": "C7", "topic": "Energy source of an Elevator and counterweights",
     "uncertainty": "3.e allows only the ball's gravitational potential energy 'with the exception of the simple machines required for the Elevators'; 3.j.ii allows counterweights; 4.h forbids touching the device during a run. The manual does not say how a counterweight is set before the run or what drives the lift.",
     "reading_used": "Lessons only do energy bookkeeping and never decide a design is legal.", "confirm": "Event Supervisor.", "forbidden": [r"a counterweight (may|can) be (raised|loaded|set) by hand"]},
    {"id": "C8", "topic": "Loop geometry",
     "uncertainty": "Loop height is POI to the highest inside point (3.k.iii), which equals 2R only for a circular loop whose POI is at the bottom.", "reading_used": "Worked loop examples say so.",
     "confirm": "Physics teacher / Event Supervisor.", "forbidden": [r"every loop is 2R"]},
    {"id": "C9", "topic": "Ball on two rails",
     "uncertainty": "The effective-rolling-radius model rho = sqrt(r^2 - (d/2)^2) is the standard marble-on-rails model. It ignores rail thickness and slip, and the course does not claim its numbers match a real track.",
     "reading_used": "Presented as a model to check by timing runs.", "confirm": "Physics teacher; test on a real track.", "forbidden": [r"rails always slow the ball by"]},
    {"id": "C10", "topic": "Height after the run with an Elevator",
     "uncertainty": "4.l measures the height at the end of each scorable run; whether an Elevator's final position counts toward that height (with 3.b) is our inference, not a stated rule.",
     "reading_used": "Labelled as an inference where used.", "confirm": "Event Supervisor.", "forbidden": []},
    {"id": "C11", "topic": "How an IMA is measured",
     "uncertainty": "The manual does not say how an Event Supervisor measures or verifies an IMA.", "reading_used": "Lessons teach the definition (effort distance / load distance) only.",
     "confirm": "Event Supervisor.", "forbidden": []},
    {"id": "C12", "topic": "Timing precision",
     "uncertainty": "4.i records the Run Time 'to the precision of the timing device used'; the device precision is not stated.", "reading_used": "Examples use tenths of a second.",
     "confirm": "Event Supervisor.", "forbidden": []},
    {"id": "C13", "topic": "Ball mass and maximum diameter",
     "uncertainty": "3.c sets only a minimum diameter (1 cm) and visibility; no maximum size or mass is stated.", "reading_used": "Lessons state the minimum only.", "confirm": "Event Supervisor.",
     "forbidden": [r"maximum ball (diameter|mass) is"]},
    {"id": "C15", "topic": "Real rolling-resistance values",
     "uncertainty": "No lesson claims a measured rolling-resistance coefficient, friction value or ball mass for any real material; every such number is a hypothetical input.",
     "reading_used": "All such constants are introduced with 'suppose' or 'for example'.", "confirm": "Measure on the team's own track.",
     "forbidden": [r"Crr (of|is) (about )?0\.0\d+ for (steel|glass|plastic|wood|foam)"]},
]
