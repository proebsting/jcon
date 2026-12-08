#!/bin/sh
#
#  special test that the "dot" dump of the IR has an arc for every kind of
#  transfer, one from each resumption to the invocation it resumes, and
#  one from each ir_ResumeJoin to each place its join may continue at.
#  The output counts the graphs and the chunks, and then the arcs by the
#  kind of instruction they leave and their attributes.

rm -f dotdump.out
set -e
export BLKSIZE=6000000 STRSIZE=1000000 COEXPSIZE=1000000
../bin/jtran preproc dotdump.icn : yylex : parse : ast_sem : ast2ir : \
    optim -O : dot_File >dotdump.dot
(
grep -c '^digraph ' dotdump.dot
grep -c 'shape=record' dotdump.dot
awk '
NR == FNR && / \[shape=record,label=/ {
    id = substr($0, 1, index($0, " [shape=record,label=") - 1)
    rest = $0
    while (match(rest, /<f[0-9]+> ir_[A-Za-z]+/)) {
	s = substr(rest, RSTART, RLENGTH)
	n = substr(s, 2, index(s, ">") - 2)
	kind[id ":" n] = substr(s, index(s, " ") + 1)
	rest = substr(rest, RSTART + RLENGTH)
    }
    next
}
NR == FNR { next }	# first reading: the nodes; second: the arcs
NR > FNR && / ->/ {
    src = substr($0, 1, index($0, " ->") - 1)
    k = (src in kind) ? kind[src] : (src ~ /^"ir_TmpLabel/ ? "ir_TmpLabel" : "UNKNOWN")
    attr = $0
    sub(/^.*"/, "", attr)
    if (attr ~ /^:f[0-9]+ /) {		# the arc ends at an instruction
	tgt = substr($0, index($0, " ->") + 3)
	tgt = substr(tgt, 1, index(tgt, " [") - 1)
	attr = " to " ((tgt in kind) ? kind[tgt] : "UNKNOWN") substr(attr, index(attr, " "))
    }
    print k attr
}' dotdump.dot dotdump.dot | sort | uniq -c
) >dotdump.out
rm -f dotdump.dot
cmp dotdump.std dotdump.out
