"""Image-aware exact-content critique of severe-storm regional papers; retains dissent."""
from pathlib import Path
import sys
from scripts import review_dp_coach_mocks as review
ROOT=Path(__file__).resolve().parent.parent
review.SPEC_PATH=ROOT/'data/review/meteorology-2027/exams.json'
review.REPORT=review.SPEC_PATH.parent/'review.json'
review.SYSTEM=(
 'Review an original 2027 Science Olympiad Division B METEOROLOGY Severe Weather & Storms regional paper section. '
 'Independently check science, keys, arithmetic, units, level restrictions, displayed evidence, diagram coordinate conventions, ambiguity and partial-credit criteria. '
 'At least HALF the QUESTIONS must actually interpret weather data in maps/graphs/images/charts/tables; merely attaching an irrelevant figure does not qualify. '
 'Each topic section is part of a full paper; the whole profile is provided, but do not pretend to have seen other sections. '
 'Stuve-coordinate profiles have straight temperature coordinates and pressure-power vertical coordinates; the original training plot explicitly omits reference adiabats and only requests direct inversion/moisture reading. '
 'Hodographs connect wind-vector tips, not a storm track. Radar velocity is radial, and low CC alone does not prove a tornado. Synthetic maps are clearly labelled. '
 'Skew-T, LCL, CAPE and rainfall IDF/return-period assessment are State/Nationals ONLY and must not appear on these regional papers. '
 'Visible student content is instructions, stems, choices and actual image pixels. Answers, grading_context, rubrics and scenario_data are PRIVATE and cannot be alleged to leak unless their actual text is student-visible. '
 'All questions are two points: written criteria award one point each, independently; a requested calculation setup can earn credit despite a subsequent arithmetic error. Other numeric fields score the final value in requested units. '
 'Accept equivalent wording, methods and units. Do not award causal credit for merely repeating identification. '
 'Historical case facts are SUPPLIED to students, never memorized: NHC Ian estimates 140 kt peak at 1200 UTC 28 Sep 2022 and 130 kt Cayo Costa landfall at 1905; Helene 120 kt peak at 0000 UTC 27 Sep 2024 and 60 kt inland around 0900. '
 'These exact values were independently read from the NHC post-storm reports linked in source metadata. Recalculate conversions and percentages yourself. '
 'Flag concrete defects separately from optional improvements. Do not treat a correct multiple-choice option as a leak or require every listed topic in one section. '
 'Return JSON {"passed":bool,"errors":[{"position":int,"issue":str,"suggested_fix":str}],"warnings":[str]}. No human SME approval or empirical difficulty certification.\n'
 +(ROOT/'docs/season_2027/manual_scope/meteorology.md').read_text())
if __name__=='__main__':
 import os
 from dotenv import dotenv_values
 for key in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  value=dotenv_values(ROOT/'.env').get(key)
  if value:os.environ[key]=value
 review.main()
