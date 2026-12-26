import sys,zipfile,marshal,types,dis
base='C:/Program Files (x86)/Steam/steamapps/common/The Sims 4/Data/Simulation/Gameplay/'
def walk(c,p=''):
    for k in c.co_consts:
        if isinstance(k,types.CodeType):
            yield p+k.co_name,k
            yield from walk(k,p+k.co_name+'.')
for n in('base','core','simulation'):
    z=zipfile.ZipFile(base+n+'.zip')
    for f in z.namelist():
        if not f.endswith('.pyc'): continue
        b=z.read(f)
        for w in sys.argv[1:]:
            if w.encode() in b:
                for name,k in walk(marshal.loads(b[16:])):
                    ins=[i for i in dis.get_instructions(k) if i.opname not in('EXTENDED_ARG',)]
                    for j,i in enumerate(ins):
                        if i.argval==w: print(w,'|',f,name,'|',' '.join(x.argrepr for x in ins[max(0,j-6):j+14])[:230])
