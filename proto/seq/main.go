// A proof of concept: interpret Jcon IR (the JSON that "jcont -i" writes),
// recursing at each invocation that can be resumed, with every invocable
// thing -- procedure, operator, built-in -- in the shape of Go's iter.Seq:
// it is handed a yield function, calls it for each result, and stops when
// yield returns false.  Only what the test programs need is implemented.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"iter"
	"os"
)

type Yield = func(any) bool
// A Gen may also return its last result in place of yielding it (ok true):
// then nothing of the callee remains on the host stack while the caller
// uses that result.  With hybrid off, procedures always yield.
type Gen = func(args []any, yield Yield) (last any, ok bool)

var hybrid = os.Getenv("HYBRID") != ""

type Ref struct{ p *any }
type List struct{ e []any }
type Coexp struct{ next func() (any, bool) }

type Chunk struct {
	name string
	ins  []Insn
}

type Insn struct {
	op                   string
	lhs                  int
	args                 []int
	name                 string
	val                  any
	target, fail, resume *Chunk
	site, join, flag     string
	resumable            bool
	cut                  map[string]bool
	then, els            *Chunk
}

type Fn struct {
	name          string
	params, names []string
	statics       map[string]*any
	ntmp          int
	start         *Chunk
	inited        bool
}

type Frame struct {
	fn    *Fn
	t     []any
	loc   map[string]*any
	joins map[string]*Chunk
	flags map[string]bool
	done  map[string]bool // sites whose last result was returned, not yielded
	yield Yield
}

const (
	sResume = iota // the level's own invocation is to produce its next result
	sCut           // control has left the level: go on at c, i, further out
	sExit          // the procedure is finished
)

type sig struct {
	kind int
	c    *Chunk
	i    int
	lhs  int
	fail *Chunk
	cut  map[string]bool
	val  any // with sExit: the procedure's last result, if has
	has  bool
}

var globals = map[string]*any{}
var out = bufio.NewWriter(os.Stdout)
var depth, maxDepth, nested, flat, cuts, unwound, returned int

func deref(v any) any {
	if r, ok := v.(Ref); ok {
		return *r.p
	}
	return v
}

func (f *Frame) set(lhs int, v any) {
	if lhs >= 0 {
		f.t[lhs] = v
	}
}

// run executes from chunk c, instruction i.  level names the invocation
// site whose result this run was started to consume, or is "" for the run
// that began the procedure.  It returns when that consumption ends.
func (f *Frame) run(c *Chunk, i int, level string) sig {
	for {
		in := &c.ins[i]
		i++
		switch in.op {
		case "Goto":
			c, i = in.target, 0
		case "IntLit", "StrLit":
			f.set(in.lhs, in.val)
		case "Var":
			p := f.loc[in.name]
			if p == nil {
				if p = globals[in.name]; p == nil {
					p = new(any)
					globals[in.name] = p
				}
			}
			f.set(in.lhs, Ref{p})
		case "MakeList":
			l := &List{}
			for _, a := range in.args {
				l.e = append(l.e, deref(f.t[a]))
			}
			f.set(in.lhs, l)
		case "Call", "OpFunction", "Key":
			g, args := f.callee(in)
			if !in.resumable {
				// Never resumed: take the first result and stop the callee.
				flat++
				var got any
				ok := false
				last, fin := g(args, func(v any) bool { got, ok = v, true; return false })
				if !ok && fin {
					got, ok = last, true
				}
				if ok {
					f.set(in.lhs, got)
				} else {
					c, i = in.fail, 0
				}
				continue
			}
			// The code that follows, up to this site's ResumeSite or a
			// Cut that names it, runs inside the callee's yield.
			cc, ci, clhs, cfail := c, i, in.lhs, in.fail
			var why sig
			stopped := false
			site := in.site
			delete(f.done, site)
			last, fin := g(args, func(v any) bool {
				nested++
				if depth++; depth > maxDepth {
					maxDepth = depth
				}
				f.set(clhs, v)
				r := f.run(cc, ci, site)
				depth--
				if r.kind == sResume {
					cc, ci, clhs, cfail = r.c, r.i, r.lhs, r.fail
					return true
				}
				why, stopped = r, true
				return false
			})
			if !stopped && fin {
				// The last result came back by return: go on at this
				// level, and remember that resuming the site fails.
				returned++
				f.set(clhs, last)
				f.done[site] = true
				c, i = cc, ci
				continue
			}
			if !stopped { // no more results
				c, i = cfail, 0
				continue
			}
			if why.kind == sExit || why.cut[level] {
				unwound++
				return why
			}
			c, i = why.c, why.i
		case "ResumeSite":
			if f.done[in.site] {
				delete(f.done, in.site)
				c, i = in.fail, 0
				continue
			}
			if in.site != level {
				panic("ResumeSite of " + in.site + " inside " + level)
			}
			return sig{kind: sResume, c: c, i: i, lhs: in.lhs, fail: in.fail}
		case "Cut":
			cuts++
			if in.cut[level] {
				return sig{kind: sCut, c: c, i: i, cut: in.cut}
			}
		case "Deliver":
			f.joins[in.join] = in.resume
			c, i = in.target, 0
		case "ResumeJoin":
			c, i = f.joins[in.join], 0
		case "ClearFlag":
			f.flags[in.flag] = false
		case "SetFlag":
			f.flags[in.flag] = true
		case "GotoIf":
			if f.flags[in.flag] {
				c, i = in.then, 0
			} else {
				c, i = in.els, 0
			}
		case "Succeed", "CoRet":
			v := deref(f.t[in.args[0]])
			if hybrid && in.resume == nil && in.op == "Succeed" {
				return sig{kind: sExit, val: v, has: true}
			}
			more := f.yield(v)
			if in.resume == nil || !more {
				return sig{kind: sExit}
			}
			c, i = in.resume, 0
		case "Fail", "CoFail":
			return sig{kind: sExit}
		case "EnterInit":
			if f.fn.inited {
				c, i = in.target, 0
			}
			f.fn.inited = true
		case "Create":
			nf := &Frame{fn: f.fn, t: append([]any(nil), f.t...), loc: map[string]*any{},
				joins: map[string]*Chunk{}, flags: map[string]bool{}, done: map[string]bool{}}
			for k, p := range f.loc {
				v := *p
				nf.loc[k] = &v
			}
			body := in.target
			next, _ := iter.Pull(iter.Seq[any](func(y func(any) bool) {
				nf.yield = y
				nf.run(body, 0, "")
			}))
			f.set(in.lhs, &Coexp{next})
		default:
			panic("instruction not implemented: " + in.op)
		}
	}
}

func (f *Frame) callee(in *Insn) (Gen, []any) {
	args := make([]any, len(in.args))
	for k, a := range in.args {
		args[k] = f.t[a]
		if !(in.op == "OpFunction" && in.name == ":=2" && k == 0) {
			args[k] = deref(args[k])
		}
	}
	switch in.op {
	case "Call":
		switch g := args[0].(type) {
		case Gen:
			return g, args[1:]
		case *Fn:
			return g.gen, args[1:]
		}
		panic(fmt.Sprint("not a procedure: ", args[0]))
	case "Key":
		return func(_ []any, y Yield) (any, bool) { return nil, true }, nil // &null
	}
	g := ops[in.name]
	if g == nil {
		panic("operator not implemented: " + in.name)
	}
	return g, args
}

// A procedure as a generator: the iter.Seq shape.
func (p *Fn) gen(args []any, yield Yield) (any, bool) {
	f := &Frame{fn: p, t: make([]any, p.ntmp), loc: map[string]*any{},
		joins: map[string]*Chunk{}, flags: map[string]bool{}, done: map[string]bool{}, yield: yield}
	for k, n := range p.names {
		v := new(any)
		if k < len(p.params) && k < len(args) {
			*v = args[k]
		}
		f.loc[n] = v
	}
	for n, v := range p.statics {
		f.loc[n] = v
	}
	r := f.run(p.start, 0, "")
	return r.val, r.has
}

func n(v any) int64 { return v.(int64) }

func put(a []any, nl bool) {
	for _, v := range a {
		fmt.Fprint(out, v)
	}
	if nl {
		fmt.Fprintln(out)
	}
}

func one(f func(a []any) (any, bool)) Gen {
	return func(a []any, _ Yield) (any, bool) { return f(a) }
}

func cmp(f func(x, y int64) bool) Gen {
	return one(func(a []any) (any, bool) { return a[1], f(n(a[0]), n(a[1])) })
}

var ops = map[string]Gen{
	"+2":   one(func(a []any) (any, bool) { return n(a[0]) + n(a[1]), true }),
	"-2":   one(func(a []any) (any, bool) { return n(a[0]) - n(a[1]), true }),
	"*2":   one(func(a []any) (any, bool) { return n(a[0]) * n(a[1]), true }),
	"%2":   one(func(a []any) (any, bool) { return n(a[0]) % n(a[1]), true }),
	"-1":   one(func(a []any) (any, bool) { return -n(a[0]), true }),
	"#1":   one(func(a []any) (any, bool) { return a[0], true }),
	"=2":   cmp(func(x, y int64) bool { return x == y }),
	"~=2":  cmp(func(x, y int64) bool { return x != y }),
	"<2":   cmp(func(x, y int64) bool { return x < y }),
	">2":   cmp(func(x, y int64) bool { return x > y }),
	"<=2":  cmp(func(x, y int64) bool { return x <= y }),
	">=2":  cmp(func(x, y int64) bool { return x >= y }),
	"===2": one(func(a []any) (any, bool) { return a[1], a[0] == a[1] }),
	":=2":  one(func(a []any) (any, bool) { *a[0].(Ref).p = a[1]; return a[0], true }),
	// i to j by k: a generator is a loop around yield
	"...3": func(a []any, y Yield) (any, bool) {
		for i := n(a[0]); i <= n(a[1]); i += n(a[2]) {
			if !y(i) {
				break
			}
		}
		return nil, false
	},
	"@2": one(func(a []any) (any, bool) { return a[0].(*Coexp).next() }),
}

func builtins() {
	def := func(name string, g Gen) { var v any = g; globals[name] = &v }
	def("write", one(func(a []any) (any, bool) { put(a, true); return nil, true }))
	def("writes", one(func(a []any) (any, bool) { put(a, false); return nil, true }))
	def("pop", one(func(a []any) (any, bool) {
		l := a[0].(*List)
		if len(l.e) == 0 {
			return nil, false
		}
		v := l.e[0]
		l.e = l.e[1:]
		return v, true
	}))
}

// ---- reading the IR ----

type obj = map[string]any

func str(o any, k string) string {
	if m, ok := o.(obj); ok && m[k] != nil {
		if s, ok := m[k].(string); ok {
			return s
		}
		for _, kk := range []string{"value", "name", "id"} {
			if s, ok := m[k].(obj)[kk].(string); ok {
				return s
			}
		}
	}
	return ""
}

func load(path string) {
	data, err := os.ReadFile(path)
	if err != nil {
		panic(err)
	}
	var doc obj
	if err := json.Unmarshal(data, &doc); err != nil {
		panic(err)
	}
	for _, d := range doc["declarations"].([]any) {
		d := d.(obj)
		if d["type"] != "Function" {
			continue
		}
		fn := &Fn{name: d["name"].(string), statics: map[string]*any{}}
		for _, x := range d["paramList"].([]any) {
			fn.params = append(fn.params, x.(string))
		}
		fn.names = append(fn.names, fn.params...)
		for _, x := range d["localList"].([]any) {
			fn.names = append(fn.names, x.(string))
		}
		for _, x := range d["staticList"].([]any) {
			fn.statics[x.(string)] = new(any)
		}
		chunks := map[string]*Chunk{}
		get := func(name string) *Chunk {
			if name == "" {
				return nil
			}
			if chunks[name] == nil {
				chunks[name] = &Chunk{name: name}
			}
			return chunks[name]
		}
		tmps := map[string]int{}
		tmp := func(o any) int {
			m, ok := o.(obj)
			if !ok {
				return -1
			}
			name := m["name"].(string)
			if _, ok := tmps[name]; !ok {
				tmps[name] = len(tmps)
			}
			return tmps[name]
		}
		resumed := map[string]bool{}
		for _, c := range d["codeList"].([]any) {
			for _, i := range c.(obj)["insnList"].([]any) {
				if i.(obj)["type"] == "ResumeSite" {
					resumed[str(i, "site")] = true
				}
			}
		}
		for _, c := range d["codeList"].([]any) {
			ch := get(str(c, "label"))
			for _, i := range c.(obj)["insnList"].([]any) {
				i := i.(obj)
				in := Insn{op: i["type"].(string), lhs: tmp(i["lhs"]),
					fail: get(str(i, "failLabel")), resume: get(str(i, "resumeLabel")),
					site: str(i, "site"), join: str(i, "join"), flag: str(i, "flag"),
					then: get(str(i, "thenLabel")), els: get(str(i, "elseLabel"))}
				in.resumable = resumed[in.site]
				in.target = get(str(i, "targetLabel") + str(i, "startLabel") + str(i, "coexpLabel"))
				switch in.op {
				case "IntLit":
					in.val = int64(i["val"].(float64))
				case "StrLit":
					in.val = i["val"].(string)
				case "Var", "Key":
					in.name = i["name"].(string)
				case "Call":
					in.args = []int{tmp(i["fn"])}
				case "OpFunction":
					in.name = fmt.Sprint(i["fn"].(obj)["name"], i["fn"].(obj)["arity"])
				case "Succeed":
					in.args = []int{tmp(i["expr"])}
				case "CoRet":
					in.args = []int{tmp(i["value"])}
				case "Deliver":
					in.target = get(str(i["join"], "successLabel"))
				case "Cut":
					in.cut = map[string]bool{}
					for _, s := range i["siteList"].([]any) {
						in.cut[s.(obj)["id"].(string)] = true
					}
				}
				for _, k := range []string{"argList", "valueList"} {
					if l, ok := i[k].([]any); ok {
						for _, a := range l {
							in.args = append(in.args, tmp(a))
						}
					}
				}
				ch.ins = append(ch.ins, in)
			}
		}
		fn.ntmp = len(tmps)
		fn.start = get(str(d, "codeStart"))
		var v any = fn
		globals[fn.name] = &v
	}
}

func main() {
	builtins()
	load(os.Args[1])
	(*globals["main"]).(*Fn).gen(nil, func(any) bool { return false })
	out.Flush()
	fmt.Fprintf(os.Stderr, "nested yields %d, last results returned %d, calls never resumed %d, deepest nesting %d\n",
		nested, returned, flat, maxDepth)
}
