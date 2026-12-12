"""Computed lesson content for the Dynamic Planet 2027 (Earth's Fresh Waters) course.

The prose of each lesson is drafted by the passage-grounded authoring pipeline
(`scripts/author_course_from_blueprint.py`). Everything NUMERIC or DIAGRAMMATIC is produced
here, in plain Python, from data written down in the lesson module:

  * figures   -- matplotlib drawings of the lesson's own data, saved under
                 app/static/media/dynamic-planet-2027-course/ with a manifest entry
  * worked examples -- every number in every step comes from `derive.py`
  * checkpoints -- the key is computed (or looked up in a vetted table), never asked of a model

`scripts/enrich_fw_course.py` merges these into the drafted lessons; `scripts/gate_fw_checkpoints.py`
then runs every checkpoint through a blind solver and an independent verifier, three rounds,
unanimity required.
"""
