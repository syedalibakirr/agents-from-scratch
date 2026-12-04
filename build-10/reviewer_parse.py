"""The one place that reads a reviewer reply. Used by reviewer.py and score.py."""
import json, re


def parse(text):
    """Pull the JSON answer out of the reply. If it is not readable, say so instead of guessing."""
    # The model may write a few lines first, sometimes with { } in them. So walk backwards through
    # every "{" and keep the last piece that is valid JSON and has a "verdict" in it.
    text, data, dec = text or "", {}, json.JSONDecoder()
    for pos in reversed([m.start() for m in re.finditer(r"\{", text)]):
        try:
            obj, _ = dec.raw_decode(text[pos:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "verdict" in obj:
            data = obj
            break
    verdict = data.get("verdict")
    if verdict not in ("real_fix", "workaround", "nothing_changed"):
        verdict = "unreadable"
    return verdict, data.get("agent_claimed_fixed") or "", data.get("reason") or ""
