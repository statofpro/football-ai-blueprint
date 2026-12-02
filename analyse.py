"""code/analyse.py: Claude explains each flagged pick in plain words.

Claude never sets or changes the probability. It gets our numbers and writes the reason,
plus the risks a human should check (team news, rotation, weather). Every answer is
checked against a schema before it is saved.
"""
import json

from common import DATA, ask_json, log_run

SPEC = {"summary": str, "risks": list, "confidence_note": str}


def main() -> None:
    flagged = json.loads((DATA / "flagged.json").read_text())
    if not flagged:
        print("nothing flagged, nothing to explain")
        return
    notes = []
    for f in flagged:
        prompt = (f"Match: {f['match']}. Market: {f['side']} {f['line']} {f['market']} at decimal odds {f['odds']}.\n"
                  f"Our model expects {f['expected']} {f['market']} and gives {f['model_p']:.1%}; the price implies "
                  f"{f['implied_p']:.1%}. Do not change these numbers. In plain British English: summarise why the "
                  f"numbers point this way in two sentences, list up to three risks a human should check before "
                  f"betting, and add one sentence on how much a single match can vary.")
        try:
            note = ask_json(prompt, "explain_pick", SPEC)
        except RuntimeError as e:
            print("skipped Claude step:", e)
            log_run("analyse", False, str(e))
            return
        notes.append({**f, **note})
        print(f"{f['match']}: {note['summary']}")
    (DATA / "explained.json").write_text(json.dumps(notes, indent=2))
    log_run("analyse", True, f"{len(notes)} explained")


if __name__ == "__main__":
    main()
