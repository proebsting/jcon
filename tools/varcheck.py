#  varcheck.py FILE.json... -- check the "rval" of Var instructions
#
#  Each file is IR written by "jcont -i" or the ir_json phase.  A Var
#  whose rval is set says that the variable's value may be fetched there
#  (see ir_Var in tran/ir.icn).  For each such Var this follows every
#  path from it and checks that
#
#   1. the instruction that reads the temporary dereferences it: an
#      operand of an OpFunction that the operator dereferences, the fn of
#      a Call, an element of a MakeList, the expr of a Field, or a Deref;
#   2. nothing that could change a variable is executed before that:
#      only Var, the literals, Key, Move of another temporary, Cut, and
#      transfers of control;
#   3. the temporary is not read a second time before it is assigned.
#
#  A path ends where the temporary is assigned again.  Paths are kept
#  apart by the label that each join was last left, so that a ResumeJoin
#  is followed to where it goes; one whose Deliver came before the Var is
#  followed to every label left for its join.  A Var that needs more
#  than LIMIT steps is counted as not analysed.  joincheck.py must be
#  beside this file.
#
#  Run with "python3 -I".  The exit status is 1 if a check fails.

import collections, importlib.util, json, os, sys

_spec = importlib.util.spec_from_file_location('joincheck', os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'joincheck.py'))
joincheck = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(joincheck)

LIMIT = 200000
stats = collections.Counter()
broken = []
INERT = ('Var', 'IntLit', 'RealLit', 'StrLit', 'CsetLit', 'Key', 'Cut',
         'ClearFlag', 'SetFlag')
LABELS = ('targetLabel', 'failLabel', 'resumeLabel', 'startLabel',
          'coexpLabel', 'thenLabel', 'elseLabel')
KEEPS_FIRST = ('[]', '[:]', '[+:]', '[-:]', '!', '?')


def label(x):
    return x['value'] if x else None


def name(x):
    return x['name'] if isinstance(x, dict) and x.get('type') == 'Tmp' else None


def reads(i):
    """The temporaries instruction i reads, each with whether it is
    dereferenced."""
    t = i['type']
    out = []
    if t == 'OpFunction':
        op, arity, rval = i['fn']['name'], i['fn']['arity'], i['fn']['rval']
        for n, a in enumerate(i['argList']):
            keep = False
            if n == 0 and (':=' in op or op in ('<-', ':?')):
                keep = True
            elif op in (':=:', '<->'):
                keep = True
            elif arity == 1 and op in ('/', '\\'):
                keep = True
            elif n == 0 and rval is None and (
                    op in KEEPS_FIRST[:4] or (arity == 1 and op in ('!', '?'))):
                keep = True
            out.append((name(a), not keep))
    elif t == 'Call':
        out.append((name(i['fn']), True))
        out += [(name(a), False) for a in i['argList']]
    elif t == 'MakeList':
        out += [(name(a), True) for a in i['valueList']]
    elif t == 'Field':
        out.append((name(i['expr']), True))
    elif t == 'Deref':
        out.append((name(i['value']), True))
    else:
        for k in ('rhs', 'value', 'expr', 'subject', 'pos', 'target'):
            if name(i.get(k)):
                out.append((name(i[k]), False))
    return [x for x in out if x[0]]


def successors(chunks, resumes, c, n, held):
    """Where control may go after instruction n of chunk c, as (chunk,
    index, held); held is the label each join was last left, as a sorted
    tuple of pairs."""
    i = chunks[c][n]
    t = i['type']
    out = [label(i[k]) for k in LABELS if i.get(k)]
    if t == 'Deliver':
        out = [label(i['join']['successLabel'])]
        h = dict(held)
        h[i['join']['id']] = label(i['resumeLabel'])
        held = tuple(sorted(h.items()))
    elif t == 'ResumeJoin':
        h = dict(held)
        out = [h[i['join']['id']]] if i['join']['id'] in h else \
            resumes[i['join']['id']]
    elif t == 'Cut':
        cut = set(x['id'] for x in i['joinList'])
        held = tuple(x for x in held if x[0] not in cut)
    out = [(x, 0, held) for x in out if x in chunks]
    if t not in ('Goto', 'Deliver', 'ResumeJoin', 'GotoIf', 'Succeed', 'CoRet',
                 'Fail', 'CoFail', 'Unreachable') and n + 1 < len(chunks[c]):
        out.append((c, n + 1, held))
    return out


def check(path, fn):
    chunks = {label(c['label']): c['insnList'] for c in fn['codeList']}
    resumes = collections.defaultdict(list)
    for L in chunks.values():
        for i in L:
            if i['type'] == 'Deliver':
                resumes[i['join']['id']].append(label(i['resumeLabel']))
    live = joincheck.liveness(chunks)
    for c, L in chunks.items():
        for n, i in enumerate(L):
            if i['type'] != 'Var':
                continue
            stats['Vars'] += 1
            if not i.get('rval'):
                continue
            stats['Vars with rval'] += 1
            tmp = name(i.get('lhs'))
            if tmp is None:
                stats['  whose result is not wanted'] += 1
                continue
            where = '%s: %s: %s in chunk %s' % (path, fn['name'], i['name'], c)
            one(chunks, resumes, live, c, n, tmp, where)


def one(chunks, resumes, live, c, n, tmp, where):
    # before the reader: (chunk, index, False, held); after it: True
    seen = set()
    work = [(x, y, False, h) for x, y, h in successors(chunks, resumes, c, n, ())]
    found = False
    while work:
        c, n, after, held = work.pop()
        if n == 0:
            # forget the joins that cannot be resumed from here
            held = tuple(x for x in held if 'J' + x[0] in live[c])
        k = (c, n, after, held)
        if k in seen:
            continue
        seen.add(k)
        if len(seen) > LIMIT:
            stats['  not analysed (too many paths)'] += 1
            return
        i = chunks[c][n]
        t = i['type']
        r = [d for x, d in reads(i) if x == tmp]
        if r:
            if after:
                broken.append((where, 'is read by a %s after it may have '
                               'changed, or for a second time' % t))
                continue
            if len(r) > 1 or not r[0]:
                broken.append((where, 'is read by a %s that does not '
                               'dereference it' % t))
                continue
            found = True
            after = True
        elif not after and t not in INERT and not (
                t in ('Goto', 'Deliver', 'ResumeJoin', 'GotoIf') or
                (t == 'Move' and name(i.get('lhs')) != tmp)):
            # something may change the variable: no reading may follow
            after = True
        if name(i.get('lhs')) == tmp:
            if not after:
                stats['  assigned again before being read'] += 1
            continue
        if t in ('Fail', 'CoFail', 'Unreachable'):
            continue
        work += [(x, y, after, h)
                 for x, y, h in successors(chunks, resumes, c, n, held)]
    if not found:
        stats['  never read'] += 1


for path in sys.argv[1:]:
    doc = json.load(open(path, encoding='latin-1'))
    if doc.get('format') != 'jcon-ir':
        sys.exit(path + ': not jcon-ir')
    stats['files'] += 1
    for d in doc['declarations']:
        if d['type'] == 'Function':
            stats['procedures'] += 1
            if d.get('suspends'):
                stats['procedures that may suspend'] += 1
            check(path, d)

for k in sorted(stats, key=lambda x: x.strip()):
    print('%-42s %8d' % (k, stats[k]))
seen = sorted(set(broken))
print('checks failed: %d' % len(seen))
for b in seen[:20]:
    print('  %s %s' % b)
sys.exit(1 if seen else 0)
