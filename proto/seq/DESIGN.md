# Running Jcon's IR with generators in the shape of Go's iter.Seq

This is a hand-over note for whoever builds a full Icon run-time system
on this idea.  It says what was established, how the prototype in this
directory works, and what the prototype leaves open.  It was written in
December 2026 against the tree at commit `b1ed0f6`.

Everything here is about a *back end*.  The front end is Jcon's own
translator, which already exists: it turns Icon source into an
intermediate representation (IR) and can write that IR as JSON.

**Since this was written** (see `tran/ir.icn`, where each is described):
the nesting property below is now a stated rule of the IR; a `Var` has
an `rval` member, set where the variable's value may be fetched at once;
a `Function` has a `suspends` member; and `ir.icn` says which operands
each operation dereferences, what a missing `failLabel` means, and that
temporaries are reused.  The IR's JSON form is at revision 1.

## The result in one paragraph

Jcon's IR can be executed by an interpreter that calls itself at each
invocation that may be resumed.  Every invocable thing (procedure,
operator, built-in function, keyword) takes a `yield` function, calls it
once for each result, and stops when `yield` returns false.  The code
that uses a result runs inside `yield`.  Resuming the generator is
returning true from `yield`; abandoning it is returning false.  The IR
says exactly where each of those happens, and a check over 6,889 real
procedures found no case where they fail to nest.  A 470-line prototype
runs the repository's hardest control-flow test correctly.

## Where things are

All paths are relative to the root of the Jcon repository
(`/Users/claude/work/jcon` on the machine where this was written).

| Path | What it is |
|------|------------|
| `proto/seq/main.go` | the prototype interpreter (Go 1.23 or later) |
| `proto/seq/stress.icn` | a stress program: recursive and abandoned generators, deep recursion |
| `proto/seq/README.md` | how to build and run the prototype |
| `tran/ir.icn` | **the definition of the IR**: every instruction and the rules it obeys. Read this first. |
| `tran/ir_json.icn` | how the IR is written as JSON (header comment) |
| `tran/jcon-ir.schema.json` | JSON Schema for that form |
| `tran/irgen.icn` | the IR generator, one procedure per kind of syntax-tree node |
| `tran/lower.icn` | how Jcon's own back end represents sites, joins and flags; useful as a second reading of what they mean |
| `tools/nestcheck.py` | checks the nesting property this design relies on |
| `tools/joincheck.py`, `tools/sitecheck.py` | check the IR's stated rules |
| `test/*.icn`, `test/*.std` | Jcon's test suite: programs and their expected output |
| `test/joins.icn` | the test of resumed control structures; the prototype passes it |
| `jcon/*.java` | Jcon's run-time system: a reference for what each operator and function does |
| `doc/` | the manual; `doc/diffs.md` lists where Jcon differs from Icon |

To get IR for a program:

```sh
bin/jcont -i prog.icn        # writes prog.json, optimized
bin/jcont -i -P prog.icn     # the same, not optimized
```

A back end should accept both.  The optimizer merges chunks and removes
unreachable ones, so optimized IR is much smaller, but it means the same.

## The IR, briefly

`tran/ir.icn` is authoritative; this is orientation.

A procedure is a set of *chunks*.  A chunk has a label and a list of
instructions, and execution begins at the chunk named `codeStart`.
Control leaves a chunk only by an instruction that names a label.
Values live in named temporaries (`Tmp`); local variables are reached by
name through `Var`, which yields a reference to the variable.

The instructions that matter for this design:

- **Invocations**: `Call`, `OpFunction`, `Key`.  Each puts a result in
  `lhs` or goes to `failLabel`.  Each may carry a `site`, a name for
  the suspended invocation.
- **`ResumeSite site`**: asks that invocation for its next result; puts
  it in `lhs` or goes to `failLabel`.
- **`Succeed expr, resumeLabel`**: the procedure produces a result.  With
  a `resumeLabel` it is a `suspend`, and execution goes on there if the
  caller asks for more.  Without one it is a `return`.
- **`Fail`**: the procedure produces nothing more.
- **`Deliver join, resumeLabel`** and **`ResumeJoin join`**: a call and a
  return inside one procedure.  An alternation, `if`, `case` or a loop
  left by `break` has several parts that can supply its result.  Each
  part delivers to the join, leaving behind where to continue;
  `ResumeJoin` goes back there.
- **`Cut joinList, siteList`**: none of these will be resumed after this
  point.  Generated where a bounded expression succeeds, at `break` and
  `next`, where a `case` clause is selected, and where a limitation
  reaches its limit.
- **`ClearFlag`, `SetFlag`, `GotoIf`**: one bit, used by repeated
  alternation.
- **`Create lhs, coexpLabel`**, **`CoRet value, resumeLabel`**,
  **`CoFail`**: a co-expression whose body is code of the same procedure.
- **`ScanSwap subject, pos`**: exchange `&subject` and `&pos` with two
  temporaries.  String scanning is spelled out with these on every path
  into and out of the scanned expression, so the back end has nothing
  implicit to restore.
- **`EnterInit startLabel`**: go to `startLabel` unless this is the
  procedure's first call (for `initial`).

A site that appears in no `ResumeSite` is never resumed.  In optimized
library code that is 79% of invocations.

## The model

### One calling convention

```go
type Yield = func(v Value) bool
type Gen   = func(args []Value, yield Yield) (last Value, ok bool)
```

A `Gen` calls `yield` for each result.  If `yield` returns false the
`Gen` must return promptly and produce nothing more.  It may also hand
back its *last* result by returning `(v, true)` without calling
`yield`; `(_, false)` means there is nothing more.

The return path is an optimization, not a necessity (see "Return"
below), but it is worth having from the start: an operator that
produces exactly one result, such as `+`, is then an ordinary function
call with no closure involved.

A built-in generator is a loop:

```go
// i to j by k
func(a []Value, yield Yield) (Value, bool) {
    for i := a[0]; i <= a[1]; i += a[2] {
        if !yield(i) { break }
    }
    return nil, false
}
```

Generators that undo something when resumed fit the same shape.  `tab`
sets `&pos`, yields, and if `yield` returns true restores `&pos` and
ends.  If `yield` returns false it does not restore, which is what Icon
requires of an abandoned generator.  Reversible assignment is the same.

### The interpreter loop

One activation of a procedure has one *frame*: temporaries, locals, the
label each join last left, the flags, and the caller's `yield`.  The
frame lives on the heap; nested runs of the loop share it.

`run(chunk, index, level)` executes instructions until the *level* it
was started for ends.  `level` is the site whose result this run is
consuming, or nothing for the run that began the procedure.  It returns
one of three signals:

| Signal | Meaning |
|--------|---------|
| *resume* | the level's own site is to produce its next result |
| *cut* | control has left this level; carries where to continue and the set of sites cut |
| *exit* | the procedure is finished; may carry its last result |

What each instruction does:

**Invocation, site never resumed.**  Call the `Gen` with a `yield` that
records the value and returns false.  Store the value and go on, or go
to `failLabel`.  Nothing nests.

**Invocation, site resumed somewhere.**  Call the `Gen` with a `yield`
that stores the value in `lhs` and calls `run` at the next instruction
with `level` = this site.

- If that inner run returns *resume*, `yield` returns true.  The signal
  carries the position after the `ResumeSite`, its `lhs` and its
  `failLabel`; `yield` keeps them for the next result.
- Otherwise `yield` records the signal and returns false.

When the `Gen` comes back:

- it was not stopped and returned a last result: store it, remember in
  the frame that this site is *done*, and go on at this level;
- it was not stopped and returned nothing: go to the `failLabel`;
- it was stopped by *exit*: return the signal;
- it was stopped by *cut*: if this run's own `level` is in the cut set,
  return the signal; otherwise continue at the position it carries.

**`ResumeSite`.**  If the site is marked *done*, clear the mark and go
to `failLabel`.  Otherwise the site must be this run's `level`; return
*resume*.

**`Cut`.**  If this run's `level` is in `siteList`, return *cut* with
the position of the next instruction.  Otherwise do nothing.  (The join
list needs no action when joins are kept as labels in the frame.)

**`Deliver` / `ResumeJoin`.**  Store the `resumeLabel` in the frame under
the join and go to the join's `successLabel`; later go to the stored
label.  An interpreter with an explicit position needs nothing more.

**`Succeed`.**  Without a `resumeLabel`, return *exit* carrying the
value.  With one, call the caller's `yield`; if it returns true go to
`resumeLabel`, otherwise return *exit*.

**`Fail`.**  Return *exit*.

**`Create`.**  Copy the frame (Icon copies the locals), and make a
co-expression whose body is `run(coexpLabel)` on the copy, on its own
stack.  `CoRet` hands a value to the activator and waits; `CoFail` ends
it.

The prototype's `run` in `main.go` is this, in about 130 lines.

### Why it is correct: the nesting property

The model needs what is waiting to be resumed to be a stack:

1. a `ResumeSite` always concerns the innermost waiting site;
2. the waiting sites a `Cut` names are all at the top;
3. an invocation does not begin again while it is still waiting.

These follow from how Icon evaluates expressions, where the most
recently suspended generator is always the first resumed.  They are
**not stated as rules in `tran/ir.icn`**.  `tools/nestcheck.py` checks
them along every path of every procedure.  Over the Icon program
library and this repository (6,889 procedures, optimized and
unoptimized) every procedure was analysed and none failed.

If the back end depends on these, run `nestcheck.py` on any IR that
comes from a changed translator.  The prototype also panics if a
`ResumeSite` arrives at the wrong level, which is a cheap run-time
assertion worth keeping in debug builds.

### What cuts and joins are for

- **Cuts are essential.**  They are the only thing that says a
  generator has been abandoned.  Without acting on them, a loop such as
  `while x := f() do ...` would leave one dead callee on the host stack
  for each iteration.
- **Joins are optional for an interpreter**, which can keep a label.
  They matter if the back end *compiles* a procedure into nested
  functions or structured code: a join is then a local function called
  from each branch.  `nestcheck.py` also confirms what that needs: every
  chunk is reached with the same things waiting, apart from what was
  waiting when its innermost join was delivered to.  So each chunk has
  one place in a tree of regions.

### Return

A `return` is always preceded by a `Cut` of everything inside its
expression, because that expression is bounded.  So by the time
`Succeed` runs, the callees it used are already gone from the host
stack; returning does not pile frames on top of dead ones.  Handing the
value back through the `Gen`'s return (the prototype's `HYBRID=1`)
saves a closure call and an unwind and nothing else.

### Relation to Icon's own interpreter

Icon's interpreter (`src/runtime/interp.r` in the Icon distribution)
already works this way underneath: it calls itself when a generator
suspends, and returns signals such as `A_Resume` and `A_Unmark_uw` to
unwind.  `Cut` gives the IR what ucode's `mark` and `unmark` say.  What
is different here is that the *library* is written in the same shape,
each generator a plain loop, and that the host's own closures and
growable stacks do the work.

## What the prototype shows

- `test/joins.icn` produces exactly `test/joins.std`, from optimized and
  from unoptimized IR, with and without the return path.  That test
  covers alternation, `if`, `case`, loops left by `break` with a
  generator as operand, repeated alternation, limitation, `next` and
  `break` out of the middle of a resumed expression, `suspend` of all of
  those, and `|@c` on a co-expression.
- `stress.icn` matches Jcon's output.  A generator abandoned on each of
  200,000 loop iterations leaves nothing behind: the deepest nesting in
  the whole run is 300, from a recursive generator 300 deep.
- Recursion 20,000 deep runs.  At default settings Jcon overflows the
  Java stack there and Icon reports error 301.

## What the prototype does not do

It implements only what those two programs use.  A full system needs
all of the following, none of which was tried.

**Values and variables.**  The prototype has integers, strings, null,
lists and procedures as Go `any`, and one kind of reference.  Icon needs
large integers, reals, csets, tables, sets, records, files, and
variables of several kinds: substrings, table elements that do not exist
yet, keywords such as `&pos` and `&subject` with their own assignment
rules.  The prototype dereferences every operand except the left of
`:=`.  The real rule involves the operator's `rval` field and the
function's `lvalset` (see `tran/ir.icn`, `tran/irgen.icn` and how
`jcon/` treats them); work that out from those sources, not from the
prototype.

**Returning variables.**  `Succeed` dereferences in the prototype.  Icon
returns a variable when the result is a global or static or an element
of a structure, and dereferences a local.

**String scanning.**  `ScanSwap` is not implemented.  It should be a
plain exchange, since the IR places it on every path, but that is
untested.

**Co-expressions.**  The prototype uses `iter.Pull`, which is enough for
`@c` and `|@c`.  Icon's are symmetric: any co-expression may activate
any other, values are transmitted in both directions (`v @ c`),
`&source` and `&current` exist, and `^c` makes a fresh copy.  That
needs each co-expression to be a goroutine with explicit hand-over, or
an equivalent, not just a pull iterator.  Note that the prototype never
stops an abandoned co-expression, so its goroutine leaks.

**Errors.**  Run-time errors with Icon's numbers and messages, error
conversion to failure (`&error`), `runerr`, `stop` and `exit`, and
termination from inside nested yields.

**Tracing and tracebacks.**  `&trace`, `&level`, procedure tracebacks,
and `&line`, `&file` from the `coord` of each instruction.  Keep an
explicit chain of frames; do not read the host stack.

**Linking.**  `Global`, `Record`, `Invocable` and `Link` declarations
are ignored by the prototype.  Several files must be combined, and
`invocable` and string invocation need a table of names.

**The rest of the IR.**  `Field`, `Deref`, `Assign`, `Move`, `RealLit`,
`CsetLit`, `Unreachable`, `Key` other than `&null` (several keywords
are generators), and procedures that take a variable number of
arguments (`accumulate`).

**The library.**  Some two hundred functions and the operators.
`jcon/*.java` and the Icon book are the references.

## Things to watch

- **Speed.**  The prototype is naive: maps for frames and names, boxed
  values, a slice allocated per call.  On a small benchmark it took 2.3
  seconds where Jcon and Icon took about half a second.  That measures
  the prototype, not the design.  Resolve names, labels and operators to
  indices when loading.
- **Host stack depth.**  Each waiting generator holds a few host frames:
  the callee, the closure, and a run of the loop.  Within one activation
  the library's deepest static nesting is 319, and three quarters of
  procedures never exceed 2.  Go's stacks grow as needed, which is a
  reason to prefer it as host.  A host with a fixed stack would need a
  limit and a clear error.
- **A run-time error inside `yield`** unwinds through callees that
  expected to be told to stop.  Decide early whether that is a panic
  recovered at the top or a signal threaded through.
- **Do not rely on one `ResumeSite` following its invocation in the same
  chunk.**  After a resumption the next result is delivered to the
  `lhs` of the `ResumeSite` and execution continues after *it*, which is
  why the *resume* signal carries a position.
- **A `Cut` may name things that are not waiting.**  Only the run's own
  `level` needs testing; the nesting property makes that sufficient.
- **`Key` has a site and a `failLabel` even for `&null`.**  Treat it as
  any other invocation.

## Checking a full implementation

The repository gives three ways, in increasing size:

1. `test/joins.icn` and `proto/seq/stress.icn`, which the prototype
   already passes.
2. The test suite: every `test/NAME.icn` with a `test/NAME.std` is a
   program and its expected output (some also read `NAME.dat`).
   `test/README.md` describes it.  A few tests are about Jcon itself or
   about the translator and do not apply to another back end.
3. The Icon program library, <https://github.com/gtownsend/icon>, 949
   translatable files.  `tools/README.md` says how to list them and
   `tools/libfiles.sh` does it.  Running them needs their inputs; the
   Icon distribution's own `tests` directory has programs with expected
   output.

Where Jcon and Icon are known to differ is in `doc/diffs.md`.  Where
Jcon's translator follows Icon's in things one might not expect, such
as `{}` being treated as an omitted expression, is in `doc/icont.md`.
