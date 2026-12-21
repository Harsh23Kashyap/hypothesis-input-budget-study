"""Write one mutmut mutant into a project copy. Runs inside the fresh rerun venv; imports only the mutmut fork.

Usage: python a3_mutant_driver.py <project_copy> <relative file> <local index>
local is the 0-based position in mutmut's list_mutations order for that file (AMENDMENT-3 "Cohort and mutant identity").
Prints JSON: the sha256 of the written file and the number of mutants mutmut lists for the file.
"""
import hashlib
import json
import os
import sys

from mutmut import Context, list_mutations, mutate


def main(copy, rel, local):
    path = os.path.join(copy, rel)
    with open(path) as f:
        source = f.read()
    ids = list_mutations(Context(source=source, filename=rel, dict_synonyms=[""]))
    new, n = mutate(Context(source=source, filename=rel, mutation_id=ids[local], dict_synonyms=[""]))
    if n != 1 or new == source:
        sys.exit(f"mutant {local} of {rel} applied {n} times")
    with open(path, "w") as f:
        f.write(new)
    with open(path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    print(json.dumps({"sha256": digest, "file_mutants": len(ids)}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
