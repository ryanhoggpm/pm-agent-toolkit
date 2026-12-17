"""Turn a list of port dicts into CSV bytes (UTF-8, CRLF line ends)."""
import csv
import io

HEADER = ["port", "label", "baud", "connected"]


def _cell(key, p):
    if key not in p:
        return ""  # a field the unit left out entirely
    value = p[key]
    if value is None:
        # Amendment 2: the unit says "connected": null when it does not know; never leave that blank.
        return "unknown" if key == "connected" else ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def render_csv(ports):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(HEADER)
    for p in sorted(ports, key=lambda p: p["port"]):
        writer.writerow([_cell(k, p) for k in HEADER])
    return out.getvalue().encode("utf-8")
