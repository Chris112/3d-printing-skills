"""Run a skill or project script in the skill's Python environment, on Windows, macOS or Linux.

    python scripts/run.py <script.py> [args]             a skill script by name, or the path of a project script
    python scripts/run.py --blender <script.py> [args]   the same, in a fresh headless Blender
    python scripts/run.py --tests                        every checker's behavioural and known-bad tests
    python scripts/run.py --check                        the tools and files found on this machine
    python scripts/run.py --setup-python                 create or update the Python environment, then --check

Any Python 3.10 or later can start it (`python3` on macOS and Linux, `python` or `py` on Windows). It
hands the script to the environment in ~/.3d-printing/venv (references/setup.md) with the skill's
scripts/ folder on the import path, so a design's build.py can `from filament_project import ...`
wherever the skill is installed.
"""
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tools  # noqa: E402

PACKAGES = 'trimesh, manifold3d, numpy, scipy, PIL, lxml, networkx, fontTools'


def script_path(name):
    """A bare name is a skill script; anything else (or a name the skill lacks) is a path."""
    path = Path(name)
    if len(path.parts) == 1 and (HERE / name).is_file():
        path = HERE / name
    if not path.is_file():
        sys.exit(f'Script not found: {path}')
    return path


def python_env():
    python = tools.python_env()
    if not python or not Path(python).is_file():
        sys.exit(f'The skill\'s Python environment was not found ({tools.STATE / "venv"}). '
                 'Create it (references/setup.md) or set THREED_PYTHON.')
    env = dict(os.environ, PYTHONUTF8='1',
               PYTHONPATH=os.pathsep.join(filter(None, [str(HERE), os.environ.get('PYTHONPATH')])))
    return python, env


def run_script(name, args):
    python, env = python_env()
    return subprocess.run([python, str(script_path(name)), *args], env=env).returncode


def run_blender(name, args):
    command = tools.blender_command(script_path(name), args)
    if not command:
        sys.exit('Blender was not found. Install it (references/setup.md) or set THREED_BLENDER.')
    return subprocess.run(command).returncode


def run_tests():
    python, env = python_env()
    failed = 0
    for test in sorted((HERE / 'tests').glob('test_*.py')):
        done = subprocess.run([python, str(test)], env=env, capture_output=True, encoding='utf-8', errors='replace')
        lines = (done.stdout + done.stderr).strip().splitlines()
        if done.returncode == 0:
            print(f'PASS  {test.name}: {lines[-1] if lines else ""}')
        else:
            failed = 1
            print(f'FAIL  {test.name}', *lines[-15:], sep='\n')
    return failed


def setup_python():
    """Create ~/.3d-printing/venv from the Python that started this, and install what the skill and
    the bambu-studio-ai skill (when it is installed) need. Safe to run again."""
    if not tools.python_env():
        if sys.version_info < (3, 10):
            sys.exit(f'Python {sys.version.split()[0]} is too old: start this with Python 3.12 (references/setup.md).')
        if sys.version_info[:2] != (3, 12):
            print(f'Note: building the environment with Python {sys.version.split()[0]}; 3.12 is the tested version.')
        subprocess.run([sys.executable, '-m', 'venv', str(tools.STATE / 'venv')], check=True)
    python, _ = python_env()
    wanted = [HERE.parent / 'requirements.txt']
    if tools.bambu_studio_ai():
        wanted.append(tools.bambu_studio_ai() / 'requirements.txt')
    for requirements in filter(Path.is_file, wanted):
        subprocess.run([python, '-m', 'pip', 'install', '--quiet', '-r', str(requirements)], check=True)
    return check()


def check():
    """Print what was found. Exit 1 when the Python environment is missing or lacks a package."""
    rows = tools.report()
    for name, found, needed_for in rows:
        print(f'{name:22} {str(found or "NOT FOUND"):60} {"" if found else "needed for: " + needed_for}'.rstrip())
    python = rows[0][1]
    if not python:
        return 1
    done = subprocess.run([python, '-c', f'import sys, {PACKAGES}; print("Python", sys.version.split()[0], "with every package")'],
                          capture_output=True, encoding='utf-8', errors='replace')
    print(done.stdout.strip() or 'Python environment is incomplete: ' + done.stderr.strip().splitlines()[-1])
    return done.returncode


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0 if args else 2)
    if args[0] == '--check':
        sys.exit(check())
    if args[0] == '--setup-python':
        sys.exit(setup_python())
    if args[0] == '--tests':
        sys.exit(run_tests())
    if args[0] == '--blender':
        if len(args) < 2:
            sys.exit('Usage: run.py --blender <script.py> [args]')
        sys.exit(run_blender(args[1], args[2:]))
    sys.exit(run_script(args[0], args[1:]))
