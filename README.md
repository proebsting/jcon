# Jcon

JCON 2.2+git  
September 10, 1999  
September 5, 2014  
December 8, 2026

This is Jcon, a Java implementation of the Icon programming language.
It was written in 1997-1999.  In 2026 its translator was reworked so
that the front end can serve other systems, and an Icon interpreter
written in Icon was added; [Changes of 2026](#changes-of-2026-a-front-end-that-other-systems-can-use)
below describes that work.
The graphics facilities have not been revisited.

The documentation is in the `html` directory, written in Markdown;
start at [html/index.md](html/index.md).  The Jcon website is
<http://www.cs.arizona.edu/icon/jcon/>.

Jcon can be freely redistributed; see the [COPYRIGHT](COPYRIGHT) file.

Gregg Townsend and Todd Proebsting  
Department of Computer Science  
The University of Arizona  
Tucson, Arizona, USA  
icon-project@cs.arizona.edu


## Quick installation summary

Jcon requires:

- A Unix system with a POSIX shell (`/bin/sh`)
- Version 9 of Icon (<http://www.cs.arizona.edu/icon/current>)
- Java 8 or newer

The work of 2026 was tested with Icon 9.5.25a and Java 27 on macOS,
using the automated test suite; older versions of Java were not tried
again.

The `icont`, `javac`, `java`, and `jar` programs must be in the search
path.  Go to the top level of the Jcon distribution and type

```sh
make
```

There are no configuration options.

When the build completes, the `bin` directory contains everything
needed to run Jcon.  It can be used in place or copied elsewhere.
The rest of the Jcon distribution can be deleted if no longer wanted,
although you may wish to save the `html` (documentation) directory.
[html/install.md](html/install.md) has the details.


## Changes of 2026: a front end that other systems can use

The translator (`tran/`) has been reworked so that its front end can
serve a system other than Jcon.  The two sections below describe the
work; in brief:

- The syntax tree can be written as JSON and read back, and a new
  phase, `ast_sem`, decorates it with what the language defines:
  scopes, loop targets, boundedness, and what each expression can
  produce.  The code generators no longer work these out themselves.

- The intermediate representation no longer presumes the Jcon run-time
  system.  Resumable invocations are named ("sites"), and so are the
  places where the branches of a control structure meet ("joins").
  It too can be written as JSON and read back.

- Jcon itself is built from the same representations.  The step that
  turns them into what its code generator has always compiled is
  `tran/lower.icn`.

- `tools/` checks a change to the translator against the Icon program
  library; see [tools/README.md](tools/README.md).

- `interp/` is an interpreter for Icon, written in Icon, that walks the
  decorated syntax tree.  A program can link it to evaluate Icon text
  while it runs; see [interp/README.md](interp/README.md) and the manual page
  [html/eval.md](html/eval.md).

Each JSON form has a JSON Schema in `tran/`, and a version and revision
whose rule is given in `tran/ast.icn`.  [TODO](TODO) lists what was
considered and put off.

A few things the translator does have changed along the way.  Errors
that the Icon translator reports are now reported by `ast_sem`, with
Icon's wording: `break` or `next` outside a loop (or inside a `create`
but aimed at a loop outside it), redeclarations, an invalid keyword.
`next` in the control expression of `every` or `suspend` fails that
expression, as in Icon (`test/nextctl.icn`).  A real literal keeps all
its digits.  A variable that a procedure suspends stays a variable, as
one that it returns does (`test/suspvar.icn`).


## The syntax tree

```sh
jcont -a f.icn      # writes the syntax tree of f.icn to f.json
jcont -A f.icn      # writes it decorated by ast_sem
jcont f.json        # builds the program from either file
```

The phases are `ast_json`, `json_ast` and `ast_sem`.
`tran/ast_json.icn` describes the JSON form and
`tran/jcon-ast.schema.json` is its schema; the member names are the
field names of the records in `tran/ast.icn`.

`ast_sem` fills in the "semantics" of every expression.  Its header
(`tran/ast_sem.icn`) is the reference; this is what is recorded.

For every expression:

| Member | What it says |
|--------|--------------|
| `used_as` | whether the context may want a variable |
| `boundedness` | whether the context can resume it |
| `needs` | `"nothing"`, `"success"` or `"value"`: what the context uses of its outcome |
| `results` | `"none"`, `"one"`, `"at_most_one"` or `"any_number"` |
| `yields` | whether a result can be a variable |
| `reachable` | whether it can ever be evaluated |
| `escapes` | the ways control can leave it otherwise: break, fail, next, return, suspend |

And for particular kinds of node:

| Node | What is recorded |
|------|------------------|
| an identifier | its scope, the kind of global it is, and its declaration |
| a loop, `break`, `next`, `return` and a scanning expression | the loop a break or next is aimed at, the breaks that exit each loop, and the scanning expressions that are left |
| a `create`, and `p{...}` | the local names the co-expression copies |
| a procedure | the globals and undeclared names it uses, the names used as variables, and the names that appear in a create |

The rules are conservative and know nothing of a run-time system: a
call may produce any number of results, and a keyword that is not of
the Icon language is assumed to be able to do anything.  Which keywords
are valid is left to the code generator.


## The intermediate representation: sites and joins

The translator (`tran/`) turns each procedure into an intermediate
representation, the IR, of labeled chunks of instructions
(`tran/ir.icn`).  The stages are run as a pipeline by `bin/jcont`:

```
preproc : yylex : parse : ast_sem : ast2ir : optim -O : bc_File
```

### Sites

Calls, operators and keywords are carried out by the run-time system,
and some of them are generators that can be asked for another result.
The IR used to say this in terms of the Jcon run-time system: an
invocation returned a "closure", an object that served both as the
result's value and as the thing to resume, and the instruction
`ir_ResumeValue` resumed that value.  The IR now names the invocation
instead, so that it does not presume how a suspended invocation is
represented:

```
ir_Site(id, tmp)
    The name of one invocation that may be resumed.

ir_Call, ir_OpFunction, ir_Key (..., lhs, ..., failLabel, site)
    Put the result in lhs, or go to failLabel.  site is null if the
    invocation cannot be resumed.

ir_ResumeSite(coord, lhs, site, failLabel)
    Put the next result of the invocation named by site in lhs, or go
    to failLabel if there is none.
```

The rules for sites:

- A site appears in exactly one invoking instruction and in at most one
  `ir_ResumeSite`.  It is not a value: it cannot be moved, passed as an
  argument or assigned.

- An `ir_ResumeSite` is reached only after its site's invocation has
  produced a result.  Each execution of the invoking instruction begins
  the site afresh.

- A keyword is resumed with `ir_ResumeSite` unless the Icon language
  says it has no further result: of its keywords only `&allocated`,
  `&collections`, `&features`, `&regions` and `&storage` are
  generators.  A keyword that is not of the language, such as a
  graphics keyword or one that a run-time system adds, is treated as a
  generator; resuming one that is not simply fails.

- An invocation with no site, or with a site that is in no
  `ir_ResumeSite`, is never resumed.  After optimization about half of
  all sites are like that.

- An `ir_ResumeSite` has the same failLabel as its invocation, where
  the invocation has one.  (The optimizer removes an invocation's
  failLabel when failing would only go on to the next instruction.)

- The id is unique within the procedure.  The tmp is a temporary that
  is free for the code generator's use while the site may be resumed;
  a code generator may ignore it.

Labels are not marked as an expression's "start" or "resume".  Going
back into an expression for another result is an ordinary transfer to a
label; only the generators of the run-time system have sites.

### Joins, flags and cuts

An alternation, an `if`, a `case`, and a loop that is left by `break`
all have several places that can produce the construct's result, and
resuming the construct must go back to the one that did.  The IR used
to say this with a label held in a temporary and a jump through it.  It
now says it as a call and a return:

```
ir_Join(id, successLabel, tmp)
    The name of a place where several paths deliver a result.

ir_Deliver(coord, join, resumeLabel)
    Go to the join's successLabel; when the join is resumed, go on at
    resumeLabel.

ir_ResumeJoin(coord, join)
    Go to the resumeLabel of the Deliver that last reached the join.
```

Repeated alternation, `|e`, only has to remember whether `e` produced a
result the last time it was started, and uses a flag:

```
ir_Flag(id, tmp)
ir_ClearFlag(coord, flag)
ir_SetFlag(coord, flag)
ir_GotoIf(coord, flag, thenLabel, elseLabel)
```

Where control leaves an expression that will not be resumed, the IR
says which joins and sites are thereby finished:

```
ir_Cut(coord, joinList, siteList)
    None of these will be resumed from here on, unless it is first
    delivered to or invoked again.
```

A Cut is generated where a bounded expression succeeds, at `break` and
`next`, where a case clause is selected, and where a limitation reaches
its limit.  Nothing is generated where an expression fails, since what
is inside it has then failed too.  A Cut does nothing in Jcon; a code
generator that keeps state for a join or a suspended invocation can
release it there.

The rules:

- A join's successLabel is the target of that join's Delivers and of
  nothing else.

- An `ir_ResumeJoin` is reached only after a Deliver to its join, with
  no Cut that names the join in between.  An `ir_GotoIf` is reached
  only after its flag has been cleared or set.

- `ir_Deliver`, `ir_ResumeJoin` and `ir_GotoIf` end their chunks.

- A join or a flag is not a value.  Its id is unique within the
  procedure, and its tmp is free for the code generator's use, as a
  site's is.

It follows that the code from a join's successLabel to its ResumeJoin
or to a Cut that names it is entered only at the successLabel (a
Deliver to another join inside it being a call that comes back at the
Deliver's resumeLabel).  A code generator can therefore treat that code
as a nested function, or keep a stack of resumeLabels, or hold one
label per join as Jcon does.  As the code is generated now, each join
has one `ir_ResumeJoin` and each flag one `ir_GotoIf`, but that is not
a rule.  `tools/joincheck.py` checks the rules and the single entry.

### Lowering for Jcon

The Jcon code generator still compiles the old form.  At the start of
`bc_File`, `ir_lower` (`tran/lower.icn`) rewrites each procedure: an
invocation with a site puts its closure in the site's tmp and then
moves it to lhs, and `ir_ResumeSite` becomes `ir_ResumeValue` on that
tmp; a Deliver stores its resumeLabel in the join's tmp and jumps, a
ResumeJoin jumps through that tmp, a flag is a label temporary that
holds one of the GotoIf's two labels, and a Cut is dropped.
`ir_MoveLabel`, `ir_IndirectGoto` and `ir_TmpLabel` exist only below
that step: they are not in the IR that is written as JSON.  The class
files were, byte for byte, what they were before sites were introduced.
With joins they are not: an `if` and a `break` now deliver where the
chosen branch or the operand succeeds rather than where it starts, and
the code is laid out in a different order.

### The IR as JSON, as text and as a graph

The IR can be written as JSON and read back:

```sh
jcont -i f.icn      # writes the IR of f.icn, optimized, to f.json
jcont -P -i f.icn   # writes it without optimizing it
jcont f.json        # builds the program from that file
```

The translator phases are `ir_json` and `json_ir`.  `tran/ir_json.icn`
describes the form, which has a version and a revision as the syntax
tree's does, and `tran/jcon-ir.schema.json` is a JSON Schema for it.
Building from the JSON gives the class files that building from the
source gives.  A document from another program need not have come from
the Jcon front end; it has to obey the rules above.

`tools/` has scripts that check the translator against the Icon program
library; see [tools/README.md](tools/README.md).

To look at the IR of a file as text or as a graph, replace `bc_File` in
the pipeline:

```sh
# text
jtran preproc f.icn : yylex : parse : ast_sem : ast2ir : optim -O : symbolic_File

# a graph for each procedure; needs Graphviz
jtran preproc f.icn : yylex : parse : ast_sem : ast2ir : optim -O : dot_File | dot -Tsvg
```

Set `BLKSIZE`, `STRSIZE` and `COEXPSIZE` in the environment as
`bin/jcont` does when running `bin/jtran` directly.  In the graph a
dotted arc marked "resumes" joins each `ir_ResumeSite` to its
invocation, an arc marked "deliver" goes from each `ir_Deliver` to its
join's successLabel, and dashed arcs marked "resume" go from an
`ir_ResumeJoin` to the places it may go on at.
