#  env.sh -- settings shared by the scripts in this directory (sourced)
#
#  ICONLIB	the root of an Icon source distribution, which has the
#		directories ipl and tests (required)
#  WORK		a directory for the results (required)
#  JCON		the root of this Jcon distribution (default: the parent of
#		this directory)

: ${ICONLIB:?set ICONLIB to the root of an Icon source distribution}
: ${WORK:?set WORK to a directory for the results}
: ${JCON:=$(cd "$(dirname "$0")/.." && pwd)}
JTRAN=$JCON/bin/jtran

# storage regions for jtran, as in bin/jcont, and room for deep trees
export BLKSIZE=6000000 STRSIZE=1000000 COEXPSIZE=1000000 MSTKSIZE=20000000
# where $include finds the library's files
export LPATH="$ICONLIB/ipl/incl $ICONLIB/ipl/gincl"

# name FILE -- a name for the results of FILE: directory-basename
name() {
    echo "$(basename "$(dirname "$1")")-$(basename "$1" .icn)"
}

# limited SECONDS COMMAND... -- run a command, but not for longer
limited() {
    perl -e 'alarm(shift); exec(@ARGV)' "$@"
}
