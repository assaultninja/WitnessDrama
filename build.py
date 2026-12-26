"""Compile with Python 3.7 and pack into build/WitnessDrama/WitnessDrama.ts4script"""
import os
import py_compile
import sys
import zipfile

assert sys.version_info[:2] == (3, 7), 'Run this with Python 3.7'
here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(here, 'src', 'witness_drama')
out = os.path.join(here, 'build', 'WitnessDrama')
os.makedirs(out, exist_ok=True)
target = os.path.join(out, 'WitnessDrama.ts4script')
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in sorted(os.listdir(src)):
        if name.endswith('.py'):
            pyc = os.path.join(here, 'build', name + 'c')
            py_compile.compile(os.path.join(src, name), pyc, name, doraise=True)
            z.write(pyc, 'witness_drama/' + name + 'c')
            os.remove(pyc)
print('Built', target)
