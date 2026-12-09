# Release Notes for Jcon

The Git version of Jcon includes several changes since
the last public release of version 2.1 in 1999.

- The source code is now compatible with Java 8 (Java v1.8).
- For consistency with v9, `reads()`
  no longer translates line terminators.
- `&time` now properly reports CPU time
  instead of wall-clock time.
- The `linewidth` graphics attribute is now implemented.
- Some minor bugs have been fixed.

Changes of 2026:

- The syntax tree and the intermediate representation can be written
  as JSON and read back
  (`-a`, `-A` and `-i`;
  see [Usage](usage.md)).
- An interpreter for Icon, written in Icon, lets a program evaluate
  Icon text while it runs
  (see [Evaluating Icon Text at Run Time](eval.md)).
- Errors that the Icon translator reports are reported with its
  wording: `break` or `next` outside a loop,
  redeclarations, and invalid keywords.
  A `break` or `next` inside a
  `create` that is aimed at a loop outside it
  is now an error, as it is in Icon.
- `next` in the control expression of `every`
  or `suspend` fails that expression, as it does in Icon.
- A real literal keeps all of its digits,
  and a literal continued over several lines is read correctly.
- The translator was checked against `icont` and now accepts the same
  programs; `jcont -b` writes the same ucode, byte for byte
  (see [Agreement with icont](icont.md)).
  Among the errors this removed:
  `==x` and the like stopped the translator;
  `a to b by c to d` was translated wrongly;
  upper-case escapes such as `"\N"` were not recognized.
  The preprocessor now behaves as that of `icont` does, and writes the
  same text with `-E`.
- `{}` and `()` are taken for an omitted expression, as Icon takes
  them: `[{}]` is an empty list and `else {}` is no `else` at all
  (a dubious policy; see [Language Differences](diffs.md)).
- The JVM options `-noverify` and `-verify`,
  which current versions of Java reject or warn about,
  are no longer used.
- These pages are written in Markdown.
- A variable that a procedure suspends stays a variable, as one
  that it returns does.  (A local variable is still dereferenced.)
  With the procedure below, `every p(t) := 0` assigns to the elements
  of the table.

```icon
procedure p(t)
   suspend t[key(t)]
end
```

## Tested Platforms

Jcon has been successfully tested on:

- Mac OS 10.10.4 (Yosemite) / Oracle Java 1.8.0_05
- Ubuntu 12.04.5 LTS / Java 1.7.0_05
- Ubuntu 12.04.4 LTS / Java 1.6.0_26

The changes of 2026 were tested only with the automated test suite
(not the graphics tests) on macOS 26 / Java 27, with Icon 9.5.25a.

We would be interested to learn of either successes or failures
on other platforms.

## Problems seen recently

- Graphics windows are often incorrect when first opened.
  This seems to be a timing problem (race condition) of some sort.
- If a source file contains two procedures whose names differ
  only in lettercase, one will be lost if compiled on a case-insensitive
  filesystem such as the usual Macintosh filesystem.
  <!-- in IPL: gprocs/viface.icn vsetfont, vecho -->

## Older unverified problems (nongraphical)

- Some JIT compilers fail to execute Jcon programs correctly.
  Disabling the JIT compiler produces correct execution.
  <!-- Sun JDK1.2, Sun HotSpot, IBM AIX Java -->
  <!-- Also IBM Linux java, the ck test (-0.0 vs. 0.0) -->
- The `-S` option of `jcont` does not work
  for programs that link other files.
- `&clock` and `&dateline`
  may be off by one hour (Java bug #4059431).
- On Solaris systems, `&host`
  may return "localhost" (Java bug #4073539).
- Extremely large procedures (thousands of lines long)
  can generate code that is too large for Java to handle.

## Older graphics problems

Some problems are universal:

- When an obscured part of a window is exposed,
  it may not be repaired (redrawn) until the program
  pauses to await an event.
- `WOpen("image=file.gif")` does not load an image
  if presented with a multi-part (animated) GIF image.
- A java exception may occur during program termination.

Other problems are seen only on some platforms and are
attributed to Java bugs:

- Fonts can be poor when one vendor's Java system displays
  on another vendor's X server. <!--esp. Sun Java-->
- Different fonts may be written to the window and to
  and its backup image, leading to bizarre effects from
  `CopyArea()` and window repair. <!--Dec 1.1.6, Sun 1.2-->
- On one older system, nothing appears in a window
  until it is dragged to a different location. <!--Linux 1.1.7a-->
- The initial window size may not be as specified:
    - It is one pixel too wide, or	<!--DEC-->
    - It is always the default size, or
    - Its height is correct but its width is the default.
      <!--Linux 1.1.7a-->
- Intermittently, `drawop=reverse` draws the wrong color.
- GIF images have a yellowish tint. <!--IBM Java 1.1.6-19990401-->
- The `CopyArea()` section of the `gpxtest`
  program shows a minor glitch. <!--Sun1.2Ref+hotspot-->
