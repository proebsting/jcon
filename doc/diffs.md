# Jcon Language Differences

The core Icon language is defined by
[*The Icon Programming Language, Third Edition*](refs.md)
(Griswold and Griswold, 1996).
This section documents differences with respect to that book
and to the reference implementation, Version 9 of Icon.
Differences related to graphics are described in
the [Graphics](graphics.md) section.

## Characters and Strings

Like Version 9 of Icon, Jcon uses an 8-bit superset of ASCII.
Jcon does not use Java's Unicode character set.

Conversion of real numbers to strings produces more digits
than Version 9.

## Empty Braces and Parentheses

Version 9 of Icon cannot tell the expressions `{}` and `()` from an
expression that was left out, so that they vanish in the places where
leaving an expression out has a meaning of its own.
This is a dubious policy: a reader would expect each to be an
expression whose value is null, and nothing in the book suggests
otherwise.
Jcon follows Version 9 all the same, so that a program behaves alike
under both:

| Expression | Version 9 and Jcon | What one would expect |
|------------|--------------------|-----------------------|
| `if e1 then e2 else {}`, when `e1` fails | fails | produces `&null` |
| `*[{}]` | 0 | 1 |
| `f({})` | passes no argument | passes `&null` |
| `{}(a,b)` | produces `b` | is an error |
| `{}()` | fails | is an error |

This is not a difference; it is recorded here because it was once one,
and because the choice may be regretted.
Elsewhere `{}` and `()` produce the null value.
The parser does this in four places, which are marked in
`tran/parse.icn`; the test `emptyexp` checks it.

## Files

Standard error output (`&errout`) is always unbuffered.

The standard files `&input`, `&output`,
and `&errout` cannot be accessed randomly using
`seek()` and `where()`.

Processes run by `system(s)` or `open(s,"p")`
do not inherit `&input`, `&output`,
and `&errout`.
Except for the case of `open(s,"wp")`, where it is provided
by the program, `&input` is always empty.
The two output files, `&output` and `&errout`,
are copied from the process after it terminates.

## Other Data Types

Random selection from sets and tables differs from Version 9,
even with the same random seed.

Jcon is not always consistent with Version 9 when it encounters
large integers in unsupported contexts such as subscripting.

## Subscripting

Version 9 of Icon allows wrap-around subscripting of strings and lists,
for example `s[-3+:5]`.  This is arguably an implementation error,
and such expressions fail in Jcon.

## Keywords

`&features` includes `"Java"`.
A corresponding preprocessor symbol `_JAVA` is predefined.

`&time` produces elapsed wall-clock time, not CPU time,
if `getCurrentThreadCpuTime()` is not supported by the Java host.

`&progname` is not assignable.

`&allocated`, `&collections`,
`&storage`, and `&regions`
produce only zero values.

## Built-in Functions

The functions `chdir()`, `getch()`,
`getche()`, and `kbhit()` are not implemented.

The implementation of `loadfunc()` is described
in the [Dynamic Loading](dynload.md) section.

Procedures returned by `proc(s,i)` always dereference
their arguments.
Version 9 produces procedures that can alter their arguments
for calls such as `proc(":=",2)`.

## Linking

`link` directives must give a simple name, not a path.

Under Jcon, any reference to a procedure renders it *invocable*
(callable by string invocation).
In version 9, only procedures reachable from `main()`
are made invocable by default.

## Debugging

Most debugging features require compilation with the
`-f d` switch.
Programs compiled with default options cannot be traced, cannot use error
conversion (`&error`), and produce an abridged traceback
if an error occurs.

Only global variables are available to
`variable()`, `display()`, and `&dump`.
