# Evaluating Icon Text at Run Time

> **Status:** this interpreter is a proof of concept.  It shows that the
> decorated syntax tree is enough to run Icon directly, and it works on
> the programs it is tested with, but it is not being developed further;
> see [Limitations](#limitations) for what it does not do.

The `interp` directory of the distribution holds an
interpreter for Icon that is itself written in Icon.
A program that links it can take Icon source text that it meets while
it runs — typed by its user, read from a file, built by the
program — and evaluate it.
The text is turned into a syntax tree by the same lexer, parser and
semantic analysis that the Jcon translator uses,
and the interpreter walks that tree.

The interpreter is an ordinary Icon program.
It is built with `icont`, not with Jcon, and what is described
here is for programs that are run by Icon.

## A first example

```icon
link ieval

procedure main()
   every write(icon("(1 to 3) || !\"ab\""))
end
```

`icon(s)` is a generator: it produces every result of
the expression in the string, here the six strings from
`1a` to `3b`.
It can be used wherever a generator can:
with `every`, limited by `\`,
in a co-expression, or as an argument that is resumed by goal-directed
evaluation.

## Compiling and evaluating

`icon` is a convenience.
The steps it takes can be taken separately:

| Procedure | What it does |
|-----------|--------------|
| `icon_compile(s)` | parses the string and returns its syntax tree. If the text is not valid Icon it fails, and the global variable `icon_errmsg` holds the message. |
| `icon_env()` | returns a new, empty environment: the variables that an expression sees. |
| `icon_eval(tree, env)` | generates the results of the tree in the environment. |
| `icon(s, env)` | does all of that for a string, compiling it the first time the string is seen. Without `env`, one environment is used for all such calls. It fails if the string does not compile. |

A tree can be evaluated any number of times, in any environment:

```icon
tree := icon_compile("x ^ 2 + 1") | stop(icon_errmsg)
env := icon_env()
every icon_set(env, "x", 1 to 5) do
   write(icon_eval(tree, env))
```

The string is an expression, or several separated by semicolons or
newlines; then the results are those of the last, as in
`{ e1; e2 }`.
It may contain loops, but not a `return`,
`suspend` or `fail`,
nor a `break` or `next` that is not inside a loop
of its own: those are rejected by `icon_compile`.

## Variables

An identifier in the text is a variable of the environment.
It need not be declared; it comes into existence, with the null value,
when it is first used, and it lasts as long as the environment.
The program reads and sets the variables with

| Procedure | What it does |
|-----------|--------------|
| `icon_set(env, name, value)` | assigns to the variable, creating it if need be |
| `icon_get(env, name)` | produces its value, or fails if there is no such variable |

```icon
env := icon_env()
icon_set(env, "words", ["to", "be", "or", "not"])
icon("n := *words", env)
write(icon_get(env, "n"))                 # 4
```

Values are not copied.
A list or table that the program puts in a variable is the same list or
table to the text, which can change it.
The built-in functions of Icon are available by their names.
Scanning is shared too: an expression that is evaluated inside
`s ? ...` in the program sees `s` as
`&subject`, and what it does to `&pos`
is done to the program's.

```icon
tree := icon_compile("tab(upto(' ')) & move(1)")
"hello world" ? {
   icon_eval(tree, env)
   write(tab(0))                          # world
   }
```

## Defining procedures in the text

| Procedure | What it does |
|-----------|--------------|
| `icon_define(env, s)` | adds the procedures, records and globals declared in the string to the environment |
| `icon_load(env, filename)` | does the same for a source file (which is preprocessed) |
| `icon_call(env, name, arg, ...)` | calls a procedure of the environment and generates its results |

`icon_define` and `icon_load` fail on an error, leaving the message in
`icon_errmsg`.
Expressions evaluated in the environment can call what was defined:

```icon
icon_define(env, "procedure sq(n)\n   return n * n\nend") | stop(icon_errmsg)
write(icon("sq(12)", env))
write(icon_call(env, "sq", 12))
```

## Letting the text use the program's own globals

The text cannot see the variables or procedures of the program that
evaluates it, unless the program allows it, name by name:

```icon
link ieval

global count

procedure double(x)
   return 2 * x
end

procedure main()
   local env
   env := icon_env()
   count := 0
   icon_allow(env, "count", "double")
   every icon("count +:= double(1 to 3)", env)
   write(count)                           # 12
end
```

After `icon_allow`, an identifier with one of those names
that is not a variable of the environment *is* the program's
global: assigning to it assigns to the program's variable.
A name that is not on the list stays private to the text, so a
misspelling cannot reach into the program.

## Building a program that uses it

Build the translator and the interpreter, in that order
(the top-level `make` does both):

```sh
cd tran; make
cd ../interp; make
```

That leaves `ieval.u1` and `ieval.u2` in
`interp`, with the files of the translator's front end beside
them.  A program says `link ieval` and is built with that
directory in `IPATH`:

```sh
IPATH=/path/to/jcon/interp icont myprog.icn
```

Two things about running it need attention.

**Stack sizes.**
Icon takes the sizes of its stacks from the environment when a program
starts, and the defaults are too small.
`COEXPSIZE` must be at least 100000;
if it is not, the procedures that compile fail and
`icon_errmsg` says so.
`MSTKSIZE` should be raised as well for anything but small
expressions, or evaluation can end with
"evaluation stack overflow":

```sh
COEXPSIZE=200000 MSTKSIZE=1000000 ./myprog
```

**Names.**
Linking the interpreter adds its global names to the program.
Those meant to be used begin with `icon`;
the interpreter's own begin with `ev_`;
and the translator's front end brings names that begin with
`a_`, `lex_`, `parse_`,
`preproc_`, `sem_` and `yy`.
The front end's files have plain names such as `parse.u1`
and `lexer.u1`, which matters if the program has files of the
same names.

## Sample programs

These are in `interp/samples`;
`make samples` in `interp` builds them.

| Program | What it shows |
|---------|---------------|
| `calc` | A calculator whose language is Icon. Each line of input is evaluated and all of its results are written; variables last from line to line. About a dozen lines of code. |
| `select` | Writes the lines of its input for which an expression given on the command line succeeds. The expression is evaluated with the line as the subject of scanning. |
| `tabulate` | Tabulates expressions in `x` over a range, compiling each once and evaluating it for every value. |
| `rules` | A program that takes part of its logic from text supplied when it runs. The text defines a procedure, which the program calls, and may use one procedure and one global variable of the program that the program has allowed. |

The whole of `calc`, without its comments:

```icon
link ieval

procedure main()
   local env, line, tree, n

   env := icon_env()
   while line := read() do {
      if tree := icon_compile(line) then {
         n := 0
         every write("   ", image(icon_eval(tree, env))) do n +:= 1
         if n = 0 then write("   (no result)")
         }
      else write("   ", icon_errmsg)
      }
end
```

A session with it, and uses of two of the others:

```
$ samples/calc
x := 6 * 7
   42
x + (1 to 3)
   43
   44
   45
upto('aeiou', "calculator")
   2
   5
   7
   9
x > 100
   (no result)
```

```
$ samples/select 'find("procedure") & n > 10' <samples/select.icn
procedure main(args)

$ samples/tabulate 1 4 'x ^ 2' 'x % 2 = 0 & "even"' '1 to x'
x     x ^ 2                 x % 2 = 0 & "even"    1 to x
1     1                     -                     1
2     4                     even                  1 2
3     9                     -                     1 2 3
4     16                    even                  1 2 3 4
```

## Running a whole program

`interp/iconi` runs a complete Icon program of one source
file with the interpreter:

```sh
interp/iconi prog.icn arg ...
```

It is useful for trying the interpreter and as a check on it;
it is far slower than `icont` or Jcon.

## Limitations

- It is slow: on small benchmarks, some tens of times slower than
  the same code translated by `icont`.
- A run-time error in the evaluated text ends the program, as any
  run-time error does, and it is reported as an error in
  `ieval.icn`, not at the place in the text.
- A record or procedure that is defined in the text is not a record
  or procedure of the host program.  `type`,
  `image`, `copy`, `sort`,
  `proc` and `args` do not treat such values
  properly, and `r.f` in the text does not work on a record
  of the program.
- Co-expressions are supported, but not the refresh operation
  (`^c`).
- `link` declarations are ignored, string invocation finds
  only built-in functions, and `&trace` traces the
  interpreter itself.
- The graphics keywords are not supported.

The header of `interp/ieval.icn` describes how the
interpreter works.
