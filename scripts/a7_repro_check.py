"""AMENDMENT-7 direct reproducer: run test_hostnames_idn's body on one exact host name, outside Hypothesis.

Usage (pinned venv): environment/a3/.venv/bin/python -B scripts/a7_repro_check.py '<host name as a JSON string>'
Prints one JSON object: the host name's length, each label's length and IDNA A-label length, the check_label result
per label and the result of idna.encode on the whole name (the two calls the test makes), plus the idna version.
"""
import json
import sys

import idna
from idna import IDNAError, check_label, encode as idna_encode


def main(arg):
    hostname = json.loads(arg)
    labels = []
    for label in hostname.split("."):
        row = {"chars": len(label)}
        try:
            check_label(label)
            row["check_label"] = "ok"
        except Exception as e:  # recorded, not raised
            row["check_label"] = [type(e).__name__, str(e)]
        try:
            row["alabel_bytes"] = len(idna.alabel(label))
        except Exception as e:
            row["alabel_bytes"] = [type(e).__name__, str(e)]
        labels.append(row)
    out = {"idna_version": idna.__version__ if hasattr(idna, "__version__") else idna.package_data.__version__,
           "hostname_chars": len(hostname), "labels": labels,
           "idna_error_is_unicode_error": issubclass(IDNAError, UnicodeError)}
    try:
        enc = idna_encode(hostname)
        out["encode"] = {"ok": True, "bytes": len(enc)}
    except Exception as e:
        out["encode"] = {"ok": False, "error": [type(e).__name__, str(e)], "is_unicode_error": isinstance(e, UnicodeError)}
    print(json.dumps(out, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
