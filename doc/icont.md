# Agreement with icont

[Jcon index](index.md)

Jcon's translator is a separate program from `icont`, the translator of
Version 9 of Icon: its preprocessor, lexical analyzer and parser are
written by hand in Icon, where `icont` uses C and a Yacc grammar.
This page says how closely the two agree, how that was checked,
and where they still differ.

Two questions are answered here:

1. Does Jcon's front end accept the same language as `icont`?
2. Does `jcont -b` write the same ucode as `icont -c`?

The answer to both is yes, with the exceptions listed under
[Differences that remain](#differences-that-remain).
"The same ucode" means the same bytes in the `.u1` and `.u2` files,
not merely code that behaves alike.


## What was checked

All of this was done with Icon 9.5.25a.

| Check | Result |
|-------|--------|
| The Icon program library and the tests of the Icon distribution, 956 files: preprocessed text, against `icont -E` | identical for all 956 |
| The same files: accepted or rejected | the same for all 956 (949 accepted, 7 rejected) |
| The same files: ucode | identical `.u1` and `.u2` for all 949 |
| The preprocessor's error messages for the 7 rejected files, which are the tests of the preprocessor | identical |
| 51,500 files made up at random (see below) | one difference, since removed (the character 255, below) |
| The class files Jcon generates for the same 956 files, before and after the changes | identical for 955; the other has `++2` in it (see below) |
| 55 small programs, one for each difference that was found | in the test suite; see below |

The files made up at random were of five kinds: programs generated from
the grammar, the same with preprocessor directives among them,
procedures whose bodies are tokens in random order,
generated programs with a few bytes changed at random,
and library files with a few bytes changed at random.
Most are not valid programs, on purpose;
what a translator rejects matters as much as what it accepts.

Before any of this the two translators were also read side by side:
the grammar and its actions, the lexical analyzer, the preprocessor,
the symbol tables and the code generator of `icont`
against their counterparts in `tran/`.
Most of the differences below were found that way;
the random files found five more.

The preprocessor (`tran/preprocessor.icn`) and the lexical analyzer
(`tran/lexer.icn`) are now written to follow those of `icont`
rule for rule, rather than to do the same job in their own way.


## Checking it again

The directory `test/icont` holds one small program for each difference
that was found, with a comment that says what the difference was.
The test `icont` of the test suite translates each with both translators
and compares the results; it is skipped where `icont` is not installed.

The larger checks are scripts in `tools/`, described in
`tools/README.md`: `icont.sh` compares one file,
and `fuzz.sh` makes up files at random and compares those.


## Differences that were found and removed

Before this work, 932 of the 949 library files gave ucode that differed
from `icont`'s in some byte.
For nearly all of them that was in line and column records and in the
numbering of constants; 14 had different instructions,
13 of them because of the predefined symbols.

### Errors in Jcon's translator

These affected Jcon itself, not only its ucode.

- **Prefix operators spelled like a binary operator.**
  `==x`, `===x`, `~=x`, `~==x` and `~===x` mean `= = x` and so on.
  The translator stopped with a run-time error on each of them.
- **Chained `to`-`by`.**
  In `a to b by c to d` the second `to` was given the increment `c`
  as well.
- **`^:=` at the start of a line** was taken for the start of a new
  expression, so that a semicolon was put before it.
- **`%{`** and `%$(` were taken for single tokens, which Icon does not
  have, so that `a%{b}` was rejected.
- **Escapes in string and cset literals.**
  Upper-case escapes such as `"\N"` were taken for the letters;
  `"\777"` stopped the translator with a run-time error;
  `"\x"` with no digit and `"\X41"` were each handled as the other
  should be;
  a backslash at the end of a line was an error.
- **Continued literals.**
  An underscore followed by white space, or by blank lines, did not
  continue a string; and a file that ended inside a continued string
  stopped the translator with a run-time error.
  The source location of a continued literal was its last line
  and not its first.
- **Vertical tab** was not white space.
- **`16r`**, with no digit, was accepted as a number.
- **`x[:3]`**, a section without its first bound, was accepted.
- **`suspend do e`** was accepted; and in `every suspend do e` the `do`
  was given to the `suspend`.
- **`++x`** applied `+` once, not twice.
- **Macro substitution in numbers.**
  With `$define e5 ...`, the `e5` of `1e5` was replaced.
- **Columns** counted a tab as one column, not as reaching the next
  multiple of eight.
- **The location of `&`** in a syntax tree was that of its left operand.

### Differences that only showed in ucode

- An unknown keyword such as `&foo` was not rejected.
- The symbols predefined for `$ifdef` were Jcon's, with `_JAVA`,
  and not those of `icont`.  `jcont -b` now predefines what the Icon
  system that runs the translator would: `_V9`, `_UNIX` and so on.
- A name declared twice, as in `global p` beside `procedure p`,
  had two entries in the `.u2` file.
- `invocable` declarations were written in the order given and
  included operators; `icont` writes them in reverse and leaves
  operators out.
- Constants were merged by value, so that `1.0` and `1.00` were one
  constant and `16rFF` was written as `255`; `icont` keeps the text.
  Csets were written sorted.
- Constants and undeclared identifiers were numbered in the order the
  code uses them, not the order of the source text.
- Line, column and file records were placed differently.

### Oddities of icont that the ucode now copies

`icont` does some things that one would not expect.
Since the aim is the same ucode, `jcont -b` now does them too.

- **`{}` and `()` are taken for an omitted expression.**
  So `if e1 then e2 else {}` has no `else` clause, and fails when `e1`
  fails; `[{}]` is an empty list; `f({})` passes no argument; and
  `{}(a,b)` is `(a,b)`.
  This is a dubious policy, but Jcon now follows it for the code it
  generates for Java as well, so that a program behaves alike under
  both systems; see [Language Differences](diffs.md).
- **`||x` and `|||x`** are one repeated alternation, not two or three.
- **A comment that starts a line with `#line`** must go on to give
  a line number: `#linear search` at the left margin is an error.
- **The second line of a continued string** is not known to the
  preprocessor to be part of a string, and defined names in it
  are replaced.
- **A NUL character** ends its line, and the next line is joined to it.
- **The character with code 255** ends the whole file, if it is the
  first of a line or comes straight after a name.


## Differences that remain

- **Real literals out of range.**
  `icont` accepts `1e400`, and the program then computes with a wrong
  value (1.0, with Icon 9.5.25a).  Jcon rejects the literal.
- **Messages.**  The two reject the same programs, but for an error of
  syntax Jcon's message is usually worded differently, and Jcon stops
  at the first error where `icont` goes on to report others.
  The messages of the preprocessor are the same.
- **Where `$include` looks.**  Both look in the current directory, the
  directory of the source file, and the directories of `LPATH`;
  `icont` then also looks in the library of its own installation.
- **Limits.**  Deeply nested programs reach different limits: the parser
  stack of `icont`, and the evaluation stack of the Icon system that
  runs Jcon's translator.
- **Several files at once.**  `icont -c a.icn b.icn` can leave out the
  first line record of the second file, if it has the same line and
  column as the last of the first.  `jcont` translates each file by
  itself.

Nothing is known to differ beyond these.
That is a statement about what was tested, and it is not a proof:
the two translators remain separate programs.


## Loose ends

These were left open when the work above was done (December 2026).
None of them is known to be an error.

- **Ucode from a tree read from JSON.**
  For 944 of the 949 library files it is the ucode generated directly.
  The other five have `p{e1,e2}`: `icont` puts a line and column record
  at each comma, and the tree does not say where the commas were, so
  those records differ.
  A call written `{}(a,b)` has the same kind of gap: the code generated
  from the tree differs, though it does the same thing.
  The parser keeps both facts as notes beside the tree
  (`parse_note` in `tran/parse.icn`); to close the gap they would have
  to go into the tree, which changes the JSON format.
- **The version of the JSON format.**
  The `str` of a `Csetlit` was the members of the cset in sorted order
  and is now the characters as written, repeats included.
  The format was left at version 1, revision 0, because a reader that
  takes the string for a set of characters sees no change.
  A reader that relied on the order would; if that matters,
  the revision should go up.
- **Checks not repeated after the last changes.**
  The class files generated for the library were compared before and
  after the first round of changes, and one file differed.
  That comparison was not repeated after `{}` and `()` were given
  Icon's meaning in the code generated for Java, so it is not known
  how many library files that change touches.
  Nor was the comparison of preprocessed text with `icont -E` repeated
  after the change to cset literals, which did not touch the
  preprocessor.
  `tools/README.md` says how to run both.
- **One version, one system.**
  Everything was compared with Icon 9.5.25a on macOS.
  At least one thing that was copied depends on the system: that the
  character 255 ends a file follows from characters being signed in C
  there.  An `icont` built where they are unsigned would presumably
  not do it, and Jcon now always does.
- **Predefined symbols depend on what runs the translator.**
  `jcont -b` predefines what follows from the `&features` of the Icon
  system that runs the translator.  When that is Jcon itself (the
  translator built with `make jj`), the features are Jcon's, and an
  `$ifdef` could choose differently than `icont` would.
- **What was copied applies to all of Jcon.**
  The preprocessor, the lexical analyzer and the parser are shared, so
  the code generated for Java also follows `icont` in its oddities:
  a comment at the left margin that starts with `#line` must give a
  number, a NUL joins lines, `{}` vanishes, and so on.
  A program that Jcon once accepted, or ran one way, may now behave
  differently, though only as Icon always treated it.
- **The limits of the evidence.**
  The random files come from a generator written for this work, whose
  grammar holds what its author thought to try; the library is real
  code, but mostly conventional code.
  Translating several files with one command was not tested beyond
  the one difference noted above, nor were the other options of
  `icont` that affect ucode.
- **Speed.**  The preprocessor and the lexical analyzer are new, and
  the time the translator takes was not compared before and after.
- **The preprocessor and the lexical analyzer were rewritten.**
  The originals, by Bob Alexander and Denise Todd, did the same job in
  their own way, and differed from `icont` in dozens of small matters;
  about four fifths of each was replaced by code that follows the C
  source of `icont` procedure for procedure.
  What the old code did that neither the test suite nor the library
  exercises is, by that fact, untested in the new.
  The undocumented `$ITRACE` directive is gone.
- **The differences that remain**, listed above, are choices and could
  be made otherwise: above all the real literal out of range, which
  Jcon rejects and `icont` accepts.
