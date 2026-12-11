# Tools for checking the translator

These scripts check a change to the translator (`tran/`) against a large
body of Icon source: the Icon program library and the tests of the Icon
distribution, 956 files.  They are not part of the build or of the test
suite, and nothing here runs the programs that are translated.

They need an Icon source distribution, which is not included:
<https://github.com/gtownsend/icon>

Set two environment variables first:

| Variable | Meaning |
|----------|---------|
| `ICONLIB` | the root of that distribution (it has `ipl` and `tests`) |
| `WORK` | an empty directory for the results: about 1 GB for the round trips and 100 MB for each tag of `translate.sh` |

```sh
tools/libfiles.sh >$WORK/files.txt
```

Each script that takes a file does one file, so that `xargs` can run
several at once.  A whole run takes some tens of minutes.


## What a change did to the generated code

```
translate.sh TAG FILE.icn [JTRAN [old]]
compare.sh TAG1 TAG2
```

`translate.sh` writes the ucode and the class files (optimized, and not
optimized with all `-f` features) of one file under `$WORK/TAG`.  Do it
with the translator before the change and with the one after, then
compare:

```sh
cp bin/jtran /somewhere/before          # before making the change
xargs -P 8 -n 1 tools/translate.sh before <$WORK/files.txt
# ... change the translator and build it ...
xargs -P 8 -n 1 tools/translate.sh after <$WORK/files.txt
tools/compare.sh before after
```

`translate.sh` takes the translator from `bin/jtran` unless one is
named, so the first run must be made before the change, or with a saved
copy:

```sh
xargs -P 8 -n 1 -I F tools/translate.sh before F /somewhere/before
```

A change that is not meant to alter the generated code should leave
every file identical.  The files are compared byte for byte, which the
translator allows because its output does not depend on the time or the
place of the run.  Add the argument `old` for a translator that predates
the `ast_sem` phase, such as the one of the 2014 distribution.


## JSON round trips

```
roundtrip.sh FILE.icn
```

```sh
xargs -P 8 -n 1 tools/roundtrip.sh <$WORK/files.txt >$WORK/rt.log
awk '{print $2}' $WORK/rt.log | sort | uniq -c
```

For one file, this checks that the syntax tree (plain and decorated) and
the IR (optimized and not) are unchanged by being written as JSON and
read back, and that the code generated from what was read is the code
generated directly.  Each line of output is a name and "ok", or the
checks that failed; the script's header lists them.  Seven of the 956
files do not parse and are reported as SKIP.

It leaves, in `$WORK/rt/<name>/`, the files that the next two tools
read: `plain.json` and `sem.json` (syntax trees), `ir.json` and
`irP.json` (IR).


## The rules for invocation sites

```
python3 -I tools/sitecheck.py FILE.json...
```

```sh
find $WORK/rt -name 'ir*.json' | xargs python3 -I tools/sitecheck.py
```

Checks the rules that `tran/ir.icn` states for the sites of the IR: each
is invoked once and resumed in at most one place, a resumption fails to
the same label as its invocation, and a resumption is reached only when
its site is live.  The last check found the error in `next` inside the
control expression of `every` that `test/nextctl.icn` now covers.  On
the whole library it takes a few minutes.  A few very large procedures
have too many paths for it and are reported as not analysed.  It reads
`joincheck.py`, which must be in the same directory.


## That resumption is nested

```
python3 -I tools/nestcheck.py FILE.json...
```

Checks the rule of `tran/ir.icn` that what is waiting to be resumed is
a stack: a `ResumeSite` or `ResumeJoin` names what began last, the
waiting things a `Cut` names are those that began last, and nothing
begins again while it is waiting.  It also checks that each chunk is
always reached with the same things waiting, apart from what was
waiting when its innermost join was delivered to.  A back end that
keeps suspended invocations on a stack relies on this; `proto/seq` is
one.  It reads `joincheck.py`.


## The rval of a Var

```
python3 -I tools/varcheck.py FILE.json...
```

Checks what `tran/ir.icn` promises of a `Var` whose `rval` is set, that
the variable's value may be fetched there: its temporary is read at most
once, by an instruction that dereferences it, with nothing in between
that could change a variable.  On the library it takes about a minute;
a few dozen of some 54,000 such instructions have too many paths after
them and are counted as not analysed.  It reads `joincheck.py`.


## The rules for joins, flags and cuts

```
python3 -I tools/joincheck.py FILE.json...
```

```sh
find $WORK/rt -name 'ir*.json' | xargs python3 -I tools/joincheck.py
```

Checks the rules that `tran/ir.icn` states for `ir_Join`, `ir_Flag` and
`ir_Cut`: a join's successLabel is reached only by its Delivers, a
ResumeJoin only after a Deliver that no Cut has undone, a GotoIf only
after its flag was cleared or set.  It also checks what follows from
them, that the code of a join is entered only at its successLabel, and
that no MoveLabel or IndirectGoto is in the file.  Its header gives the
details.

A change to the code that `irgen.icn` generates for control structures
changes the class files, so `translate.sh` and `compare.sh` cannot vouch
for it.  What can: the test suite in its three modes, these two checkers
over the library, and `compare.sh` used only to see that the same files
translate.


## JSON Schemas

```
python3 -I tools/validate.py SCHEMA FILE.json...
```

Validates files against `tran/jcon-ast.schema.json` or
`tran/jcon-ir.schema.json` with the Python package `jsonschema`, as an
independent check on the schemas and on `test/schemachk.icn`, the
checker that the test suite uses.  The package must be installed; a
virtual environment will do:

```sh
python3 -m venv /somewhere/venv
/somewhere/venv/bin/pip install jsonschema
find $WORK/rt -name 'ir*.json' | xargs /somewhere/venv/bin/python -I \
    tools/validate.py tran/jcon-ir.schema.json
```


## Agreement with icont

These need `icont`, the translator of Icon, in the search path.
`doc/icont.md` says what they have shown.

```
icont.sh FILE.icn
fuzz.sh MODE SEED COUNT
```

`icont.sh` translates one file with `icont` and with this distribution's
translator and prints a line for each way the results differ: the
preprocessed text, whether the file is accepted, and the two ucode
files, which are compared byte for byte.  It prints nothing when the two
agree, so a run over the library should print nothing:

```sh
xargs -P 6 -n 1 tools/icont.sh <$WORK/files.txt
```

`fuzz.sh` does the same for files that `fuzz.py` makes up at random:
programs generated from the grammar (`gen`), those with preprocessor
directives (`pp`), random tokens (`soup`), generated programs with bytes
changed (`mut`), and library files with bytes changed (`lib`).  It keeps
the files on which the translators differ.

```sh
tools/fuzz.sh gen 1 3000
```

A difference that either script finds belongs in `test/icont`, as a
small program with a comment that says what differs; the test `icont`
of the test suite then keeps watch on it.
