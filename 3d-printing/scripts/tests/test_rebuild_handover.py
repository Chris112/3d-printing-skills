"""Known-bad tests for rebuild.py's hand-over (skill audit, 4 Dec 2026). `--from handover --write-root` printed
"all checks pass" and copied the export over the root file after the export had changed since its checks ran,
and printed PASS with exit 0 beside a failed check. The hand-over must refuse an export or slice that its step
records are not for, exit 1 on a failed check, leave the root file alone both times, and report every plate's
estimate and warnings. Review of that fix found two more ways in: a contract edited after its checks ran (a
changed tower area or waiver), and a slice swapped for another one before resuming at precision, which kept
the first slice's record, estimate and warnings. Run with run.py."""
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import rebuild

here = Path(__file__).parent.parent
CHECKS = [s for s in rebuild.STEPS if s not in ('build', 'facets', 'handover')]
PLATE = {'warning_message': '', 'total_predication': 600, 'filaments': [{'main_used_g': 1, 'total_used_g': 2}]}


def slice_file(path, gcode='G1 X1 E1'):
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('Metadata/plate_1.gcode', gcode)


def record(folder, steps):
    """Every named step passed on the design's files as they are now."""
    r = rebuild.Rebuild(folder, False, False, None)
    for step in steps:
        r.run(step, [sys.executable, '-c', 'pass'])


def design(folder, recorded=True, plates=(PLATE,)):
    """A design whose export and slice are stand-ins, with the reports a passed run leaves behind."""
    for sub in ('source', 'development', 'validation/slice'):
        (folder / sub).mkdir(parents=True)
    (folder / 'source/contract.json').write_text(json.dumps({'name': 'x', 'witnesses': {'points': []}}))
    (folder / 'development/x_H2C_unsliced.3mf').write_text('export')
    sliced = folder / 'development/x_H2C_candidate.3mf'; slice_file(sliced)
    (folder / 'x_H2C.3mf').write_text('root as the user saved it')
    reports = {'sliced_intent.json': {'file_sha256': hashlib.sha256(sliced.read_bytes()).hexdigest(), 'flange_pass': None,
                                      'rounded_opening_clearance_pass': None, 'colour_columns_reach_bed': {}},
               'gcode_witness.json': {'witnesses': [{'pass': True}]},
               'exported_relief_checks.json': {'pass': True, 'grooves': [], 'colour_islands': {'islands': [], 'thin': []}, 'hairline_gaps': []},
               'exported_surface_health.json': {'pass': True}, 'sliced_surface_health.json': {'pass': True},
               'mesh_precision.json': {'gcode_unchanged': True}, 'build.json': {},
               'slice/slice_result.json': {'sliced_plates': list(plates)}}
    for name, report in reports.items():
        (folder / 'validation' / name).write_text(json.dumps(report))
    if recorded:
        record(folder, CHECKS)
    return folder


def handover(folder, *extra):
    return subprocess.run([sys.executable, str(here / 'rebuild.py'), str(folder), '--from', 'handover', *extra],
                          capture_output=True, encoding='utf-8', errors='replace')


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    good = design(d / 'good')
    done = handover(good, '--write-root')
    assert done.returncode == 0 and 'all checks pass' in done.stdout, done.stdout + done.stderr
    assert (good / 'x_H2C.3mf').read_text() == 'export'

    # known bad: the export changed after its checks ran
    stale = design(d / 'stale')
    (stale / 'development/x_H2C_unsliced.3mf').write_text('export, changed after its checks')
    done = handover(stale, '--write-root')
    assert done.returncode != 0 and 'all checks pass' not in done.stdout, done.stdout + done.stderr
    assert (stale / 'x_H2C.3mf').read_text() == 'root as the user saved it'

    # known bad: reports with no record that their steps ran on these files
    done = handover(design(d / 'unrecorded', recorded=False), '--write-root')
    assert done.returncode != 0 and 'all checks pass' not in done.stdout, done.stdout + done.stderr

    # known bad: the contract changed after its checks ran (here the tower area the tower check used)
    edited = design(d / 'edited')
    (edited / 'source/contract.json').write_text(json.dumps({'name': 'x', 'witnesses': {'points': [], 'tower_area': [0, 256, 0, 256]}}))
    done = handover(edited, '--write-root')
    assert done.returncode != 0 and 'all checks pass' not in done.stdout, done.stdout + done.stderr
    assert (edited / 'x_H2C.3mf').read_text() == 'root as the user saved it'

    # known bad: another slice put in place of the checked one, then resumed at precision: the slice step never ran on it
    swapped = design(d / 'swapped')
    sliced = swapped / 'development/x_H2C_candidate.3mf'; slice_file(sliced, 'G1 X2 E1')
    intent = json.loads((swapped / 'validation/sliced_intent.json').read_text())
    (swapped / 'validation/sliced_intent.json').write_text(json.dumps({**intent, 'file_sha256': hashlib.sha256(sliced.read_bytes()).hexdigest()}))
    record(swapped, rebuild.STEPS[rebuild.STEPS.index('precision'):rebuild.STEPS.index('facets')])
    done = handover(swapped, '--write-root')
    assert done.returncode != 0 and 'slice' in done.stderr, done.stdout + done.stderr
    assert (swapped / 'x_H2C.3mf').read_text() == 'root as the user saved it'

    # known bad: a report says the check failed
    failed = design(d / 'failed')
    (failed / 'validation/exported_surface_health.json').write_text('{"pass": false}')
    done = handover(failed, '--write-root')
    assert done.returncode != 0 and 'PASS  handover' not in done.stdout, done.stdout + done.stderr
    assert 'exported_surface_health' in done.stdout + done.stderr
    assert (failed / 'x_H2C.3mf').read_text() == 'root as the user saved it'

    # two plates: the estimate is the sum, the second plate's warning is reported, and what was only checked on plate 1 is listed
    second = {'warning_message': 'floating regions', 'total_predication': 6000, 'filaments': [{'main_used_g': 10, 'total_used_g': 20}]}
    two = design(d / 'two', plates=(PLATE, second))
    done = handover(two)
    assert done.returncode == 0, done.stdout + done.stderr
    record = json.loads((two / 'validation/handover.json').read_text())
    assert record['estimate'] == {'print_time_min': 110.0, 'model_g': 11, 'total_g_with_purge': 22}, record['estimate']
    assert 'plate 2: floating regions' in record['checks']['slice_warnings'], record['checks']
    assert any('plate' in item for item in record['not_verified']), record['not_verified']
print('PASS: the hand-over refuses a changed export, contract or slice and unrecorded reports, exits 1 on a failed check, keeps the root file, and reports every plate')
