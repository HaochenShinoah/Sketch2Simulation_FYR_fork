"""B-S1, amendment 186, 186.3, item 5 (b): the fork's model table and its one effort as this run's own
environment gives them (the window's variables and the key file, which sketch2sim.config reads as in a run).
Run with the window in the code folder and PYTHONPATH set to it. Prints three lines: the folder that
sketch2sim loads from, the table as JSON with sorted keys, the effort as JSON. Prints no key."""
import json
import pathlib

import sketch2sim
import sketch2sim.config as c

ROLES = (
    ("descriptor", "DESCRIPTOR_MODEL"),
    ("description_validator", "DESCRIPTION_VALIDATOR_MODEL"),
    ("extractor", "EXTRACTOR_MODEL"),
    ("basis", "BASIS_MODEL"),
    ("instantiation", "INSTANTIATION_MODEL"),
    ("configuration", "CONFIGURATION_MODEL"),
    ("fixer", "FIXER_MODEL"),
    ("embeddings", "EMBEDDING_MODEL"),
)
print(pathlib.Path(sketch2sim.__file__).resolve().parent)
print(json.dumps({role: getattr(c, name) for role, name in ROLES}, sort_keys=True))
print(json.dumps(c.LLM_REASONING_EFFORT))
