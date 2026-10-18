"""The 2027 Roller Coaster B rules, section by section, as verbatim quotes.

Every entry is `section id -> (verbatim quote, plain-language gloss)`. tests/test_rc_course_2027.py checks
each quote is a substring of docs/season_2027/manual_scope/roller-coaster.md (whitespace and dash
normalised), so a lesson can cite a section and know the wording is real. The gloss is ours, not the manual's.
Section ids follow the manual: "3.j.i.1" is 3.j.i (1).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RULES_FILE = ROOT / "docs" / "season_2027" / "manual_scope" / "roller-coaster.md"

# Target-time constants and score weights straight from the manual (section in the comment).
ENVELOPE_H_T, ENVELOPE_W_T, ENVELOPE_L_T = 600, 300, 800    # tenths of cm: 60.0 high, 30.0 wide, 80.0 long (3.b, 5.d)
TIME_POINTS_PER_SECOND = 5                                   # 5.e.i, 5.e.ii
ELEVATOR_POINTS = 50                                         # 5.f
LOOP_POINTS_PER_CM = 3                                       # 5.g
SETUP_SECONDS = 8 * 60                                       # 4.d
MAX_SCORABLE_RUNS = 2                                        # 4.d
TARGET_RANGE_S = (30, 60)                                    # 4.c
TARGET_STEP_S = {"Regional": 5, "State": 2, "National": 1}   # 4.c
MIN_BALL_DIAMETER_CM = 1                                     # 3.c
ELEVATOR_MIN_LIFT_CM = 10                                    # 3.j.i
STALL_SECONDS = 3                                            # 4.j.iv

RULES: dict[str, tuple[str, str]] = {
    "1": ("teams design, build, and test a Roller Coaster track to guide a ball/sphere that uses gravitational potential energy as its means of propulsion to travel as close as possible to a Target Time",
          "A build event: a gravity-driven ball track scored on how close its run time is to a Target Time."),
    "2.a": ("Participants must bring and impound one Roller Coaster (a track that guides a ball/sphere), at least one ball/sphere, non-electronic tools, and spare parts before the start of the competition",
            "One track, at least one ball, non-electronic tools and spare parts are impounded."),
    "2.b": ("Participants may bring and impound additional balls/spheres, but only one will be used during a given run",
            "Extra balls are allowed; one ball per run."),
    "2.c": ("Participants must properly wear eye protection at all times",
            "Eye protection is worn at all times."),
    "2.d": ("The Event Supervisor will provide an unsharpened #2 pencil with an unused eraser, all measurement tools for scoring purposes, and timers",
            "The supervisor supplies the pencil, the measuring tools and the timers."),
    "2.e": ("If the device is deemed unsafe, it will not be allowed to run until safety concerns are resolved to the Event Supervisor",
            "An unsafe device does not run until the supervisor is satisfied."),
    "2.f": ("Participants must be able to answer questions regarding the design, construction, and operation of the device per the Building Policy",
            "Participants must be able to answer questions about the design, construction and operation of the device."),
    "3.a": ("The Roller Coaster must be designed so that a single ball/sphere will travel from a Start Line to a Finish Line in as close to the given Target Time as possible",
            "One ball travels from the Start Line to the Finish Line; the goal is the Target Time."),
    "3.b": ("the device, excluding the ball/sphere, must be no larger than 30.0 cm wide x 80.0 cm long x 60.0 cm high sitting flat",
            "Envelope: 30.0 cm wide, 80.0 cm long, 60.0 cm high, at all times."),
    "3.c": ("The ball/sphere must be at least 1 cm in diameter and must remain visible at all times",
            "Ball diameter at least 1 cm; the ball stays visible."),
    "3.d": ("The ball/sphere must be held in the ready-to-run position by an unsharpened #2 pencil held only in the participant",
            "The supervisor's pencil holds the ball; it is held only in the participant's hand."),
    "3.e": ("The ball/sphere must travel using only its own gravitational potential energy available at the ready-to-run position with the exception of the simple machines required for the Elevators",
            "Gravity only, apart from the simple machines of the Elevators."),
    "3.e.stored": ("No added energy by use of stored potential energy is allowed (e.g., no springs, rubber bands, etc.)",
                   "No springs, rubber bands or other stored energy."),
    "3.f": ("There must be exactly one clearly labeled Start Line and one clearly labeled Finish Line running perpendicular to the direction of ball/sphere travel on the track designated before the Target Time is released",
            "Exactly one labelled Start Line and one labelled Finish Line, set before the Target Time is released."),
    "3.g": ("The relative positions of the Start Line and the Finish Line must not change after impound",
            "The lines' relative positions are fixed after impound."),
    "3.h": ("The device must include a mechanism that safely stops the ball/sphere after it crosses the Finish Line",
            "A mechanism stops the ball safely after the Finish Line."),
    "3.i": ("Magnets, electrical, and electronic devices may not be used for any part of the Roller Coaster",
            "No magnets, electrical or electronic parts."),
    "3.j": ("Up to 2 distinct types of clearly labeled Elevators may be included to earn points",
            "Up to two labelled Elevator types."),
    "3.j.i.1": ("Type 1: A first-class lever combined with a wheel and axle with an IMA of less than 1 must raise the ball/sphere vertically at least 10 cm",
                "Type 1 Elevator: first-class lever + wheel and axle, IMA less than 1, lifts the ball at least 10 cm vertically."),
    "3.j.i.2": ("Type 2: A second-class lever combined with a pulley with an IMA of less than 1 must raise the ball/sphere vertically at least 10 cm",
                "Type 2 Elevator: second-class lever + pulley, IMA less than 1, lifts the ball at least 10 cm vertically."),
    "3.j.ii": ("Counterweights are allowed in the operation of the elevator", "Counterweights are allowed."),
    "3.j.iii": ("Parts of the track can be reused by the ball/sphere after being lifted vertically",
                "Track sections may be reused after a lift."),
    "3.j.iv": ("Gates/barriers may be activated/put in place as part of Elevator actions",
               "Gates and barriers may be part of an Elevator action."),
    "3.j.v": ("Each type of Elevator may earn points only once", "Each Elevator type scores once."),
    "3.k": ("A Loop is defined as a continuously concave section of track which appears to self-intersect at a Point of Intersection (POI)",
            "A Loop: continuously concave track that appears to cross itself at the POI."),
    "3.k.i": ("The Loop begins and ends when the ball/sphere reaches the POI", "The Loop runs from the POI back to the POI."),
    "3.k.ii": ("The track must not be fully enclosed at any point in the Loop", "The loop track is not fully enclosed."),
    "3.k.iii": ("The height of the Loop is defined as the vertical distance from the POI to the highest inside point of the Loop",
                "Loop height = vertical distance from the POI to the highest inside point."),
    "3.k.iv": ("The measurement from the POI to the highest inside point of the Loop must be clearly labeled for the Loop to count for points",
               "The loop height must be labelled to count."),
    "3.k.v": ("The two sections of track at the POI must touch and have a clearly labeled point that the Event Supervisor can measure from",
              "The two track sections touch at a labelled POI."),
    "3.k.vi": ("The ball/sphere must remain in contact with the track as it traverses the Loop. When the ball/sphere is in contact with the highest point of the Loop, the ball/sphere must be completely unsupported from below",
               "Contact all the way round; at the top the ball hangs on the track, unsupported from below."),
    "4.a": ("The Roller Coaster, ball(s)/sphere(s), tools, spare parts, and data/notes must be impounded",
            "Everything, including data and notes, is impounded."),
    "4.b": ("Once the participants enter the event area to compete, they must not leave the area or receive outside assistance, materials, or communications",
            "No leaving and no outside help once competing."),
    "4.c": ("The exact Target Time is between 30 s and 60 s (in 5 s intervals for Regional, 2 s intervals for State, and 1 s intervals for National tournaments) and will be chosen by the Event Supervisor",
            "Target Time 30 to 60 s; steps of 5 s (Regional), 2 s (State) or 1 s (National)."),
    "4.c.reveal": ("will be revealed just before the team sets up the device",
                   "The Target Time is revealed just before set-up."),
    "4.d": ("teams will be given 8 minutes to set up their Roller Coaster and complete up to two scorable runs. Participants may make as many practice runs as they want during the 8 minutes",
            "8 minutes: set-up, any number of practice runs, up to two scorable runs."),
    "4.e": ("Participants may adjust their Roller Coaster (e.g., modify the track, add/remove parts of track, swap the ball/sphere, leveling) before each run. They are not allowed to change the start and finish lines",
            "Adjustments before each run are allowed; the lines cannot change."),
    "4.f": ("Time used by the Event Supervisor for measuring will not be included in the 8 minutes. A scorable run that begins before the end of the 8-minute time period will be allowed to run to completion",
            "Measuring time is not counted; a run begun in time finishes."),
    "4.g": ("the participants must place the Event Supervisor provided #2 pencil on the Start Line of the device. The ball/sphere must be placed completely behind the Start Line",
            "Pencil on the Start Line; the ball completely behind it."),
    "4.h": ("A scorable run must be declared prior to the start of a run. Participants may not touch the device during a scorable run",
            "Declare the scorable run first; no touching during it."),
    "4.i": ("Three timekeepers are suggested to be used with the median time recorded as the Run Time, in seconds to the precision of the timing device used",
            "Three timekeepers suggested; the median is the Run Time."),
    "4.i.go": ("The Event Supervisor will then count aloud",
               "The supervisor counts down to Go."),
    "4.j": ("On the word \"Go\", the pencil is removed and timing begins",
            "Go: the pencil comes off, timing starts."),
    "4.j.i": ("The ball/sphere completely crosses the Finish Line", "Timing ends when the ball completely crosses the Finish Line."),
    "4.j.ii": ("Twice the Target Time has elapsed since the word \"Go\"", "...or twice the Target Time has elapsed."),
    "4.j.iii": ("The ball/sphere travels outside the boundary of the device", "...or the ball leaves the device."),
    "4.j.iv": ("The ball/sphere stops moving. The ball/sphere may pause briefly, but timing stops if movement does not begin within 3 seconds",
               "...or the ball has not begun to move again within 3 seconds."),
    "4.k": ("If the ball/sphere fails to cross the Finish Line on a scorable run, that run will have a Time Score of Zero",
            "No finish, no Time Score; the other components still count."),
    "4.k.tb": ("with the longer time being preferred", "The time of an unfinished run is a last tie-breaker; longer is better."),
    "4.k.partial": ("Only the Elevator(s) and Loop that are successful before timing stops may receive their respective points",
                    "Only Elevators and Loops completed before timing stops score."),
    "4.l": ("height will be measured at the conclusion of each scorable run", "Height is measured at the end of each scorable run."),
    "4.m": ("The Event Supervisor will review with teams the data recorded on their scoresheet", "The supervisor reviews the scoresheet with you."),
    "4.n": ("Teams filing appeals must leave all impounded materials with the Event Supervisor", "Appeals: leave impounded materials."),
    "5.a": ("High Score wins", "High score wins."),
    "5.b": ("The higher of the 2 Run Scores is used as the Final Score", "Final Score = the better of two Run Scores."),
    "5.c": ("Run Score = Size Score + Time Score + Elevator Score + Loop Score", "Run Score is the sum of four parts."),
    "5.d": ("Size Score = (60 - Roller Coaster height) + (30 – Roller Coaster width) + (80 - Roller Coaster length)",
            "Size Score: 60 - height, plus 30 - width, plus 80 - length (cm)."),
    "5.d.tenths": ("The Roller Coaster height/width/length is measured in 0.1 cm increments", "Measured to 0.1 cm."),
    "5.e": ("Time Score = Time Bonus - Time Penalty", "Time Score = Bonus - Penalty."),
    "5.e.i": ("Time Bonus = 5 points for every full second of Run Time up to the Target Time",
              "Bonus: 5 points per full second of Run Time, up to the Target Time."),
    "5.e.ii": ("Time Penalty = 5 points for every full second of Run Time past the Target Time up to the 2 x the Target Time",
               "Penalty: 5 points per full second past the Target Time."),
    "5.f": ("Elevator Score = 50 points for each first successful use of each type of Elevator",
            "50 points per Elevator type, first successful use."),
    "5.f.cond": ("Points are only awarded if the ball/sphere successfully reaches the track at the top of the Elevator, fulfills all requirements in (3.j.), and continues traveling on the track",
                 "The ball must reach the track at the top and keep travelling."),
    "5.g": ("Loop Score = 3 points for each whole cm of the height of the Loop, measured vertically from the POI to the highest inner point of the Loop",
            "Loop Score: 3 points per whole cm of loop height."),
    "5.g.cond": ("Points are only awarded if the ball/sphere successfully completes the", "The loop must be completed."),
    "5.h.i": ("Tier 1: A run with no violations", "Tier 1: no violations."),
    "5.h.ii": ("Tier 2: A run with any construction or competition violations", "Tier 2: a run with any construction or competition violation."),
    "5.h.iii": ("Tier 3: A team with a Roller Coaster or ball/sphere not impounded during the impound period", "Tier 3: not impounded."),
    "5.h.iv": ("Participation points are awarded to teams who cannot start any run within the 8 minutes or have unresolved safety issues",
               "Participation points only: no run started in 8 minutes or unresolved safety issue."),
    "5.i": ("Ties are broken in this order", "Tie-break order follows."),
    "5.i.i": ("Highest Loop Score", "First tie-break: Loop Score."),
    "5.i.ii": ("Highest Size Score", "Second: Size Score."),
    "5.i.iii": ("Highest Time Score", "Third: Time Score."),
    "5.i.iv": ("The longest time the sphere ran before leaving the device or stopping", "Fourth: longest time before leaving or stopping."),
    "6.b": ("Gravitational Potential Energy: stored energy an object possesses due to its position", "Definition of gravitational potential energy."),
    "6.c": ("Roller Coaster: Track to guide a ball/sphere", "Definition of the Roller Coaster."),
    "6.e": ("Elevator: Device used to lift the Ball/Sphere from a lower level within the Roller Coaster to a higher level in the Roller Coaster",
            "Definition of an Elevator."),
    "6.f": ("The track for the loop may not be enclosed", "Definition of a Loop: the track may not be enclosed."),
    "6.g": ("Materials used must not create a safety concern. If the Track is enclosed, it must be clear",
            "Track materials are safe; an enclosed track is clear."),
}

# Every top-level group the manual has (1 through 6.g): the course must cite each of these at least once.
REQUIRED_CITATIONS = [
    "1", "2.a", "2.b", "2.c", "2.d", "2.e", "2.f",
    "3.a", "3.b", "3.c", "3.d", "3.e", "3.f", "3.g", "3.h", "3.i", "3.j", "3.j.i.1", "3.j.i.2", "3.j.ii", "3.j.iii",
    "3.j.iv", "3.j.v", "3.k", "3.k.iii", "3.k.vi",
    "4.a", "4.b", "4.c", "4.d", "4.e", "4.f", "4.g", "4.h", "4.i", "4.j", "4.k", "4.l", "4.m", "4.n",
    "5.a", "5.b", "5.c", "5.d", "5.e", "5.f", "5.g", "5.h.i", "5.h.ii", "5.h.iii", "5.h.iv", "5.i",
    "6.b", "6.c", "6.e", "6.f", "6.g",
]

_DASH = str.maketrans({"–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"'})


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.translate(_DASH)).strip().casefold()


def rules_text() -> str:
    return normalise(RULES_FILE.read_text())


def quote(section: str) -> str:
    return RULES[section][0]


def gloss(section: str) -> str:
    return RULES[section][1]


def section_label(section: str) -> str:
    """'3.j.i.2' -> '3.j.i (2)'; '3.e.stored' -> '3.e'; '5.h.iii' stays."""
    parts = [p for p in section.split(".") if p not in {"stored", "reveal", "cond", "tenths", "tb", "partial", "go"}]
    if len(parts) == 4 and parts[3].isdigit():
        return f"{parts[0]}.{parts[1]}.{parts[2]} ({parts[3]})"
    return ".".join(parts)
