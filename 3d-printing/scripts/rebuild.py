"""Rebuild, slice and verify a multi-colour relief design from its source, and record the hand-over.

    python scripts/run.py rebuild.py <design-dir> [--write-root] [--facets] [--from STEP] [--critique NN]

The design supplies source/build.py (writes development/<name>_H2C_unsliced.3mf and
validation/build.json) and source/contract.json (name, title, fit, reference art, witnesses, allowed
exceptions, what is never verified digitally). Everything else is the skill's:

    build -> plate_check -> verify_intent -> relief_checks -> surface_health -> slice -> precision
    -> verify_intent -> surface_health -> relief_checks -> gcode_witness [-> facets] -> handover.json

The slice goes to development/<name>_H2C_candidate.3mf and stays there as evidence. The hand-over is
the checked export, unsliced (the user slices it): --write-root copies it to the root <name>_H2C.3mf
once every check passes (the user re-saves root files in Bambu Studio; replace one only when they say so).
Each step's output is kept in validation/rebuild/<step>.log and one PASS/FAIL line is printed; the
run stops at the first failure. facets.py takes minutes and is advisory, so it runs only with --facets.
--from STEP resumes after an earlier step passed (for example --from slice to slice again).
Each step's record (validation/rebuild/steps.json) names the export, the slice, the contract and
the build report it ran on: the hand-over is refused when a check has no passing record for those
files as they are now (after editing the contract, --from plate_check reruns every check without
the build), and exits 1 when a check failed. Either way the root file is left alone.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = ['build', 'plate_check', 'verify_intent', 'relief_checks', 'surface_health', 'slice', 'precision', 'verify_intent_sliced',
         'surface_health_sliced', 'relief_checks_sliced', 'gcode_witness', 'facets', 'handover']
CHECKS = [s for s in STEPS if s not in ('build', 'facets', 'handover')]   # a hand-over needs a passing record of each
ON_SLICE = STEPS[STEPS.index('precision'):]                               # these ran on the slice as precision left it


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Rebuild:
    def __init__(self, design, write_root, facets, critique):
        self.design = design = Path(design).resolve(); self.source = design / 'source'; self.val = design / 'validation'
        self.contract = json.loads((self.source / 'contract.json').read_text()); self.name = self.contract['name']
        self.unsliced = design / 'development' / f'{self.name}_H2C_unsliced.3mf'
        self.sliced = design / 'development' / f'{self.name}_H2C_candidate.3mf'
        self.root = design / f'{self.name}_H2C.3mf' if write_root else None
        self.logs = self.val / 'rebuild'; self.logs.mkdir(parents=True, exist_ok=True)
        self.facets = facets; self.critique = critique
        self.state = self.logs / 'steps.json'; self.results = json.loads(self.state.read_text()) if self.state.exists() else {}

    def files(self):
        """The hashes, as they are now, of what a step's record is evidence for: the export, the slice, the
        slice's G-code (the precision step rewrites the slice and keeps its G-code), and the contract and build
        report the checks read."""
        now = {k: sha(p) for k, p in (('unsliced_sha256', self.unsliced), ('sliced_sha256', self.sliced),
                                      ('contract_sha256', self.source / 'contract.json'), ('build_sha256', self.val / 'build.json')) if p.exists()}
        if self.sliced.exists():
            with zipfile.ZipFile(self.sliced) as z:
                now['gcode_sha256'] = {n: hashlib.sha256(z.read(n)).hexdigest() for n in sorted(z.namelist()) if n.endswith('.gcode')}
        return now

    def current(self, step):
        """True when the step's record is for the export, the contract and the build report as they are now, and
        for the slice too: its G-code for the slice step, the whole file for the steps after precision."""
        was, now = self.results.get(step, {}), self.files()
        return all(k in now and was.get(k) == now[k]
                   for k in ['unsliced_sha256', 'contract_sha256', 'build_sha256'] + ['gcode_sha256'] * (step == 'slice')
                   + ['sliced_sha256'] * (step in ON_SLICE))

    def run(self, step, cmd, cwd=None, advisory=False):
        t0 = time.time(); log = self.logs / f'{step}.log'
        r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, errors='replace')
        log.write_text(r.stdout + r.stderr); ok = r.returncode == 0 or advisory
        self.results[step] = {'pass': r.returncode == 0, 'seconds': round(time.time() - t0, 1), 'log': str(log.relative_to(self.design)), **self.files()}
        self.state.write_text(json.dumps(self.results, indent=1))
        print(f"{'PASS' if r.returncode == 0 else 'WARN' if advisory else 'FAIL'}  {step:<24}{self.results[step]['seconds']:>7.1f}s", flush=True)
        if not ok:
            print('\n'.join(r.stdout.splitlines()[-25:] + r.stderr.splitlines()[-15:]))
            raise SystemExit(f'{step} failed; log: {log}')
        return r

    def witnesses_file(self):
        w = self.contract['witnesses']; out = self.val / 'witnesses_bed.json'
        if self.contract.get('frame', w.get('frame', 'bed')) == 'artwork':   # Halloween family: bed = (cx + y, cy + x)
            cx, cy = json.loads((self.val / 'build.json').read_text())['bed_center_xy_mm']
            pts = [{**p, 'bed_xy': [cx + p['xy'][1], cy + p['xy'][0]]} for p in w['points']]
        else:
            pts = [{**p, 'bed_xy': p['xy']} for p in w['points']]
        out.write_text(json.dumps([{k: v for k, v in p.items() if k != 'xy'} for p in pts], indent=1)); return out

    def go(self, start):
        py = sys.executable; steps = STEPS[STEPS.index(start):]
        if 'build' in steps:
            self.run('build', [py, '-B', 'build.py'], cwd=self.source)
            self.contract = json.loads((self.source / 'contract.json').read_text())   # a build may write its witnesses and allowances
        relief = self.contract.get('relief_checks', {})
        if 'plate_check' in steps:
            self.run('plate_check', [py, HERE / 'plate_check.py', self.unsliced,
                                     *[x for name in self.contract.get('plate_check', {}).get('allow', []) for x in ('--allow', name)]])
        if 'verify_intent' in steps:
            self.run('verify_intent', [py, HERE / 'verify_intent.py', self.design, self.unsliced, self.val / 'exported_intent.json'])
        relief_cmd = lambda f, out: [py, HERE / 'relief_checks.py', f, '--json', out, '--build', self.val / 'build.json',
                                     '--allow-recess', *relief.get('allow_recess', []), '--allow-flush', *[':'.join(p) for p in relief.get('allow_flush', [])],
                                     '--waive', *[f'{k}={v}' for k, v in relief.get('waive', {}).items()]]
        if 'relief_checks' in steps:
            self.run('relief_checks', relief_cmd(self.unsliced, self.val / 'exported_relief_checks.json'))
        if 'surface_health' in steps:
            self.run('surface_health', [py, HERE / 'surface_health.py', self.unsliced, '--spacing', '0.25', '--json', self.val / 'exported_surface_health.json'])
        if 'slice' in steps:
            self.run('slice', [py, HERE / 'slice_project.py', self.unsliced, self.sliced, '--workdir', self.val / 'slice'])
        if 'precision' in steps:
            self.run('precision', [py, HERE / 'preserve_mesh_precision.py', self.unsliced, self.sliced, self.val / 'mesh_precision.json'])
        if 'verify_intent_sliced' in steps:
            self.run('verify_intent_sliced', [py, HERE / 'verify_intent.py', self.design, self.sliced, self.val / 'sliced_intent.json'])
        if 'surface_health_sliced' in steps:
            self.run('surface_health_sliced', [py, HERE / 'surface_health.py', self.sliced, '--spacing', '0.25', '--json', self.val / 'sliced_surface_health.json'])
        if 'relief_checks_sliced' in steps:
            self.run('relief_checks_sliced', relief_cmd(self.sliced, self.val / 'sliced_relief_checks.json'))
        if 'gcode_witness' in steps:
            w = self.contract['witnesses']
            self.run('gcode_witness', [py, HERE / 'gcode_witness.py', self.sliced, self.witnesses_file(), '--out', self.val / 'gcode_witness.json',
                                       '--radius', w.get('radius_mm', .25), '--first-radius', w.get('first_radius_mm', w.get('radius_mm', .25)),
                                       *(['--tower-area', *w['tower_area']] if 'tower_area' in w else [])])
        if 'facets' in steps and self.facets:
            r = self.run('facets', [py, HERE / 'facets.py', self.unsliced], advisory=True)
            (self.val / 'facets.txt').write_text(r.stdout)
        if 'handover' in steps:
            t0 = time.time(); failed = self.handover(); self.results['handover'] = {'pass': not failed, 'seconds': round(time.time() - t0, 1)}
            print(f"{'FAIL' if failed else 'PASS'}  {'handover':<24}{self.results['handover']['seconds']:>7.1f}s")
            if failed:
                raise SystemExit(f"handover failed: {', '.join(failed)}; the root file was left alone")

    def handover(self):
        missing = [s for s in CHECKS if not (self.results.get(s, {}).get('pass') and self.current(s))]
        if missing:
            raise SystemExit(f"handover refused: no passing record of {', '.join(missing)} for the export, slice and contract as they are now; "
                             f"rerun with --from {missing[0]}")
        load = lambda n: json.loads((self.val / n).read_text())
        sliced = load('sliced_intent.json'); gcode = load('gcode_witness.json'); relief = load('exported_relief_checks.json')
        plates = load('slice/slice_result.json')['sliced_plates']
        assert sliced['file_sha256'] == sha(self.sliced), 'sliced_intent.json is for another file'
        checks = {'fit_and_flange': None if sliced['flange_pass'] is None else   # None: the contract has no opening (verify_intent.py)
                                    sliced['rounded_opening_clearance_pass'] and sliced['flange_pass'],
                  'colours_reach_bed': all(v['plan_mm2'] - v['first_layer_mm2'] < .5 for v in sliced['colour_columns_reach_bed'].values()),
                  'exported_surface_health': load('exported_surface_health.json')['pass'], 'sliced_surface_health': load('sliced_surface_health.json')['pass'],
                  'relief_checks': {'pass': relief['pass'], 'grooves': len(relief['grooves']), 'colour_islands': len(relief['colour_islands']['islands']),
                                    'hairline_gaps': len(relief['hairline_gaps']), 'flush_tops': len(relief.get('flush_tops', [])), 'waived': relief.get('waived', {}),
                                    'thin_features_information': len(relief['colour_islands']['thin'])},
                  'sliced_relief_checks_pass': load('sliced_relief_checks.json')['pass'] if (self.val / 'sliced_relief_checks.json').exists() else None,
                  'mesh_precision_gcode_unchanged': load('mesh_precision.json')['gcode_unchanged'],
                  'gcode_colour_witnesses': all(c['pass'] for c in gcode['witnesses']), 'prime_tower': gcode.get('prime_tower'),
                  'slice_warnings': '; '.join(f"plate {p.get('id', i)}: {p['warning_message']}" for i, p in enumerate(plates, 1) if p['warning_message'])}
        if 'height_vs_reference' in sliced:
            htol = [k for k in sliced['height_vs_reference'] if k.startswith('off_by')][0]
            checks['heights_vs_reference_off_mm2'] = sliced['height_vs_reference'][htol]
            checks['top_colour_vs_reference_different_mm2'] = sliced['top_colour_vs_reference']['different_mm2']
        baseline = self.val / 'baseline_reproduction.json'
        if baseline.exists():
            bl = json.loads(baseline.read_text())   # a design may qualify the verdict ('geometry_reproduced_with_wood_note'); any true verdict counts
            checks['v1_reproduced'] = any(v is True for k, v in bl.items() if k.startswith('geometry_reproduced'))
        if (self.val / 'facets.txt').exists() and self.current('facets'):
            checks['facets_advisory'] = (self.val / 'facets.txt').read_text().strip().splitlines()[-1]
        rounds = sorted(p.name for p in (self.val / 'critique').glob('[0-9][0-9]')) if (self.val / 'critique').exists() else []
        nn = self.critique or (rounds[-1] if rounds else None)
        if nn and (self.val / 'critique' / nn / 'checks.md').exists():
            checks['critique_round'] = nn; checks['critique_checks_md'] = (self.val / 'critique' / nn / 'checks.md').read_text().split('\n')[:20]
        b = load('build.json')
        failed = [k for k, v in checks.items() if v is False or (isinstance(v, dict) and v.get('pass') is False)]
        final = self.sliced
        if self.root and not failed:   # the hand-over is the checked export, unsliced; the slice stays in development/
            shutil.copyfile(self.unsliced, self.root); final = self.root
        record = {'final_file': str(final.relative_to(self.design)), 'final_sha256': sha(final), 'unsliced_sha256': sha(self.unsliced),
                  'sliced_file': str(self.sliced.relative_to(self.design)), 'sliced_sha256': sha(self.sliced),
                  'source_sha256': {p.name: sha(p) for p in sorted(self.source.glob('*')) if p.is_file()},
                  'skill_scripts_sha256': {n: sha(HERE / n) for n in ['relief_geometry.py', 'relief_paint.py', 'filament_project.py', 'relief_checks.py', 'verify_intent.py', 'rebuild.py']},
                  'checks': checks, 'steps': self.results, 'parts': b.get('parts'),
                  'estimate': {'print_time_min': round(sum(p['total_predication'] for p in plates) / 60, 1),
                               'model_g': round(sum(f['main_used_g'] for p in plates for f in p['filaments']), 2),
                               'total_g_with_purge': round(sum(f['total_used_g'] for p in plates for f in p['filaments']), 2)},
                  'not_verified': self.contract.get('not_verified', ['physical fit', 'physical opacity', 'printed surface quality', 'tower purge adequacy'])
                                  + ['colour depth and tower placement on the plates after the first'] * (len(plates) > 1),   # gcode_witness.py reads plate 1
                  'print_started': False}
        (self.val / 'handover.json').write_text(json.dumps(record, indent=1))
        est = record['estimate']; waived = checks['relief_checks']['waived']
        print(f"\n{final.name}: {'all checks pass' if not failed else 'FAILED ' + ', '.join(failed)}"
              + (f"; waived: {waived}" if waived else '') + '; '
              f"{est['print_time_min']} min, {est['model_g']} g model, {est['total_g_with_purge']} g with purge; not verified: {', '.join(record['not_verified'])}")
        return failed


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('design', type=Path)
    ap.add_argument('--write-root', action='store_true', help='once every check passes, copy the checked unsliced export to <name>_H2C.3mf in the design root (default: leave the root alone)')
    ap.add_argument('--facets', action='store_true', help='also run facets.py (advisory, minutes)')
    ap.add_argument('--from', dest='start', default='build', choices=STEPS, help='resume at this step')
    ap.add_argument('--critique', help='critique round NN to record in handover.json (default: the latest)')
    a = ap.parse_args()
    t0 = time.time(); r = Rebuild(a.design, a.write_root, a.facets, a.critique); r.go(a.start)
    print(f'total {time.time() - t0:.0f}s')
