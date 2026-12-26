"""Print signatures / disassembly from the game's 3.7 pyc files. args: file[:regex[:dis]]"""
import sys, zipfile, marshal, re, dis, types
base = 'C:/Program Files (x86)/Steam/steamapps/common/The Sims 4/Data/Simulation/Gameplay/'
idx = {}
for n in ('base', 'core', 'simulation'):
    z = zipfile.ZipFile(base + n + '.zip')
    for f in z.namelist():
        idx[f] = z

def walk(c, prefix=''):
    for k in c.co_consts:
        if isinstance(k, types.CodeType):
            yield prefix + k.co_name, k
            yield from walk(k, prefix + k.co_name + '.')

for arg in [a for a in sys.argv[1:] if a.split(":")[0] in idx or print("NOFILE",a)]:
    p = arg.split(':')
    code = marshal.loads(idx[p[0]].read(p[0])[16:])
    rx = re.compile(p[1] if len(p) > 1 else '.')
    print('##', p[0])
    for name, k in walk(code):
        if rx.search(name) and '<' not in name:
            n = k.co_argcount + k.co_kwonlyargcount + bool(k.co_flags & 4) + bool(k.co_flags & 8)
            print(name, k.co_varnames[:n])
            if len(p) > 2:
                for i in dis.get_instructions(k):
                    if i.opname not in ('POP_TOP', 'EXTENDED_ARG'):
                        print('   ', i.offset, i.opname, i.argrepr[:90])
