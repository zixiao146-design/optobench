"""Verify that pre-freeze Qold/Qextra calibration used the final wire prompts and the first recorded replies."""
from ..allocation import public_split
from ..common import STATE, read_json, json_digest
from ..packet import packet, ORIGINAL
from ..trial import prepare, quality


def verify():
    checked = 0
    for seed, rec in public_split("modelcal"):
        _, fit, s, cv, _, _, _ = prepare(seed, rec)
        order = tuple(reversed(ORIGINAL)) if rec["reverse"] else ORIGINAL
        folder = STATE / "modelcal" / rec["group"]
        for arm in ("Qold", "Qextra"):
            request = packet(s.start, s.history, fit, arm[1:].lower(), order, cv)
            intent = read_json(folder / (arm + ".intent.json"))
            assert json_digest(request) == intent["sha256"] and request == intent["request"]
            raw = read_json(folder / (arm + ".json"))
            assert raw["sha256"] == intent["sha256"]
            stored = read_json(folder / "group.json")["arms"][arm]["score"]
            try:
                answer = quality(raw)[0]
            except (KeyError, TypeError, ValueError):
                assert not stored["valid"]
            else:
                assert (answer["p_under"], answer["verdict"], answer["model"]) == (stored["p"], stored["verdict"], stored["model"])
            checked += 1
    return {"groups":checked//2, "calibration_intents_and_scores":checked}


if __name__ == "__main__":
    print(verify())
