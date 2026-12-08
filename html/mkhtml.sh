#!/bin/sh
#
#  mkhtml.sh -- write the documentation pages as HTML, if that is possible
#
#  The pages are Markdown (*.md) and can be read as they are.  If a
#  converter is installed, this writes x.htm for every x.md, and
#  ipd286.htm, which holds all the pages in the order that index.md
#  lists them.  Without a converter it says so and does nothing; that is
#  not an error.
#
#  Converters, in order of preference: pandoc, cmark-gfm, and the
#  "markdown" module of Python.  Each reads Markdown with tables and
#  fenced code blocks from standard input and writes a fragment of HTML.

if command -v pandoc >/dev/null 2>&1; then
    #  Plain code blocks: there is no highlighting for Icon, and the
    #  style sheet has no colours for the others.  The option was renamed.
    if pandoc --syntax-highlighting=none </dev/null >/dev/null 2>&1; then
	PLAIN=--syntax-highlighting=none
    else
	PLAIN=--no-highlight
    fi
    convert() { pandoc -f gfm -t html $PLAIN; }
elif command -v cmark-gfm >/dev/null 2>&1; then
    convert() { cmark-gfm --unsafe -e table; }
elif python3 -c 'import markdown' >/dev/null 2>&1; then
    convert() { python3 -m markdown -x tables -x fenced_code; }
else
    echo "html: no Markdown converter (pandoc, cmark-gfm or Python's" \
	"markdown); read the .md files"
    exit 0
fi

head() {	# head title: the beginning of an HTML page
    echo '<!DOCTYPE html>'
    echo '<!-- DO NOT EDIT: made from the .md files by mkhtml.sh -->'
    echo '<html><head><meta charset="utf-8">'
    echo "<title>$1</title>"
    echo '<link rel="stylesheet" type="text/css" href="jstyle.css">'
    echo '</head><body>'
}

title() {	# title file.md: the text of its first heading
    sed -n 's/^# //p' $1 | sed 1q
}

#  the pages that index.md lists, in its order
PAGES=`sed -n 's/^- \[.*\](\([a-z0-9]*\)\.md)$/\1/p' index.md`

#  the separate pages; a link to x.md becomes a link to x.htm
for p in index $PAGES; do
    {
	head "`title $p.md`"
	sed 's/](\([a-z0-9]*\)\.md)/](\1.htm)/g' $p.md | convert
	if [ $p != index ]; then
	    echo '<hr><p><small><a href="index.htm">index</a>'
	    for q in $PAGES; do echo "| <a href=\"$q.htm\">$q</a>"; done
	    echo '</small></p>'
	fi
	echo '</body></html>'
    } >$p.htm
done

#  everything in one page; a link to x.md becomes a link to its section
{
    head "`title index.md`"
    for p in index $PAGES; do
	echo "<hr><a id=\"$p\"></a>"
	echo
	sed 's/](\([a-z0-9]*\)\.md)/](#\1)/g' $p.md | convert
    done
    echo '</body></html>'
} >ipd286.htm
