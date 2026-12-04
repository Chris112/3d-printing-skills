"""Known-bad test for slice_with_pause.py (pull request review, 4 Dec 2026): a Bambu Studio path set only in
~/.3d-printing/tools.env was used for the re-slice but never reached the bambu-studio-ai skill's slice.py,
which finds Bambu Studio by itself from BAMBU_STUDIO_CLI, so the first slice failed on an unusual install.
Both slices must run the same executable. Run with run.py."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).parent.parent
with tempfile.TemporaryDirectory() as d:
    home = Path(d).resolve()
    studio = home / 'odd place' / 'bambu-studio'
    studio.parent.mkdir(); studio.write_text('')
    slicer = home / 'ai' / 'scripts' / 'slice.py'          # stands in for the bambu-studio-ai skill: says what it was given
    slicer.parent.mkdir(parents=True)
    slicer.write_text('import os, sys\nsys.exit("first slice sees: " + os.environ.get("BAMBU_STUDIO_CLI", "nothing"))\n')
    (home / '.3d-printing').mkdir()
    (home / '.3d-printing' / 'tools.env').write_text(f'BAMBU_STUDIO_CLI={studio}\nBAMBU_STUDIO_AI={home / "ai"}\n', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('BAMBU_STUDIO_CLI', 'BAMBU_STUDIO_AI')}
    env.update(HOME=str(home), USERPROFILE=str(home))
    done = subprocess.run([sys.executable, str(here / 'slice_with_pause.py'), str(home / 'part.stl'), str(home / 'out.3mf'), '--z', '6', '--printer', 'X1C'],
                          env=env, capture_output=True, encoding='utf-8', errors='replace')
    assert f'first slice sees: {studio}' in done.stderr, done.stderr
print('PASS: the Bambu Studio set in tools.env reaches the first slice')
