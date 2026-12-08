# An Icon interpreter written in Icon

> **Status:** this interpreter is a proof of concept.  It shows that the
> decorated syntax tree is enough to run Icon directly, and it works on
> the programs it is tested with, but it is not being developed further;
> see [What it does not do](#what-it-does-not-do) for what it does not do.

This directory holds an interpreter for Icon that is itself an Icon
program.  It walks the syntax tree that the Jcon translator's front end
(`../tran`: lexer, parser, `ast_sem`) builds and decorates.  It is built
with `icont` and run by Icon; it does not use the Jcon run-time system.

It has two uses.

A program can link it to evaluate Icon source text while it runs:

```icon
link ieval

procedure main()
   every write(icon("(1 to 3) || !\"ab\""))
end
```

The manual page [doc/eval.md](../doc/eval.md) describes
that: compiling a string to a tree, environments and their variables,
defining procedures in the text, and letting the text use chosen globals
of the program.  The header of `ieval.icn` lists the procedures.

And it runs whole programs, which checks the front end's decorated tree
by a second route: Jcon generates code from the tree by way of the
intermediate representation, and this interprets the tree directly.

```sh
iconi prog.icn arg ...
```

## Files

| File | What it is |
|------|------------|
| `ieval.icn` | the interpreter and the procedures a program calls; its header says how it works and what it does not do |
| `iconi.icn` | runs a program of one source file |
| `iconi.sh` | becomes `iconi`: sets Icon's stack sizes and runs `iconi.icx` |
| `samples/` | `calc`, `select`, `tabulate`, `rules`: small programs that use `ieval`; each begins with a description |
| `test/` | tests; `make test` runs them |

## Building

Build `../tran` first (the top-level make does both).

```sh
make            # iconi, and ieval.u1/.u2 with the front end's files beside them
make samples    # the sample programs
make test       # the tests
```

To build a program of your own that says `link ieval`:

```sh
IPATH=/path/to/this/directory icont myprog.icn
```

Icon takes its stack sizes from the environment, and the defaults are
too small for the interpreter.  `COEXPSIZE` must be at least 100000 or
nothing will compile (the message says so); raise `MSTKSIZE` too for
anything but small expressions:

```sh
COEXPSIZE=200000 MSTKSIZE=1000000 ./myprog
```

## Tests

`test/runtest` runs

- programs written to exercise the interpreter: `control.icn` (break,
  next, return, fail and suspend in every position, variables,
  dereferencing), `tables.icn` (`?t` and `!t`), `coexp.icn`,
  `initial.icn`.  Their expected output is what the same programs write
  when translated by `icont`.
- `api.icn`, which uses the library procedures, and the four samples
- 60 programs of the main test suite (`../test`) that need nothing the
  interpreter lacks, against that suite's expected output

## What it does not do

See the end of the header of `ieval.icn`.  In short: it is tens of times
slower than `icont`; a run-time error is reported as the interpreter's;
records and procedures of the interpreted text are not the host's, so
`type`, `image`, `copy` and `sort` do not treat them properly; there is
no refresh of co-expressions, no linking, and no graphics keywords.
