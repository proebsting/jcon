#!/bin/sh
#
#  icont.sh FILE.icn
#
#  Check one file against icont, the translator of Icon, which must be in
#  the search path.  Prints a line for each way the two differ, and
#  nothing if they agree:
#	PREPROCESS	the output of "icont -E" and of Jcon's preprocessor
#	STATUS		one accepts the file and the other rejects it
#	U1, U2		the ucode files, compared byte for byte
#	CRASH		Jcon's translator stopped with a run-time error
#  The results stay in $WORK/icont/<name>/.  The file is only translated,
#  never run.

. "$(dirname "$0")/env.sh"
f=$1
b=$(basename "$f" .icn)
n=$(name "$f")
O=$WORK/icont/$n
mkdir -p "$O/i" "$O/j"
LPATH="$(dirname "$f") $LPATH"
front="preproc $b.icn -icon"

cd "$(dirname "$f")"
icont -E "$b.icn" >"$O/i/pp" 2>/dev/null
limited 300 "$JTRAN" $front : stdout >"$O/j/pp" 2>/dev/null
cmp -s "$O/i/pp" "$O/j/pp" || echo "PREPROCESS $n"

ln -sf "$f" "$O/i/$b.icn"
ln -sf "$f" "$O/j/$b.icn"
(cd "$O/i" && limited 300 icont -c -s "$b.icn" >out 2>&1; echo $? >rc)
(cd "$O/j" && limited 300 "$JTRAN" $front : yylex : parse : ast_sem : \
    u_gen_File -out:"$b" >out 2>&1; echo $? >rc)
ri=$(cat "$O/i/rc")
rj=$(cat "$O/j/rc")
if grep "Run-time error" "$O/j/out" >/dev/null; then
    echo "CRASH $n"
elif [ "$ri" != 0 ] && [ "$rj" != 0 ]; then
    :
elif [ "$ri" != "$rj" ]; then
    echo "STATUS $n (icont $ri, jtran $rj)"
else
    cmp -s "$O/i/$b.u1" "$O/j/$b.u1" || echo "U1 $n"
    cmp -s "$O/i/$b.u2" "$O/j/$b.u2" || echo "U2 $n"
fi
exit 0
