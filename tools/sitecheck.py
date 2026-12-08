#  sitecheck.py FILE.json... -- check the rules for invocation sites
#
#  Each file is IR written by "jcont -i" or the ir_json phase (the
#  ir.json and irP.json that roundtrip.sh leaves will do).  The rules,
#  from tran/ir.icn, are checked for every procedure:
#
#   1. A site is in exactly one invoking instruction (Call, OpFunction or
#      Key) and in at most one ResumeSite.
#   2. A ResumeSite has the same failLabel as its invocation, where the
#      invocation has one.
#   3. A ResumeSite is reached only after its site's invocation has
#      produced a result, and not after either has failed.
#
#  The third is a dataflow analysis: along every path from the procedure's
#  entry, the set of sites that are certainly live is followed.  Paths
#  through an IndirectGoto are kept apart by the label that each label
#  temporary holds, since which invocations are live depends on it.  A
#  procedure that needs more than LIMIT steps is reported as not analysed.
#
#  Run with "python3 -I".  The exit status is 1 if a rule is broken.

import collections, json, sys

LIMIT = 2000000
INVOKE = ('Call', 'OpFunction', 'Key')
stats = collections.Counter()
broken = []


def label(x):
    return x['value'] if x else None


def check(path, fn):
    chunks = {label(c['label']): c['insnList'] for c in fn['codeList']}
    where = '%s: %s' % (path, fn['name'])

    # rules 1 and 2
    invoked = collections.defaultdict(list)
    resumed = collections.defaultdict(list)
    for insns in chunks.values():
        for i in insns:
            if i['type'] in INVOKE:
                stats['invocations'] += 1
                if i.get('site'):
                    invoked[i['site']['id']].append(i)
            elif i['type'] == 'ResumeSite':
                resumed[i['site']['id']].append(i)
    stats['sites'] += len(invoked)
    stats['sites never resumed'] += sum(1 for s in invoked if s not in resumed)
    for s, L in invoked.items():
        if len(L) != 1:
            broken.append((where, s, 'is in %d invocations' % len(L)))
    for s, L in resumed.items():
        stats['resumptions'] += len(L)
        if len(L) != 1:
            broken.append((where, s, 'is in %d ResumeSites' % len(L)))
        if s not in invoked:
            broken.append((where, s, 'is resumed but never invoked'))
            continue
        want = label(invoked[s][0].get('failLabel'))
        for r in L:
            if want is not None and label(r.get('failLabel')) != want:
                broken.append((where, s, 'fails to %s when resumed but to %s '
                               'when invoked' % (label(r.get('failLabel')), want)))

    # rule 3
    live_in = {}
    work = []

    def flow(target, locs, live):
        if target not in chunks:
            return
        k = (target, locs)
        old = live_in.get(k)
        new = live if old is None else old & live
        if new != old:
            live_in[k] = new
            work.append(k)

    def run(start, locs, live, report):
        held = dict(locs)

        def here():
            return tuple(sorted(held.items()))

        for i in chunks[start]:
            t = i['type']
            if t == 'Goto':
                flow(label(i['targetLabel']), here(), live)
                return
            if t == 'IndirectGoto':
                name = i['targetTmpLabel']['name']
                if name in held:
                    flow(held[name], here(), live)
                return
            if t == 'MoveLabel':
                held[i['lhs']['name']] = label(i['label'])
            elif t in INVOKE or t == 'ResumeSite':
                site = i['site']['id'] if i.get('site') else None
                if t == 'ResumeSite' and report and site not in live:
                    broken.append((where, site, 'may be resumed when it is '
                                   'not live, in chunk ' + start))
                fail = label(i.get('failLabel'))
                if fail:
                    flow(fail, here(), live - {site})
                if site:
                    live = live | {site}
            elif t == 'Field':
                if i.get('failLabel'):
                    flow(label(i['failLabel']), here(), live)
            elif t in ('Succeed', 'CoRet'):
                if i.get('resumeLabel'):
                    flow(label(i['resumeLabel']), here(), live)
                return
            elif t == 'Create':
                flow(label(i['coexpLabel']), here(), live)
            elif t == 'EnterInit':
                flow(label(i['startLabel']), here(), live)
            elif t in ('Fail', 'CoFail', 'Unreachable'):
                return

    flow(label(fn['codeStart']), (), frozenset())
    steps = 0
    while work:
        steps += 1
        if steps > LIMIT:
            stats['procedures not analysed (too many paths)'] += 1
            return
        start, locs = work.pop()
        run(start, locs, live_in[(start, locs)], False)
    stats['procedures analysed'] += 1
    for (start, locs), live in list(live_in.items()):
        run(start, locs, live, True)


for path in sys.argv[1:]:
    doc = json.load(open(path, encoding='latin-1'))
    if doc.get('format') != 'jcon-ir':
        sys.exit(path + ': not jcon-ir')
    stats['files'] += 1
    for d in doc['declarations']:
        if d['type'] == 'Function':
            check(path, d)

for k in sorted(stats):
    print('%-42s %8d' % (k, stats[k]))
seen = sorted(set(broken))
print('rules broken: %d' % len(seen))
for b in seen[:20]:
    print('  %s: %s %s' % b)
sys.exit(1 if seen else 0)
