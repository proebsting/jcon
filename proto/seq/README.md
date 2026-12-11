# A recursive interpreter for the IR, in the shape of Go's iter.Seq

This is an experiment, not part of Jcon.  `main.go` interprets the IR
that `jcont -i` writes.  Every invocable thing (procedure, operator,
built-in function) is handed a `yield` function: it calls `yield` for
each result and stops when `yield` returns false.  At an invocation that
can be resumed the interpreter calls itself from inside `yield`, to run
the code that uses the result; `ResumeSite` returns true from that call,
and a `Cut` that names the site returns false and goes on further out.
A co-expression is `iter.Pull` over the same thing.

Only what two test programs need is implemented: integers, strings,
a few operators, `write`, `writes`, `pop`, lists and co-expressions.

```sh
go build -o seq .
jcont -i ../../test/joins.icn && ./seq ../../test/joins.json   # compare with test/joins.std
jcont -i stress.icn && ./seq stress.json
HYBRID=1 ./seq stress.json    # "return" hands its value back without yield
```

The counts it prints on standard error are the nested calls of `yield`,
the last results handed back by return, the invocations that are never
resumed (which do not nest), and the deepest nesting reached.

`tools/nestcheck.py` checks, for any IR, the property this relies on:
that what is waiting to be resumed is always a stack.
