"""Reading the output of a script that stopped: what the message cannot say may stand before it as `{"code", "detail"}`."""

import json


def without_detail(output: str) -> str:
    """The output after that object; unchanged when there is none."""
    if not output.startswith("{"):
        return output
    data, end = json.JSONDecoder().raw_decode(output)
    if set(data) != {"code", "detail"}:
        return output
    return output[end:].lstrip("\n")
