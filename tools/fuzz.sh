#!/bin/sh
#
#  fuzz.sh MODE SEED COUNT
#
#  Check Jcon's translator against icont on COUNT files that fuzz.py
#  makes up from SEED.  MODE says what kind of file:
#	gen	programs generated from the grammar
#	pp	the same, with preprocessor directives among them
#	soup	procedures whose bodies are tokens at random
#	mut	generated programs with a few bytes changed at random
#	lib	files of $WORK/files.txt with a few bytes changed at random
#  Prints a line for each file on which the two differ, as icont.sh does,
#  and a count at the end.  The files that differ are kept in
#  $WORK/fuzz/MODE-SEED/, the rest are removed.  Nothing is ever run.

. "$(dirname "$0")/env.sh"
mode=$1 seed=$2 count=$3
D=$WORK/fuzz/$mode-$seed
mkdir -p "$D/src"
python3 -I "$JCON/tools/fuzz.py" "$seed" "$count" "$mode" "$D/src" \
    "$WORK/files.txt" || exit 1
n=0 bad=0 both=0
for f in "$D"/src/*.icn; do
    b=$(basename "$f" .icn)
    n=$((n+1))
    mkdir -p "$D/i" "$D/j"
    cp "$f" "$D/i/" && cp "$f" "$D/j/"
    (cd "$D/i" && limited 20 icont -c -s "$b.icn" >"$b.out" 2>&1
     echo $? >"$b.rc")
    (cd "$D/j" && limited 20 "$JTRAN" preproc "$b.icn" -icon : yylex : \
	parse : ast_sem : u_gen_File -out:"$b" >"$b.out" 2>&1
     echo $? >"$b.rc")
    ri=$(cat "$D/i/$b.rc")
    rj=$(cat "$D/j/$b.rc")
    v=
    if grep "Run-time error" "$D/j/$b.out" >/dev/null; then
	v=CRASH
    elif [ "$ri" != 0 ] && [ "$rj" != 0 ]; then
	:
    elif [ "$ri" != "$rj" ]; then
	v="STATUS (icont $ri, jtran $rj)"
    else
	both=$((both+1))
	cmp -s "$D/i/$b.u1" "$D/j/$b.u1" || v=U1
	cmp -s "$D/i/$b.u2" "$D/j/$b.u2" || v="$v U2"
    fi
    if [ -n "$v" ]; then
	bad=$((bad+1))
	echo "$v $b"
    else
	rm -f "$D/i/$b".* "$D/j/$b".* "$f"
    fi
done
echo "$n files, $both accepted by both, $bad differences"
