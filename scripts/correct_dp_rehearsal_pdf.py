"""Create a corrected 50-minute Week 10 copy, preserving the supplied original."""
from __future__ import annotations

import argparse
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ContentStream, TextStringObject


def correct(source: Path, destination: Path):
    reader = PdfReader(source)
    assert len(reader.pages) == 18, "Unexpected source edition"
    changes = {
        11: {"4. Propose a revised 60-minute allocation without assuming every test has this exact distribution.":
             "4. Propose a revised 50-minute allocation without assuming every test has this exact distribution."},
        14: {"1. Points/minute: groundwater 0.86, basins 1.63, sediment 0.56, lakes 1.00, maps/calculations 0.55, extended":
             "1. Points/minute: groundwater 1.50, basins 2.60, sediment 1.00, lakes 1.71, maps/calculations 1.00, extended",
             "response 0.25.": "response 0.50.",
             "4. Example: quick scan 3 min; secure fast items 20; calculations/maps 14; extended response 10; uncertain/remaining":
             "4. Example: quick scan 3 min; secure fast items 16; calculations/maps 12; extended response 8; uncertain/remaining",
             "8; final verification 5. Adapt to weights and strengths.":
             "6; final verification 5. Adapt to weights and strengths."},
    }
    for index, replacements in changes.items():
        page = reader.pages[index]
        content = ContentStream(page.get_contents(), reader)
        replaced = set()
        for operands, operation in content.operations:
            if operation == b"Tj" and str(operands[0]) in replacements:
                old = str(operands[0])
                operands[0] = TextStringObject(replacements[old])
                replaced.add(old)
        assert replaced == set(replacements), "Source wording changed; inspect before editing"
        if index == 11:
            # The last numeric cell in each row is time. Pin both operation and
            # original value so a different layout cannot edit a points column.
            for op_index, old, new in [(239, "14", "8"), (304, "8", "5"), (369, "16", "9"),
                                       (434, "12", "7"), (499, "20", "11"), (564, "20", "10")]:
                operands, operation = content.operations[op_index]
                assert operation == b"Tj" and str(operands[0]) == old
                operands[0] = TextStringObject(new)
        page.replace_contents(content)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.add_metadata({"/Title": "Dynamic Planet 2027 Week 10 — corrected 50-minute rehearsal",
                         "/Subject": "Timings and corresponding points-per-minute solutions corrected; original source preserved"})
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        writer.write(handle)
    output = PdfReader(destination)
    assert "50-minute allocation" in output.pages[11].extract_text()
    assert "60-minute allocation" not in output.pages[11].extract_text()
    assert "response 0.50" in output.pages[14].extract_text()
    print(f"Created corrected rehearsal: {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    correct(args.source, args.destination)
