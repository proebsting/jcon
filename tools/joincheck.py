#  joincheck.py FILE.json... -- check the rules for joins, flags and cuts
#
#  Each file is IR written by "jcont -i" or the ir_json phase (the
#  ir.json and irP.json that roundtrip.sh leaves will do).  The rules,
#  from tran/ir.icn, are checked for every procedure:
#
#   1. A join's successLabel is the target of its Delivers and of nothing
#      else.
#   2. Deliver, ResumeJoin and GotoIf end their chunks.
#   3. A ResumeJoin is reached only after a Deliver for its join, with no
#      Cut that names the join in between.
#   4. A GotoIf is reached only after its flag has been cleared or set.
#   5. The code of a join is entered only at its successLabel.  That code
#      is what runs from the successLabel until the join's own ResumeJoin
#      or a Cut that names it; a Deliver to another join inside it is a
#      call, after which control comes back at the Deliver's resumeLabel.
#      The one other way in that is allowed is from the code of a join it
#      delivered to, which may leave at a Cut and go on in this code.
#   6. There is no MoveLabel or IndirectGoto: those are for Jcon's code
#      generator only.
#
#  Rules 3 to 5 follow every path, keeping apart the paths on which a
#  join holds different resumeLabels or a flag different states.  A procedure or join that needs
#  more than LIMIT steps is reported as not analysed.
#
#  Run with "python3 -I".  The exit status is 1 if a rule is broken.

import collections, json, sys

LIMIT = 1000000
stats = collections.Counter()
broken = []
EXITS = ('Succeed', 'CoRet', 'Fail', 'CoFail', 'Unreachable')
ENDS = ('Goto', 'Deliver', 'ResumeJoin', 'GotoIf')
OTHER_LABELS = ('failLabel', 'resumeLabel', 'coexpLabel', 'startLabel')


def label(x):
    return x['value'] if x else None


def step(chunks, c, held, join, deep, ends):
    """Run chunk c with the labels in held; return the (label, held) that
    follow.  join is the join whose code is being followed, or None to
    follow everything; with deep, the code of the joins it delivers to
    is followed too.  ends counts how the code of join ends."""
    out = []
    held = dict(held)

    def here():
        return tuple(sorted(held.items()))

    for i in chunks[c]:
        t = i['type']
        if t == 'Goto':
            out.append((label(i['targetLabel']), here()))
            break
        if t == 'Cut':
            names = [x['id'] for x in i['joinList']]
            if join in names:
                ends['a Cut that names it'] += 1
                break
            for n in names:
                held.pop('J' + n, None)
            continue
        if t == 'Deliver':
            k = i['join']['id']
            if join is None:
                held['J' + k] = label(i['resumeLabel'])
                out.append((label(i['join']['successLabel']), here()))
            elif k == join:
                ends['a Deliver to itself'] += 1
            else:
                # a call: go on where it returns to
                if deep:
                    h = dict(held)
                    h['J' + k] = label(i['resumeLabel'])
                    out.append((label(i['join']['successLabel']),
                                tuple(sorted(h.items()))))
                out.append((label(i['resumeLabel']), here()))
            break
        if t == 'ResumeJoin':
            k = i['join']['id']
            if join is not None and k == join:
                ends['its ResumeJoin'] += 1
            elif 'J' + k in held:
                out.append((held['J' + k], here()))
            elif join is None:
                ends['bad:' + k] += 1
            else:
                ends['the ResumeJoin of another join'] += 1
            break
        if t in ('SetFlag', 'ClearFlag'):
            held['F' + i['flag']['id']] = (t == 'SetFlag')
            continue
        if t == 'GotoIf':
            k = 'F' + i['flag']['id']
            if k in held:
                out.append((label(i['thenLabel'] if held[k] else i['elseLabel']), here()))
            else:
                if join is None:
                    ends['badflag:' + i['flag']['id']] += 1
                out.append((label(i['thenLabel']), here()))
                out.append((label(i['elseLabel']), here()))
            break
        for k in OTHER_LABELS:
            if i.get(k):
                out.append((label(i[k]), here()))
        if t in EXITS:
            ends['leaving the procedure'] += 1
            break
    return out


def liveness(chunks):
    """For each chunk, the joins and flags whose present state may still
    be used when the chunk is entered.  The state of the others is dropped
    as the paths are followed, which keeps their number down: a join that
    has failed is not named in any Cut."""
    resumes = collections.defaultdict(set)
    for L in chunks.values():
        for i in L:
            if i['type'] == 'Deliver':
                resumes[i['join']['id']].add(label(i['resumeLabel']))
    live = {c: frozenset() for c in chunks}
    none = frozenset()

    def at(*labels):
        r = set()
        for x in labels:
            r |= live.get(x, none)
        return r

    def entry(L):
        n = 0                   # the instructions that are executed
        for i in L:
            n += 1
            if i['type'] in ENDS or i['type'] in EXITS:
                break
        cur = set()
        for i in reversed(L[:n]):
            t = i['type']
            if t == 'Goto':
                cur = at(label(i['targetLabel']))
            elif t == 'Deliver':
                cur = at(label(i['join']['successLabel']))
                cur.discard('J' + i['join']['id'])
            elif t == 'ResumeJoin':
                cur = at(*resumes[i['join']['id']])
                cur.add('J' + i['join']['id'])
            elif t == 'GotoIf':
                cur = at(label(i['thenLabel']), label(i['elseLabel']))
                cur.add('F' + i['flag']['id'])
            elif t == 'Cut':
                cur -= set('J' + x['id'] for x in i['joinList'])
            elif t in ('SetFlag', 'ClearFlag'):
                cur.discard('F' + i['flag']['id'])
            else:
                cur |= at(*[label(i[x]) for x in OTHER_LABELS if i.get(x)])
        return frozenset(cur)

    changed = True
    while changed:
        changed = False
        for c, L in chunks.items():
            new = entry(L)
            if new != live[c]:
                live[c] = new
                changed = True
    return live


def follow(chunks, live, start, join, deep=False):
    """Return the chunks reached from start and how the code ended, or
    None if there are too many paths."""
    seen = set()
    region = set()
    ends = collections.Counter()
    work = [(start, ())]
    steps = 0
    while work:
        steps += 1
        if steps > LIMIT:
            return None, None
        c, held = work.pop()
        if c not in chunks:
            continue
        held = tuple(x for x in held if x[0] in live[c])
        if (c, held) in seen:
            continue
        seen.add((c, held))
        region.add(c)
        work.extend(step(chunks, c, held, join, deep, ends))
    return region, ends


def check(path, fn):
    chunks = {label(c['label']): c['insnList'] for c in fn['codeList']}
    where = '%s: %s' % (path, fn['name'])
    joins = {}
    jumps = collections.defaultdict(list)       # chunk -> (kind, target)
    for c, L in chunks.items():
        for n, i in enumerate(L):
            t = i['type']
            last = n == len(L) - 1
            if t in ('MoveLabel', 'IndirectGoto'):
                broken.append((where, 'has a ' + t))
            elif t == 'Deliver':
                j = i['join']['id']
                joins[j] = label(i['join']['successLabel'])
                stats['Delivers'] += 1
                jumps[c].append(('deliver:' + j, joins[j]))
                if not last:
                    broken.append((where, 'a Deliver does not end its chunk'))
            elif t == 'ResumeJoin':
                stats['ResumeJoins'] += 1
                if not last:
                    broken.append((where, 'a ResumeJoin does not end its chunk'))
            elif t == 'GotoIf':
                stats['GotoIfs'] += 1
                jumps[c] += [('jump', label(i['thenLabel'])), ('jump', label(i['elseLabel']))]
                if not last:
                    broken.append((where, 'a GotoIf does not end its chunk'))
            elif t == 'Cut':
                stats['Cuts'] += 1
            elif t == 'Goto':
                jumps[c].append(('jump', label(i['targetLabel'])))
            else:
                for k in ('failLabel', 'startLabel'):
                    if i.get(k):
                        jumps[c].append(('jump', label(i[k])))
                for k in ('resumeLabel', 'coexpLabel'):
                    if i.get(k):
                        jumps[c].append(('re-entry', label(i[k])))
    stats['procedures'] += 1
    stats['joins'] += len(joins)

    # rule 1
    for c in chunks:
        for kind, target in jumps[c]:
            for j, s in joins.items():
                if target == s and kind != 'deliver:' + j:
                    broken.append((where, 'the successLabel of %s is the target '
                                   'of something else, in chunk %s' % (j, c)))

    # rules 3 and 4
    live = liveness(chunks)
    reached, ends = follow(chunks, live, label(fn['codeStart']), None)
    if reached is None:
        stats['procedures not analysed (too many paths)'] += 1
        return
    stats['procedures analysed'] += 1
    for k in ends:
        if k.startswith('bad:'):
            broken.append((where, 'the ResumeJoin of %s may be reached with no '
                           'Deliver in force' % k[4:]))
        elif k.startswith('badflag:'):
            broken.append((where, 'the GotoIf of %s may be reached with the flag '
                           'neither cleared nor set' % k[8:]))

    # rule 5
    for j, s in joins.items():
        own, ends = follow(chunks, live, s, j)
        wide = follow(chunks, live, s, j, True)[0] if own is not None else None
        if own is None or wide is None:
            stats['joins not analysed (too many paths)'] += 1
            continue
        stats['joins analysed'] += 1
        for k in ends:
            stats['  joins whose code can end by ' + k] += 1
        for c in reached:
            if c in own or c in wide:
                continue
            for kind, target in jumps[c]:
                if target in own and not (target == s and kind == 'deliver:' + j):
                    broken.append((where, 'the code of %s is entered at %s from '
                                   'chunk %s' % (j, target, c)))


if __name__ == '__main__':
    for path in sys.argv[1:]:
        doc = json.load(open(path, encoding='latin-1'))
        if doc.get('format') != 'jcon-ir':
            sys.exit(path + ': not jcon-ir')
        stats['files'] += 1
        for d in doc['declarations']:
            if d['type'] == 'Function':
                check(path, d)

    for k in sorted(stats):
        print('%-52s %8d' % (k, stats[k]))
    seen = sorted(set(broken))
    print('rules broken: %d' % len(seen))
    for b in seen[:20]:
        print('  %s: %s' % b)
    sys.exit(1 if seen else 0)
