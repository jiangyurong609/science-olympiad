# Roller Coaster B 2027: audit (2026-10-18)

Read-only. Production was queried through the Cloud SQL proxy in a READ ONLY transaction (`scripts/audit_rc_course.py --prod`),
then the proxy was stopped. Nothing was written to production. Student progress is reported only as counts per lesson.

## 1. What production holds for the event

- Event row id 70, slug `roller-coaster-b-2027`, division B, season 2027, `season_status = current`, **`modality = 'written'`**
  (wrong: the 2027 manual describes no written test; not changed, owner's call).
- Course id 8 (`review_required`), 5 units, 11 `skills`, 12 concepts, 35 event sources. No practice sets. No exams.
- 12 lessons, all `published` + `unreviewed_practice` at version 1: 11 authored lessons (sequence 10-110) and one video lesson (9000).

| seq | slug | blocks | checkpoints | completed by |
|---|---|---|---|---|
| 10 | reading-the-scoring-function | 11 | 4 | 1 student |
| 20 | constraints-and-legality | 8 | 3 | 1 student |
| 30 | potential-to-kinetic-energy | 11 | 4 | 1 student |
| 40 | friction-and-rolling-resistance | 11 | 4 | |
| 50 | rolling-spheres-and-inertia | 11 | 4 | |
| 60 | controlling-run-time | 11 | 4 | |
| 70 | tunable-design-and-calibration | 9 | 3 | |
| 80 | loop-physics-and-geometry | 10 | 3 | |
| 90 | elevators-levers-and-pulleys | 12 | 4 | |
| 100 | construction-and-stopping | 10 | 4 | |
| 110 | testing-programme-and-competition-day | 10 | 4 | |
| 9000 | video-835 (Roller Coaster energy, timing, rule-ready engineering) | 12 | 4 | |

The student's three completed lessons are the first three. Local dev DB: event 70 and a course shell exist, zero lessons.

### Defects found in the live lessons (report only, not changed)

1. **They never state the scoring formula or the envelope.** `reading-the-scoring-function` says the evidence "does not state the scoring
   formula or define size, time, elevator, and loop terms"; `constraints-and-legality` says a size envelope, impound procedure and
   visibility requirement "cannot be verified". All three are in rules 3.b, 3.c, 4.a, 5.c-5.g. A student who finished these learned none of the score.
2. **`potential-to-kinetic-energy` teaches v = sqrt(2gh) for a sphere.** That is the speed of a sliding or falling object. A solid
   sphere that rolls reaches sqrt(10gh/7), 84.5 percent of that. The lesson also says a path "can have the same endpoint speed but different travel times" correctly but never corrects the formula for rolling.
3. `loop-physics-and-geometry` says the supplied material does not define the point of intersection or how loop height is measured (rules 3.k, 3.k.iii define both).
4. No lesson states: Size/Time/Elevator/Loop point values, best of two runs, tiers, tie-breakers, target-time range and steps, the 8 minutes, the pencil release, the median of three timekeepers, what ends timing, minimum loop height, g-loads, rolling-resistance numbers, calibration arithmetic, a build-log analysis.

## 2. Rules facts verified against the 2027 manual (`~/Downloads/Science_Olympiad_Div_B_Rules_2027_for_Web_Secured.pdf`, event section pp. B45-B48; extract in `docs/season_2027/manual_scope/roller-coaster.md`)

| memory claim | verdict | rule |
|---|---|---|
| no written test, pure build | **confirmed** (no written component in rules 1-6; 2.f only requires answering questions about your own device) | 1, 2.f |
| score = Size + Time + Elevator + Loop | confirmed | 5.c |
| size rewards a smaller device | confirmed: (60 - H) + (30 - W) + (80 - L) cm, to 0.1 cm; 1 point per cm of any dimension | 5.d |
| time rewards hitting a target revealed on the day | confirmed, with detail memory missed: 5 points per FULL second up to the target, minus 5 per full second past it; zero if the ball does not finish; target 30-60 s in 5/2/1 s steps (Regional/State/National) revealed just before set-up | 4.c, 5.e, 4.k |
| device must be tunable | consistent: only adjustments of 4.e (modify track, add/remove track, swap ball, leveling) may change between runs; Start/Finish lines fixed | 4.e, 3.g |

Omitted by memory: **best of two runs counts** (5.b); tiers (5.h); tie-breakers Loop, Size, Time, longest time (5.i); Elevator 50 per type, max two types, each scores once (5.f, 3.j.v);
Loop 3 per whole cm (5.g); 8 minutes with unlimited practice runs and up to two scorable runs (4.d); median of three timekeepers (4.i); timing ends at the first of finish,
twice the target, leaving the device, or a 3 second stall (4.j); height measured at the end of each run (4.l). Window effect (computed, plain reading of "full second"): a run from the
target to one second past it scores the maximum 5 x target; a run just under scores 5 less.

Rule oddities listed, not asserted, in `data/review/rc-course-2027/contested_facts.json`: "full second" reading, the word "Height" in 4.k, which IMA 3.j.i means, oversize handling, tier ranking,
which run feeds tie-breakers, the Elevator's energy source, loop geometry, rails model, timing precision.

## 3. Coverage before and after

"Before" = text of the 12 live lessons searched for each requirement; "after" = the new rc-* course (lesson in brackets).

| requirement | before | after |
|---|---|---|
| Size Score formula (5.d) | no | yes [rc-score-size] |
| Time bonus and penalty (5.e) | no | yes [rc-score-time] |
| Elevator 50 per type (5.f) | no | yes [rc-score-elevator-loop] |
| Loop 3 per whole cm (5.g) | no | yes [rc-score-elevator-loop] |
| Run Score, best of two (5.b, 5.c) | no | yes [rc-score-run-score] |
| Tiers, tie-breakers (5.h, 5.i) | no | yes [rc-score-tradeoffs-tiebreaks] |
| Envelope, ball, release, lines (3.b-3.g) | envelope only, as "unverifiable" | yes [rc-build-envelope-and-ball] |
| Gravity only, banned parts (3.e, 3.i) | partial | yes [rc-build-gravity-only-banned] |
| Safety, inspection, Building Policy (2.c-2.f, 6.g) | goggles only | yes [rc-build-safety-inspection] |
| Target time range and steps (4.c) | no | yes [rc-tune-target-and-path-length, rc-score-time] |
| Competition day, 8 minutes, runs (4.a-4.n) | no | yes [rc-comp-day-timeline, rc-comp-run-strategy] |
| PE/KE and conservation | yes (qualitative) | yes, computed [rc-physics-energy] |
| Rolling ball (sqrt(10gh/7), 5/7 acceleration) | no (wrong formula) | yes [rc-physics-rolling-ball] |
| Friction and rolling resistance | qualitative | yes, computed [rc-physics-friction-losses] |
| Slope, time on a slope, path length | qualitative | yes [rc-physics-slopes-time] |
| Track geometry, rails, banking, joints | no | yes [rc-physics-track-geometry] |
| Loop minimum height | no (formula without the energy condition) | yes [rc-physics-loop-min-height] |
| Centripetal force, g-loads | partial | yes [rc-physics-forces-g] |
| Levers, IMA, Elevators | yes (generic) | yes, computed, with rule requirements [rc-physics-simple-machines, rc-elevator-design] |
| Tuning knobs, calibration, repeatability | qualitative | yes, computed [rc-tune-adjustable-parameters, rc-tune-calibration-table, rc-tune-repeatability] |
| Design process, materials, stop, troubleshooting | partial | yes [rc-design-process, rc-build-materials-techniques, rc-build-stop-and-finish, rc-troubleshooting] |
| Build log lab, capstone | no | yes [rc-lab-build-log-analysis, rc-capstone-design-review] |
