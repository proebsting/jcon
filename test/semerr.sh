#!/bin/sh
#
#  special test of the errors that the ast_sem translator phase reports

#  try 'expression' [jcont option]
try() {
    echo "--- $1${2:+ (jcont $2)}"
    printf '%s\n' "procedure main()" "   local e" "   $1" "end" >semerrtmp.icn
    $JCONT $JCOPT ${2:--c} semerrtmp.icn 2>&1
    echo "exit status $?"
}

(
try 'next'
try 'break'
try 'while e do { e := 1; break break }'
try 'e := create return'
try 'e := create fail'
try 'e := create suspend 1'
try 'e := create { e := create 1; return }'
try 'e := write{1, return}'
# the ucode generator relies on the same checks
try 'break' -b
try 'e := create return' -b
try 'e := create suspend 1' -b
# these are valid
try 'while e do { e := create break; next }'
try 'e := create 1; return e'
try 'repeat while e do break break'
try 'while e do { e := create break; next }' -b
) >semerr.out
rm -f semerrtmp.icn semerrtmp.zip semerrtmp.u1 semerrtmp.u2
cmp semerr.std semerr.out
