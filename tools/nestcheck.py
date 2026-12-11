#  nestcheck.py FILE.json... -- check that resumption in the IR is nested
#
#  Each file is IR written by "jcont -i" or the ir_json phase.  This
#  follows every path through each procedure, keeping a stack of what is
#  waiting to be resumed: the invocation sites that have produced a
#  result and the joins that have been delivered to.  It is a model of the
#  host stack of an interpreter that recurses at each invocation that can
#  be resumed (see proto/seq).  It checks that
#
#   1. a ResumeSite or ResumeJoin names what is innermost on the stack;
#   2. what a Cut names and is waiting is all at the top of the stack;
#   3. an invocation or Deliver does not begin again what is waiting;
#   4. every chunk is always reached with the same things waiting, apart
#      from what was waiting when the innermost join was delivered to.
#
#  ir.icn does not state these as rules; they follow from the way Icon
#  expressions are evaluated, and this checks that the IR generator and
#  the optimizer keep them.  joincheck.py must be beside this file.
#
#  Run with "python3 -I".  The exit status is 1 if a check fails.

import collections, importlib.util, json, os, sys

_spec = importlib.util.spec_from_file_location('joincheck', os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'joincheck.py'))
joincheck = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(joincheck)

LIMIT = 400000
INVOKE = ('Call', 'OpFunction', 'Key')
stats = collections.Counter(); bad = collections.Counter(); examples = {}
depths = collections.Counter()

def label(x): return x['value'] if x else None

def check(path, fn):
    chunks = {label(c['label']): c['insnList'] for c in fn['codeList']}
    where = '%s: %s' % (os.path.basename(os.path.dirname(path)), fn['name'])
    resumable = set()
    ninv = 0
    for L in chunks.values():
        for i in L:
            if i['type'] == 'ResumeSite': resumable.add(i['site']['id'])
    for L in chunks.values():
        for i in L:
            if i['type'] in INVOKE:
                stats['invocations'] += 1
                if i.get('site') and i['site']['id'] in resumable: stats['invocations that can be resumed'] += 1
    live = joincheck.liveness(chunks)
    seen = set(); work = []
    shapes = collections.defaultdict(set)
    maxdepth = 0
    def report(kind, c):
        bad[kind] += 1
        examples.setdefault(kind, (where, c))
    def flow(target, stack, flags):
        if target not in chunks: return
        flags = tuple(x for x in flags if x[0] in live[target])
        k = (target, stack, flags)
        if k not in seen:
            seen.add(k); work.append(k)
    def run(c, stack, flags):
        nonlocal maxdepth
        flags = dict(flags)
        fl = lambda: tuple(sorted(flags.items()))
        shapes[c].add(tuple(x[:2] for x in stack))
        for i in chunks[c]:
            t = i['type']
            maxdepth = max(maxdepth, len(stack))
            if t == 'Goto':
                flow(label(i['targetLabel']), stack, fl()); return
            if t == 'Deliver':
                j = i['join']['id']
                if any(x[:2] == ('J', j) for x in stack): report('Deliver to a join already entered', c); return
                flow(label(i['join']['successLabel']), stack + (('J', j, label(i['resumeLabel'])),), fl()); return
            if t == 'ResumeJoin':
                j = i['join']['id']
                if not stack or stack[-1][:2] != ('J', j):
                    report('ResumeJoin of a join that is not innermost' if any(x[:2] == ('J', j) for x in stack) else 'ResumeJoin of a join not entered', c); return
                flow(stack[-1][2], stack[:-1], fl()); return
            if t == 'GotoIf':
                k = 'F' + i['flag']['id']
                if flags.get(k, True): flow(label(i['thenLabel']), stack, fl())
                if not flags.get(k, False): flow(label(i['elseLabel']), stack, fl())
                return
            if t in ('SetFlag', 'ClearFlag'):
                flags['F' + i['flag']['id']] = (t == 'SetFlag'); continue
            if t == 'Cut':
                named = set(('J', x['id']) for x in i['joinList']) | set(('S', x['id']) for x in i['siteList'])
                stats['Cuts executed (path states)'] += 1
                n = 0
                while stack and stack[-1][:2] in named: stack = stack[:-1]; n += 1
                depths[n] += 1
                if any(x[:2] in named for x in stack): report('Cut of something that is not innermost', c); return
                continue
            if t in INVOKE:
                s = i['site']['id'] if i.get('site') else None
                if i.get('failLabel'): flow(label(i['failLabel']), stack, fl())
                if s in resumable:
                    if ('S', s) in stack: report('invocation begun again while suspended', c); return
                    stack = stack + (('S', s),)
                continue
            if t == 'ResumeSite':
                s = i['site']['id']
                if not stack or stack[-1] != ('S', s):
                    report('ResumeSite of a site that is not innermost' if ('S', s) in stack else 'ResumeSite of a site not suspended', c); return
                if i.get('failLabel'): flow(label(i['failLabel']), stack[:-1], fl())
                continue
            if t == 'Field':
                if i.get('failLabel'): flow(label(i['failLabel']), stack, fl())
                continue
            if t in ('Succeed', 'CoRet'):
                stats['%s reached with %s' % (t, 'something suspended' if stack else 'nothing suspended')] += 1
                if i.get('resumeLabel'): flow(label(i['resumeLabel']), stack, fl())
                return
            if t == 'Create':
                flow(label(i['coexpLabel']), (), fl()); continue
            if t == 'EnterInit':
                flow(label(i['startLabel']), stack, fl()); continue
            if t in ('Fail', 'CoFail', 'Unreachable'): return
    flow(label(fn['codeStart']), (), ())
    steps = 0
    while work:
        steps += 1
        if steps > LIMIT:
            stats['procedures not analysed (too many paths)'] += 1; return
        run(*work.pop())
    stats['procedures analysed'] += 1
    stats['deepest nesting: %2d' % maxdepth] += 1
    for c, sh in shapes.items():
        stats['chunks reached'] += 1
        if len(sh) > 1:
            stats['chunks reached at more than one nesting'] += 1
            # the nesting inside the innermost join
            def inner(s):
                for n in range(len(s) - 1, -1, -1):
                    if s[n][0] == 'J': return s[n:]
                return s
            if len(set(inner(s) for s in sh)) > 1:
                stats['  and still more than one inside the innermost join'] += 1
                examples.setdefault('several nestings', (where, c, sorted(sh)[:3]))

for path in sys.argv[1:]:
    doc = json.load(open(path, encoding='latin-1'))
    stats['files'] += 1
    for d in doc['declarations']:
        if d['type'] == 'Function': check(path, d)
for k in sorted(stats): print('%-58s %8d' % (k, stats[k]))
print('levels left by a Cut:', sorted(depths.items()))
print('checks failed:', dict(bad))
for k, v in examples.items(): print('  e.g.', k, v)
sys.exit(1 if bad or 'several nestings' in examples else 0)
