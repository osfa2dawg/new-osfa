"""
Single entry point for every test suite.

    .venv\\Scripts\\python tests\\run_tests.py              # everything
    .venv\\Scripts\\python tests\\run_tests.py python       # pytest only
    .venv\\Scripts\\python tests\\run_tests.py js           # template JS only
    .venv\\Scripts\\python tests\\run_tests.py --cov        # + Python coverage report (htmlcov/)

Anything after `--` is passed straight to pytest / vitest, e.g.
    .venv\\Scripts\\python tests\\run_tests.py python -- -k patch -x
    .venv\\Scripts\\python tests\\run_tests.py js -- specs/request_form.test.js
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
JS = TESTS / "js"
COV_PACKAGES = ["library", "info_home", "info_requests", "handbook", "new_osfa"]


def run_python(extra, cov):
    cmd = [sys.executable, "-m", "pytest"]
    if cov:
        cmd += [f"--cov={p}" for p in COV_PACKAGES]
        cmd += [f"--cov-config={TESTS / '.coveragerc'}", "--cov-report=term-missing:skip-covered", "--cov-report=html"]
    return subprocess.call(cmd + extra, cwd=ROOT)


def run_js(extra):
    npm = shutil.which("npm")
    if not npm:
        print("npm not found on PATH - skipping JS tests", file=sys.stderr)
        return 1
    if not (JS / "node_modules").exists():
        subprocess.check_call([npm, "install", "--no-audit", "--no-fund"], cwd=JS)
    return subprocess.call([npm, "test", "--", *extra], cwd=JS, env={**__import__("os").environ, "PYTHON": sys.executable})


def main():
    argv = sys.argv[1:]
    extra = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1:]

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suite", nargs="?", choices=["all", "python", "js"], default="all")
    parser.add_argument("--cov", action="store_true", help="collect Python coverage")
    args = parser.parse_args(argv)

    results = {}
    if args.suite in ("all", "python"):
        results["python"] = run_python(extra if args.suite == "python" else [], args.cov)
    if args.suite in ("all", "js"):
        results["js"] = run_js(extra if args.suite == "js" else [])

    print("\n" + "  ".join(f"{name}: {'PASS' if code == 0 else 'FAIL'}" for name, code in results.items()))
    sys.exit(0 if all(code == 0 for code in results.values()) else 1)


if __name__ == "__main__":
    main()
