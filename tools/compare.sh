#!/bin/sh
#
#  compare.sh TAG1 TAG2 -- compare the results of translate.sh under two
#  tags: the exit statuses, and the ucode and class files byte for byte.
#  The differences are listed in $WORK/TAG1-TAG2.diffs.

: ${WORK:?set WORK to a directory for the results}
cd "$WORK"
out=$1-$2.diffs
: >"$out"
same=0 differ=0 status=0
for n in $(ls "$1"); do
    a=$(cat $1/$n/u.rc $1/$n/bc.rc $1/$n/bcP.rc | tr '\n' ' ')
    b=$(cat $2/$n/u.rc $2/$n/bc.rc $2/$n/bcP.rc 2>/dev/null | tr '\n' ' ')
    if [ "$a" != "$b" ]; then
	status=$((status+1))
	echo "== $n exit status $1: $a $2: $b" >>"$out"
    fi
    if diff -r -q -x '*.err' -x '*.out' -x '*.rc' $1/$n $2/$n >cmp.tmp 2>&1
    then
	same=$((same+1))
    else
	differ=$((differ+1))
	echo "== $n" >>"$out"
	cat cmp.tmp >>"$out"
    fi
done
rm -f cmp.tmp
echo "files: $(ls "$1" | wc -l)"
echo "identical output: $same"
echo "output differs: $differ"
echo "exit status differs: $status"
echo "class files: $(find "$1" -name '*.class' | wc -l) and" \
     "$(find "$2" -name '*.class' | wc -l)"
echo "ucode files: $(find "$1" -name 'u.u?' | wc -l) and" \
     "$(find "$2" -name 'u.u?' | wc -l)"
