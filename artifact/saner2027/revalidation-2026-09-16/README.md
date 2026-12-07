# Packaged-probe revalidation, 2026-09-16

The three JSON files were produced by executing the mapper-intervention probe
from a freshly extracted anonymous archive in the existing pinned Python
environments. Each reports `repair_validation=PASS` and `api_calls=0`. Parsed
JSON equality holds against the corresponding original files in
`artifact/runs/minimal-repair-validation/raw/`, including source hashes and
reported observations.

This checks the delivered probe entry points and reproduces their native
observations locally. It is not an independent-researcher replication, a new
clean-environment study, or additional cases. No MAF Go or BeeAI native rerun
was added during this packaging audit. Their existing outputs remain available
and are checked by the saved-output validators.

The initial restricted-shell attempts could not load the installed Pydantic DLL.
The successful reruns used permission to access those installed libraries;
no package versions or experimental conditions were changed.
