#!/bin/sh
#
#  iconi file.icn [argument...] -- run an Icon program with the
#  interpreter written in Icon
#
#  The interpreter uses much more of Icon's evaluation stack than the
#  program it runs would, so the stacks are made large unless the
#  environment already sets them.

: ${MSTKSIZE:=4000000} ${COEXPSIZE:=1000000}
: ${BLKSIZE:=6000000} ${STRSIZE:=1000000}
export MSTKSIZE COEXPSIZE BLKSIZE STRSIZE
exec "$(dirname "$0")/iconi.icx" "$@"
