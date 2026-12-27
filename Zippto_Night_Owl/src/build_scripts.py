"""Exports each notebook's code cells to a plain .py file, so scripts and notebooks can never drift apart."""
from pathlib import Path
import nbformat
ROOT = Path(__file__).resolve().parents[1]
HEADER = '''# Generated from notebooks/{name}.ipynb by src/build_scripts.py. Edit the notebook, then regenerate.
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)        # so the relative data paths work from anywhere
os.environ.setdefault('MPLBACKEND', 'Agg')       # save charts without opening windows
from IPython.display import display
'''
for nb_path in sorted((ROOT/'notebooks').glob('0*.ipynb')):
    parts = [HEADER.format(name=nb_path.stem)]
    for cell in nbformat.read(nb_path, as_version=4).cells:
        if cell.cell_type == 'code':
            parts.append(cell.source)
        elif cell.source.startswith('#'):
            parts.append('\n# ' + '-'*70 + '\n# ' + cell.source.splitlines()[0].lstrip('# '))
    (ROOT/'src'/f'{nb_path.stem}.py').write_text('\n'.join(parts) + '\n')
    print('written', nb_path.stem + '.py')
