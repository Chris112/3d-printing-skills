"""Check a design's contract on an actual 3MF (the export, then the slice): the opening and flange at
every layer when the contract has them, every colour standing on the bed as one connected first layer, the prime tower requested, and,
when the contract names reference art, the top heights and colours against it outside the areas the
build declared as intentional changes.

    python scripts/run.py verify_intent.py <design-dir> file.3mf report.json [--debug image.png]

Reads <design-dir>/source/contract.json:
    "fit": {"opening_mm": [w, h, r], "flange_inner_mm": [w, h, r], "flange_thickness_mm": 0.2,
            "height_mm": 6.6, "tolerance_mm": 0.01}
            height_mm is required. The three opening and flange keys belong to a part that fits round
            something (a surround); a design with no opening (a name plate, a plaque) leaves them out,
            the report then says rounded_opening_clearance_pass and flange_pass are null, and its own
            fit features (holes, an outline) are checked by a verify_<thing>.py in its source folder.
    "reference_art": {"file": "validation/reference/v1_art.npz", "downsample": 2,
                      "height_tolerance_mm": 0.3, "max_off_share": 0.01}        (optional)
    "frame": "artwork"            fit, witnesses and steps are in artwork mm (x right, y down the wall);
                                  bed = (cx + y, cy + x), the Halloween family convention. Default "bed".
and <design-dir>/validation/build.json (written by build.py): bed_center_xy_mm, and
paths.intentional_changes {boxes_xyxy_mm, colours, colour_margin_mm} to leave out of the comparison.
The report keeps the keys the per-design scripts wrote (pass, rounded_opening_clearance_pass,
flange_pass, file_sha256, ...), so critique guards keep working. Exit 1 when the contract fails.
"""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import manifold3d as m3
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion, binary_dilation, binary_opening, label

sys.path.insert(0, str(Path(__file__).parent))
from relief_geometry import rr
from filament_project import man, union
from surface_health import load_parts


def verify(design, file, out, debug=None):
    design = Path(design); file = Path(file)
    contract = json.loads((design / 'source/contract.json').read_text()); fit = contract['fit']
    b = json.loads((design / 'validation/build.json').read_text()); center = np.array(b['bed_center_xy_mm'])
    parts = {n: man(m) for n, m in load_parts(file)}; whole = union(list(parts.values()))
    report = {'file': str(file), 'file_sha256': hashlib.sha256(file.read_bytes()).hexdigest(), 'contract': fit}
    failures = []
    tol = fit.get('tolerance_mm', .01); height = fit['height_mm']
    if 'opening_mm' in fit:
        # Fit: nothing inside the rounded opening above the flange; the flange ring exact.
        flange_t = fit['flange_thickness_mm']
        # Artwork frame (x right, y down the wall) maps to the bed with x and y swapped: bed = (cx + y, cy + x).
        swap = (lambda w, h, r: (h, w, r)) if contract.get('frame', 'bed') == 'artwork' else (lambda w, h, r: (w, h, r))
        opening = rr(*swap(*fit['opening_mm'])).translate(center); inner = rr(*swap(*fit['flange_inner_mm'])).translate(center); sections = []
        for z in np.arange(.1, height + .01, .2):
            cs = whole.slice(float(z)); intrusion = (cs ^ opening.offset(-tol)).area()
            if z > flange_t and intrusion >= 1e-6:
                failures.append(f'material inside the opening at z {z:.2f}: {intrusion:.4f} mm2')
            sections.append({'z_mm': round(float(z), 2), 'opening_material_mm2': (cs ^ opening).area(), f'past_{tol}mm_fit_budget_mm2': intrusion})
        flange = (whole.slice(.1) ^ opening).area(); flange_ok = abs(flange - (opening - inner).area()) < .1
        if not flange_ok:
            failures.append(f'flange ring area {flange:.2f} mm2, expected {(opening - inner).area():.2f}')
        report.update(rounded_opening_clearance_pass=not any('opening' in f for f in failures), flange_pass=flange_ok,
                      flange_area_mm2=flange, fit_tolerance_mm=tol, sections=sections)
    else:   # no opening in the contract (a name plate, a plaque): not applicable, and the hand-over says so
        report.update(rounded_opening_clearance_pass=None, flange_pass=None)
    # Every colour stands on the bed: its first-layer section covers its whole plan footprint.
    columns = {}
    for n, p in parts.items():
        plan = m3.CrossSection(p.project().to_polygons(), m3.FillRule.Positive).area(); bed = p.slice(.1).area()
        columns[n] = {'plan_mm2': plan, 'first_layer_mm2': bed}
        if plan - bed >= .5:
            failures.append(f'{n}: {plan - bed:.2f} mm2 of its plan does not reach the bed')
    bed = m3.CrossSection.batch_boolean([p.slice(.1) for p in parts.values()], m3.OpType.Add)
    regions = [p for p in bed.offset(.001).decompose() if p.area() > 1e-5]
    if len(regions) != 1:
        failures.append(f'first layer splits into {len(regions)} regions')
    report.update(colour_columns_reach_bed=columns, first_layer_connected_regions=len(regions))
    with zipfile.ZipFile(file) as z:
        s = json.loads(z.read('Metadata/project_settings.config'))
    report['prime_tower_requested'] = s.get('enable_prime_tower') == '1'
    if not report['prime_tower_requested']:
        failures.append('project does not request the prime tower')
    ref_cfg = contract.get('reference_art')
    if ref_cfg:
        failures += compare_reference(design, ref_cfg, parts, center, height, b, report, debug)
    report['failures'] = failures; report['pass'] = not failures
    Path(out).write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ['pass', 'flange_area_mm2', 'height_vs_reference', 'top_colour_vs_reference'] if k in report}, indent=1))
    for f in failures:
        print('FAIL ', f)
    return report


def compare_reference(design, cfg, parts, center, height, b, report, debug):
    """Top height and top colour, rasterised on the reference art grid, against the authored maps."""
    ref = np.load(design / cfg['file']); K = cfg.get('downsample', 2); X0, Y0 = ref['origin']; res = float(ref['res']); r = res * K
    H, C = ref['H'][::K, ::K], ref['C'][::K, ::K]; cols = list(ref['cols']); ny, nx = C.shape
    hm = np.zeros((ny, nx)); cm = np.zeros((ny, nx), np.uint8)

    def raster(section):
        acc = np.zeros((ny, nx), bool)
        for poly in section.to_polygons():
            im = Image.new('1', (nx, ny), 0); art = np.c_[poly[:, 1] - center[1], poly[:, 0] - center[0]]
            ImageDraw.Draw(im).polygon([((x - X0 - .5 * res) / r + .5, (y - Y0 - .5 * res) / r + .5) for x, y in art], fill=1); acc ^= np.asarray(im, bool)
        return acc
    for z in np.arange(.05, height, .1):
        for n, p in parts.items():
            acc = raster(p.slice(float(z)))
            if acc.any():
                hm[acc] = z; cm[acc] = cols.index(n) + 1
    want = np.where(C > 0, H, 0.)
    change = np.zeros_like(C, bool); declared = b.get('paths', {}).get('intentional_changes')
    if declared:
        yy, xx = np.mgrid[:ny, :nx]; x, y = X0 + xx * r, Y0 + yy * r
        for x0, y0, x1, y1 in declared['boxes_xyxy_mm']:
            change |= (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
        for c in declared['colours']:
            i = cols.index(c) + 1; change |= binary_dilation((C == i) | (cm == i), iterations=max(1, round(declared['colour_margin_mm'] / r)))
    interior = np.zeros_like(C, bool)
    for ci in np.unique(C[C > 0]):
        interior |= binary_erosion(C == ci, iterations=3)
    gy, gx = np.gradient(want, r); interior &= ~binary_dilation(np.hypot(gx, gy) >= 1.5, iterations=3)
    interior &= ~change
    htol = cfg.get('height_tolerance_mm', .3); off = interior & (np.abs(hm - want) > htol)
    settled = np.zeros_like(C, bool)
    for ci in np.unique(C[C > 0]):
        settled |= binary_erosion(C == ci, iterations=2)
    settled &= ~change; wrong = settled & (cm != C)

    def clusters(mask):
        lab, n = label(binary_dilation(mask, iterations=2)); out = []
        for k in range(1, n + 1):
            yy, xx = np.nonzero((lab == k) & mask)
            if len(yy) * r * r >= .1:
                out.append({'area_mm2': round(len(yy) * r * r, 2), 'x_mm': [round(X0 + xx.min() * r, 1), round(X0 + xx.max() * r, 1)],
                            'y_mm': [round(Y0 + yy.min() * r, 1), round(Y0 + yy.max() * r, 1)], 'printed_minus_art_mm': round(float((hm - want)[yy, xx].mean()), 2),
                            'art_colours': sorted({cols[c - 1] for c in C[yy, xx] if c}), 'printed_colours': sorted({cols[c - 1] for c in cm[yy, xx] if c})})
        return out
    report['excluded_as_requested_change_mm2'] = round(float(change.sum() * r * r), 1)
    report['height_vs_reference'] = {'checked_mm2': round(float(interior.sum() * r * r), 1), f'off_by_{htol}mm_mm2': round(float(off.sum() * r * r), 2),
                                     'off_share': float(off.sum() / max(interior.sum(), 1)), 'clusters': clusters(off)}
    report['top_colour_vs_reference'] = {'checked_mm2': round(float(settled.sum() * r * r), 1), 'different_mm2': round(float(wrong.sum() * r * r), 2), 'clusters': clusters(wrong)}
    disk = np.hypot(*np.mgrid[-3:4, -3:4]) <= .45 / r
    report['thin_top_colour_features_under_0_9mm'] = {name: {c: clusters((cmap == i + 1) & ~binary_opening(cmap == i + 1, structure=disk)) for i, c in enumerate(cols)}
                                                     for name, cmap in [('model', cm), ('reference', C)]}
    if debug:
        img = np.full((ny, nx, 3), 235, np.uint8); img[C > 0] = (170, 170, 170); img[off & (hm > want)] = (40, 90, 230); img[off & (hm < want)] = (220, 30, 30); img[wrong] = (255, 0, 255)
        Image.fromarray(img).save(debug)
    share = report['height_vs_reference']['off_share']; limit = cfg.get('max_off_share', .01)
    return [f'top heights differ from the reference art on {share:.2%} of the checked area (limit {limit:.0%})'] if share >= limit else []


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('design', type=Path); ap.add_argument('file', type=Path); ap.add_argument('out', type=Path); ap.add_argument('--debug')
    a = ap.parse_args()
    sys.exit(0 if verify(a.design, a.file, a.out, a.debug)['pass'] else 1)
