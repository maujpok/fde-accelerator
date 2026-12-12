import json
import runpy
from pathlib import Path

MAIN_SCRIPT = Path(__file__).resolve().parents[1] / "main.py"


def parse_json_objects(text):
    """Parse several JSON documents printed one after another."""
    decoder = json.JSONDecoder()
    text = text.strip()
    objects, index = [], 0
    while index < len(text):
        obj, index = decoder.raw_decode(text, index)
        objects.append(obj)
        while index < len(text) and text[index].isspace():
            index += 1
    return objects


def test_main_prints_a_classification_for_each_sample_ticket(capsys):
    runpy.run_path(str(MAIN_SCRIPT), run_name="__main__")

    results = parse_json_objects(capsys.readouterr().out)

    assert [(r["ticket_id"], r["category"]) for r in results] == [
        (1, "billing"),
        (2, "technical"),
        (3, "fraud"),
        (4, "general"),
    ]
