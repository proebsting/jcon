#  fuzz.py SEED COUNT MODE OUTDIR [FILELIST]
#
#  Write COUNT Icon source files, made up at random from SEED, into
#  OUTDIR.  fuzz.sh says what the modes are and uses the files; FILELIST
#  names the files that the mode "lib" changes.  Many of the files are not
#  valid programs, on purpose: what a translator rejects matters as much
#  as what it accepts.

import random, sys, os
seed, count, mode, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
R = random.Random(seed)
BIN = ['+','-','*','/','%','^','++','--','**','||','|||','<','<=','=','>=','>','~=','<<','<<=','==','>>=','>>','~==','===','~===',
       ':=','<-',':=:','<->','&','@','!','\\','?','|']
AUG = [o+':=' for o in ['+','-','*','/','%','^','++','--','**','||','|||','<','<=','=','>=','>','~=','<<','<<=','==','>>=','>>','~==','===','~===','&','@','?']]
UN = ['+','-','*','/','\\','!','?','~','=','.','^','@','|','not ','++','--','**','||','|||','==','===','~=','~==','~===']
IDS = ['a','b','c','x','y','z','f','g','main','write','p1','_q','FOO','BAR','r','tab','move']
KW = ['null','fail','pos','subject','digits','letters','line','file','e','pi','main','random','foo','window','x']
def ident(): return R.choice(IDS)
def intlit():
    return R.choice(['0','1','2','7','10','255','007','16rFF','16rff','2r101','36rZz','8R17','123456789012345678901234567890','1','1'])
def reallit():
    return R.choice(['1.0','1.','.5','0.5','1e5','1E5','1.5e-3','2.e+2','1.00','0.0','3.14159','1e0'])
def strlit(q='"'):
    parts = ['', 'a', 'abc', ' ', 'x y', '\\n', '\\t', '\\\\', '\\"', "\\'", '\\x41', '\\x4', '\\101', '\\7', '\\^a', '\\N', '\\e', '\\d', '\\z', '_', 'a_b', '#', '$', 'FOO', '\\8', '\\x', '\\777', "'", '"']
    s = ''.join(R.choice(parts) for _ in range(R.randint(0,4)))
    if q == '"': s = s.replace('"','')
    else: s = s.replace("'",'')
    if s.endswith('\\'): s += 'n'
    return q + s + q
def lit():
    k = R.random()
    if k < .35: return intlit()
    if k < .5: return reallit()
    if k < .8: return strlit('"')
    return strlit("'")
def nexpr(d):
    return '' if R.random() < .15 else expr(d)
def elist(d):
    n = R.choice([0,1,1,2,2,3])
    return ','.join(nexpr(d) for _ in range(n))
def expr(d):
    if d <= 0:
        k = R.random()
        if k < .45: return ident()
        if k < .85: return lit()
        return '&' + R.choice(KW)
    d -= 1
    k = R.randint(0, 39)
    sp = R.choice([' ',' ','','\n   ','\t'])
    if k < 8: return expr(d) + sp + R.choice(BIN) + sp + expr(d)
    if k < 10: return expr(d) + sp + R.choice(AUG) + sp + expr(d)
    if k < 14: return R.choice(UN) + expr(d)
    if k == 14: return '(' + elist(d) + ')'
    if k == 15: return '{' + ';'.join(nexpr(d) for _ in range(R.randint(1,3))) + '}'
    if k == 16: return '[' + elist(d) + ']'
    if k == 17: return expr(d) + '(' + elist(d) + ')'
    if k == 18: return expr(d) + '{' + elist(d) + '}'
    if k == 19: return expr(d) + '[' + elist(d) + ']'
    if k == 20: return expr(d) + '[' + expr(d) + R.choice([':','+:','-:']) + expr(d) + ']'
    if k == 21: return expr(d) + '.' + ident()
    if k == 22: return 'if ' + expr(d) + ' then ' + expr(d) + (' else ' + expr(d) if R.random()<.5 else '')
    if k == 23: return 'while ' + expr(d) + (' do ' + expr(d) if R.random()<.6 else '')
    if k == 24: return 'until ' + expr(d) + (' do ' + expr(d) if R.random()<.6 else '')
    if k == 25: return 'every ' + expr(d) + (' do ' + expr(d) if R.random()<.6 else '')
    if k == 26: return 'repeat ' + expr(d)
    if k == 27: return 'case ' + expr(d) + ' of {' + ';'.join((R.choice(['default','default',None]) or expr(d)) + ':' + expr(d) for _ in range(R.randint(1,3))) + '}'
    if k == 28: return 'create ' + expr(d)
    if k == 29: return 'return ' + nexpr(d)
    if k == 30: return 'suspend ' + nexpr(d) + (' do ' + expr(d) if R.random()<.3 else '')
    if k == 31: return R.choice(['fail','next','break ' + nexpr(d), 'break', 'next'])
    if k == 32: return expr(d) + ' to ' + expr(d) + (' by ' + expr(d) if R.random()<.5 else '')
    if k == 33: return expr(d) + ' | ' + expr(d) + ' | ' + expr(d)
    if k == 34: return 'every ' + expr(d) + ' do {' + expr(d) + '; next; break ' + nexpr(d) + '}'
    if k == 35: return '(' + expr(d) + ')'
    if k == 36: return '{' + expr(d) + '}'
    if k == 37: return expr(d) + ' \\ ' + expr(d)
    if k == 38: return 'not ' + expr(d)
    return expr(d) + ' ? ' + expr(d)
def proc(i):
    name = 'main' if i == 0 else R.choice(['p','q','f','g']) + str(i)
    params = R.sample(['a','b','c','x'], R.randint(0,3))
    s = 'procedure ' + name + '(' + ','.join(params) + ('[]' if params and R.random()<.2 else '') + ')\n'
    for _ in range(R.randint(0,2)):
        s += '   ' + R.choice(['local','static']) + ' ' + ','.join(R.sample(['y','z','r','t1','t2','x'], R.randint(1,2))) + '\n'
    if R.random() < .3: s += '   initial ' + expr(2) + '\n'
    for _ in range(R.randint(0,5)):
        s += '   ' + nexpr(R.randint(1,4)) + R.choice(['\n','\n',';\n',' # c\n','\n\n'])
    return s + 'end\n'
def decl(i):
    k = R.random()
    if k < .08: return 'global ' + ','.join(R.sample(IDS, R.randint(1,3))) + '\n'
    if k < .16: return 'record ' + R.choice(['r','rec','point']) + str(i) + '(' + ','.join(R.sample(['a','b','c'], R.randint(0,3))) + ')\n'
    if k < .22: return 'link ' + R.choice(['foo','"bar"','a, b','"a/b"']) + '\n'
    if k < .28: return 'invocable ' + R.choice(['all','"foo"','"+":2','"p","q":1','"||", "write"']) + '\n'
    return proc(i)
PP = ['$define FOO 1\n', '$define BAR "s"\n', '$define FOO x + y\n', '$undef FOO\n', '$ifdef FOO\n', '$ifndef BAR\n', '$else\n', '$endif\n',
      '$ifdef _UNIX\n', '$ifdef _JAVA\n', '$ifndef _V9\n', '$line 100\n', '$line 5 "zz.icn"\n', '#line 40 "w.icn"\n', '#line 9\n', '# comment\n',
      '$error boo\n', '$include "nofile"\n', '$ define FOO 1\n', '$define a b\n', '$define b a\n', '$define main main\n', '$define x(y) 1\n', '$bogus\n',
      '$ifdef\n', '$endif junk\n', '$define e5 q\n', '$define rFF q\n', '$define FOO "a # b" # c\n', '$define FOO \'x\n', '#lines\n', '  $define FOO 2\n']
def program():
    s = ''
    for i in range(R.randint(1,4)):
        if mode in ('pp','mut') and R.random() < .5: s += R.choice(PP)
        s += decl(i)
    return s
TOK = BIN + AUG + UN + IDS + ['(',')','{','}','[',']',',',';',':','.','&','+:','-:','$(','$)','$<','$>','%%','~',
      'if','then','else','while','do','every','case','of','default','create','return','suspend','fail','break','next','to','by','repeat','until','not','end','procedure','local','static','initial','global','record','link','invocable','\n','\n',' ']
def soup():
    s = 'procedure main()\n'
    for _ in range(R.randint(1,3)):
        s += '   ' + ''.join(R.choice([R.choice(TOK), R.choice(TOK), lit(), ident()]) + R.choice([' ',' ','']) for _ in range(R.randint(1,10))) + '\n'
    return s + 'end\n'
def mutate(s):
    b = bytearray(s.encode('latin-1'))
    for _ in range(R.randint(1,3)):
        if not b: break
        i = R.randrange(len(b)); k = R.random()
        ch = R.choice(list(b'"\'\\_#$&|:=+-*/~<>?!@^.,;(){}[] \t\n\r\x0b\x0cabr019ex') + [R.randrange(256)])
        if k < .4: del b[i]
        elif k < .7: b.insert(i, ch)
        elif k < .9: b[i] = ch
        else: j = R.randrange(len(b)); b[i], b[j] = b[j], b[i]
    return bytes(b)
os.makedirs(out, exist_ok=True)
for n in range(count):
    if mode == 'soup': data = soup().encode('latin-1')
    elif mode == 'mut': data = mutate(program())
    elif mode == 'lib':
        files = [l.strip() for l in open(sys.argv[5])]
        src = open(R.choice(files), 'rb').read().decode('latin-1')
        if len(src) > 6000:
            # keep a few whole procedures
            parts = src.split('\nend\n'); i = R.randrange(len(parts)); src = '\nend\n'.join(parts[i:i+3]) + '\nend\n'
        data = mutate(src)
    else: data = program().encode('latin-1')
    open(os.path.join(out, 'f%05d.icn' % n), 'wb').write(data)
