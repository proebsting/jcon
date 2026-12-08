# Installing Jcon

Building Jcon is simple if the requisite software is available.
Automated tests are provided to validate the build.

## Requirements

Jcon is written in Icon, Java, and Unix shell scripts.

### Unix with a POSIX shell

Building and running Jcon requires various Unix utilities including
a POSIX shell in /bin/sh.
Most modern Unix systems (including Mac and Linux) will work.
It may be necessary to install "developer" packages.

### Installed Software

Jcon requires recent versions of
[Icon](http://www.cs.arizona.edu/icon/current/) and
[Java](http://www.oracle.com/technetwork/java/javase/downloads/index.html).
Prebuilt binaries of these are available for many platforms.

### Search Path

Executables of `icont`, `javac`, `java`,
and `jar` must be in the search path
to build the Jcon system.
Only `java` is needed to run `jcont` or the
executables it produces.

## Building Jcon

Ensure that your search path is correct, as described above.
Set your current directory to the top level of the Jcon distribution,
and type

```sh
make
```

There are no configuration options.

When the build completes, the `bin` directory contains
everything needed to run Jcon.
It can be used in place or copied elsewhere.
The `html` directory, which contains documentation,
is also worth keeping.
The rest of the Jcon distribution can be deleted if no longer wanted.

After building Jcon using `icont`,
it is possible use Jcon to rebuild itself.
This optional step enables the use of `jcont -J`:

```sh
make jj
```

## Documentation

The documentation is written in Markdown, in the `html` directory,
and can be read as it is; `index.md` is the starting point.
If a Markdown converter is installed (`pandoc`, `cmark-gfm`, or the
`markdown` module of Python), `make` also writes each page as
HTML beside its source, and all of them as one page, `ipd286.htm`.
Without a converter that step is skipped.

## Testing Jcon

The Jcon test suite includes new tests written for Jcon, old tests
from the Icon v9.3 distribution, and a few Icon applications.
The tests are run by typing

```sh
make test
```

A successful run produces the names of the tests, one at a time, as they run.

In addition to the automated tests, Jcon comes with additional
tests that can be run manually.
The `demo` directory contains graphics programs that
are interesting as demonstrations.
The `gtest` directory contains other graphics programs
that are less interesting and require visual comparison
with the displays produced by Version 9 of Icon.
The `expt` directory contains a few additional
nongraphical tests and experiments.

## Directory Structure

The subdirectories within the Jcon tree are as follows:

| Directory | Contents |
|-----------|----------|
| `bin` | target for all build products; also includes `jcont` script |
| `tran` | source code for the translator |
| `jcon` | source code for the run-time system |
| `interp` | an interpreter for Icon written in Icon, for programs that evaluate Icon text as they run (see [Evaluating Icon Text at Run Time](eval.md)) |
| `tools` | scripts that check a change to the translator against the Icon program library |
| `html` | the documentation pages |
| `test` | automated test collection for validating Jcon |
| `gtest` | manually run test collection for graphics |
| `demo` | demonstration programs utilizing graphics |
| `expt` | other tests and experiments to be run manually |
| `bmark` | benchmark collection |

Each directory contains a `README.md` file with further information.

## Contact Information

The Jcon home page is located at
[www.cs.arizona.edu/icon/jcon](http://www.cs.arizona.edu/icon/jcon/).
Go there for the lastest versions of the implementation and documentation.

Please send any comments to
[icon@cs.arizona.edu](mailto:icon@cs.arizona.edu).

The home page for the Icon language is located at
[www.cs.arizona.edu/icon](http://www.cs.arizona.edu/icon/).
