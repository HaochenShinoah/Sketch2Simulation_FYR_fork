"""B-S1, amendment 181, 181.3, item 11: the least --deadline-min of a development chain line, taken
from the build's own code (179.8, item 8: the numbers from the build itself). The chain's module
tools/sprint/run_case.py of the code folder is loaded by its path; its parse() reads the line
(argparse only; no file is read or written) with --deadline-min set to 100000 for this reading
alone, and its least_deadline_min() gives the number: the caps of the stages that the line runs,
the reviewer's cap when accept runs, the audit's reserve and the grace of each stage whose child
keeps its own deadline (amendment 22, 22.4, item 13). Nothing is started.
Run it with -B (no bytecode in the code folder) and PYTHONPATH set to the code folder.
Usage: python -B least_deadline.py <code folder> <the chain line's arguments after run_case.py>
Prints one line: LEAST <minutes>, the number written as an integer when it is whole."""

import importlib.util
import math
import pathlib
import sys

code = pathlib.Path(sys.argv[1])
argv = list(sys.argv[2:])
assert argv.count("--deadline-min") == 1, "the line must hold --deadline-min once"
argv[argv.index("--deadline-min") + 1] = "100000"
spec = importlib.util.spec_from_file_location("b_s1_run_case", code / "tools" / "sprint" / "run_case.py")
module = importlib.util.module_from_spec(spec)
sys.modules["b_s1_run_case"] = module
spec.loader.exec_module(module)
assert pathlib.Path(module.__file__).resolve() == (code / "tools" / "sprint" / "run_case.py").resolve(), module.__file__
args = module.parse(argv)
least = module.least_deadline_min(args)
assert least is not None and math.isfinite(least) and least > 0, least
print("LEAST", int(least) if float(least).is_integer() else least)
