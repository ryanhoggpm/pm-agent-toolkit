# port-export

Exports a CM-900's port inventory (port, label, baud, connected) as CSV, so a rack audit doesn't mean copying 48 labels by hand. Read-only: it only sends GET requests. Python 3.12, standard library only.

## Use

```
export CM900_TOKEN=...            # the unit's bearer token; there is deliberately no --token flag
python3 -m port_export --unit http://<unit-address>:<port> > ports.csv
python3 -m port_export --unit http://<unit-address>:<port> -o ports.csv
```

The CSV goes to standard output (or to `-o FILE`); a line such as `48 ports exported` goes to standard error. Compare that number with what you expect, because the tool cannot know how many ports the unit should have.

Options: `--unit URL`, `-o FILE`, `--timeout SECONDS` (per request, default 5; the whole run is also capped at 30 s).

## Output

`port,label,baud,connected`, one row per port in port order, UTF-8, CRLF line ends. `connected` is `true`, `false` or `unknown` (the unit reports `null` when it does not know; the lab unit does this for one port). `label` and `baud` are empty if the unit leaves them out. Labels are written exactly as the unit reports them.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | The output file could not be written, or an unexpected internal error (one line, no traceback) |
| 2 | Missing or invalid `--unit`, `CM900_TOKEN` or option |
| 3 | Unit unreachable, timed out, redirected, or answered with an HTTP error |
| 4 | Token rejected (HTTP 401 or 403) |
| 5 | The response was malformed or incomplete (including a repeated port number) |

On any failure nothing is written to standard output, and an existing `-o` file is left untouched. Redirects are never followed and proxies are not used, so the token goes only to the address you gave.

## Test

```
python3 -m unittest
```

Tests run against a local stand-in for the unit; none touch a real one.
