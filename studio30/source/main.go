// MORE 2.3 research distribution. Standard library only.
package main

import (
	"bufio"
	"encoding/csv"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"math/big"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
)

const eps = 1e-9
const tol = 1e-7
const version = "3.0-advanced-research-preview"

type Row = map[string]any
type Data []map[string]string
type Config struct {
	Mode, Data, Output, ID, Year, RTS, Reference, Orientation string
	Inputs, Outputs, Names                                    []string
	Weights, Costs, Prices                                    []float64
	Expansion, Q                                              float64
	Recovery, Dynamic                                         bool
	Universal                                                 *UniversalModel
}

func require(ok bool, msg string) {
	if !ok {
		panic(msg)
	}
}
func finite(x float64) bool { return !math.IsNaN(x) && !math.IsInf(x, 0) }
func number(s string) float64 {
	v, e := strconv.ParseFloat(strings.ReplaceAll(strings.TrimSpace(s), ",", "."), 64)
	require(e == nil && finite(v), "invalid numeric field: "+s)
	return v
}
func sum(a []float64) float64 {
	v := 0.
	for _, x := range a {
		v += x
	}
	return v
}
func dot(a, b []float64) float64 {
	v := 0.
	for i, x := range a {
		v += x * b[i]
	}
	return v
}
func min(a []float64) float64 {
	v := math.Inf(1)
	for _, x := range a {
		v = math.Min(v, x)
	}
	return v
}
func median(a []float64) float64 { sort.Float64s(a); return (a[(len(a)-1)/2] + a[len(a)/2]) / 2 }
func load(path string) Data {
	f, e := os.Open(path)
	if e != nil {
		panic(e)
	}
	defer f.Close()
	r := csv.NewReader(f)
	b := bufio.NewReader(f)
	line, _ := b.Peek(4096)
	if p := strings.SplitN(string(line), "\n", 2)[0]; strings.Count(p, ";") > strings.Count(p, ",") {
		r.Comma = ';'
	}
	f.Seek(0, 0)
	h, e := r.Read()
	if e != nil {
		panic(e)
	}
	seen := map[string]bool{}
	for i, s := range h {
		h[i] = strings.TrimSpace(strings.TrimPrefix(s, "\ufeff"))
		require(h[i] != "" && !seen[h[i]], "duplicate/empty header")
		seen[h[i]] = true
	}
	d := Data{}
	for {
		a, e := r.Read()
		if e == io.EOF {
			break
		}
		if e != nil {
			panic(e)
		}
		row := map[string]string{}
		for i, s := range h {
			row[s] = strings.TrimSpace(a[i])
		}
		d = append(d, row)
	}
	require(len(d) > 0, "empty CSV")
	return d
}

type Sol struct {
	Status   string
	Value    float64
	X        []float64
	Residual float64
}

// Two-phase simplex: max c'x, Ax<=b, x>=0. Port of tested Public 1.0 engine.
func lp(A [][]float64, b, c []float64) Sol {
	m, n := len(b), len(c)
	cScale := 0.
	for _, value := range c {
		require(finite(value), "nonfinite objective coefficient")
		cScale = math.Max(cScale, math.Abs(value))
	}
	if cScale == 0 {
		cScale = 1
	}
	D := make([][]float64, m+2)
	for i := range D {
		D[i] = make([]float64, n+2)
	}
	B, N := make([]int, m), make([]int, n+1)
	for i := 0; i < m; i++ {
		copy(D[i], A[i])
		B[i] = n + i
		D[i][n] = -1
		D[i][n+1] = b[i]
	}
	for j := 0; j < n; j++ {
		N[j] = j
		D[m][j] = -c[j] / cScale
	}
	N[n] = -1
	D[m+1][n] = 1
	iterations := 0
	pivot := func(r, s int) {
		iterations++
		require(iterations < 100000, "LP iteration limit")
		inv := 1 / D[r][s]
		for i := 0; i < m+2; i++ {
			if i == r {
				continue
			}
			a := D[i][s] * inv
			if a != 0 {
				for j := 0; j < n+2; j++ {
					if j != s {
						D[i][j] -= D[r][j] * a
					}
				}
			}
		}
		for j := 0; j < n+2; j++ {
			if j != s {
				D[r][j] *= inv
			}
		}
		for i := 0; i < m+2; i++ {
			if i != r {
				D[i][s] *= -inv
			}
		}
		D[r][s] = inv
		B[r], N[s] = N[s], B[r]
	}
	simplex := func(phase int) bool {
		x := m
		if phase == 1 {
			x = m + 1
		}
		for {
			s := -1
			for j := 0; j <= n; j++ {
				if phase == 2 && N[j] == -1 {
					continue
				}
				if s < 0 || D[x][j] < D[x][s]-eps || (math.Abs(D[x][j]-D[x][s]) <= eps && N[j] < N[s]) {
					s = j
				}
			}
			if s < 0 || D[x][s] >= -eps {
				return true
			}
			r := -1
			for i := 0; i < m; i++ {
				if D[i][s] <= eps {
					continue
				}
				if r < 0 || D[i][n+1]/D[i][s] < D[r][n+1]/D[r][s]-eps || (math.Abs(D[i][n+1]/D[i][s]-D[r][n+1]/D[r][s]) <= eps && B[i] < B[r]) {
					r = i
				}
			}
			if r < 0 {
				return false
			}
			pivot(r, s)
		}
	}
	r := 0
	for i := 1; i < m; i++ {
		if D[i][n+1] < D[r][n+1] {
			r = i
		}
	}
	if D[r][n+1] < -eps {
		pivot(r, n)
		if !simplex(1) || math.Abs(D[m+1][n+1]) > eps {
			return Sol{Status: "infeasible"}
		}
		for i, v := range B {
			if v == -1 {
				s := -1
				for j := 0; j <= n; j++ {
					if math.Abs(D[i][j]) > eps && (s < 0 || N[j] < N[s]) {
						s = j
					}
				}
				if s >= 0 {
					pivot(i, s)
				}
			}
		}
	}
	if !simplex(2) {
		return Sol{Status: "unbounded"}
	}
	x := make([]float64, n)
	for i, k := range B {
		if k < n && k >= 0 {
			x[k] = D[i][n+1]
		}
	}
	res := 0.
	for _, v := range x {
		res = math.Max(res, -v)
	}
	for i, row := range A {
		res = math.Max(res, dot(row, x)-b[i])
	}
	v := dot(c, x)
	if res > 1e-5 || !finite(v) {
		return Sol{Status: "numerical_error", Residual: res}
	}
	return Sol{"ok", v, x, res}
}
func checkCosts(a []float64, n int) {
	require(len(a) == n, "cost count mismatch")
	for _, v := range a {
		require(v > 0 && finite(v), "costs must be positive")
	}
}

// Decimal costs use the shortest round-trip decimal of each parsed binary64 input.
// Compare rational sums exactly; never merge nearby positive budget breakpoints.
func profile(v, c []float64, names []string, q float64) (Row, []Row, []Row, []Row) {
	m := len(c)
	require(m >= 1 && m <= 6 && len(v) == 1<<m && len(names) == m, "1–6 interventions and complete catalogue required")
	checkCosts(c, m)
	require(finite(q) && q >= 0 && v[0] >= 0 && q <= v[0]+tol*math.Max(1, math.Abs(v[0])), "invalid baseline potential")
	scale := 0
	for _, x := range v {
		require(finite(x), "nonfinite potential")
	}
	mag := 0.
	for _, x := range v {
		mag = math.Max(mag, math.Abs(x))
	}
	gTol := 1e-12 * mag
	for a, x := range v {
		for j := 0; j < m; j++ {
			if a&(1<<j) == 0 {
				require(x <= v[a|(1<<j)]+gTol, "catalogue must be nested (numerical tolerance)")
			}
		}
	}
	// Preserve exact decimal costs at the input's available precision.
	digits := make([]string, m)
	for j, x := range c {
		digits[j] = strconv.FormatFloat(x, 'f', -1, 64)
		if i := strings.IndexByte(digits[j], '.'); i >= 0 {
			if n := len(digits[j]) - i - 1; n > scale {
				scale = n
			}
		}
	}
	dc := make([]*big.Rat, m)
	for j, t := range digits {
		var ok bool
		dc[j], ok = new(big.Rat).SetString(t)
		require(ok, "invalid decimal cost")
	}
	exact := make([]*big.Rat, len(v))
	all := []Row{}
	order := make([]int, len(v))
	for a, x := range v {
		z := new(big.Rat)
		plans := []string{}
		for j := 0; j < m; j++ {
			if a&(1<<j) != 0 {
				z.Add(z, dc[j])
				plans = append(plans, names[j])
			}
		}
		exact[a] = z
		order[a] = a
		f, _ := z.Float64()
		require(finite(f), "nonfinite total cost")
		all = append(all, Row{"mask": a, "cost": f, "cost_exact": z.FloatString(scale), "gain": x - v[0], "potential": x, "plan": strings.Join(plans, " + ")})
	}
	sort.SliceStable(order, func(i, j int) bool { return exact[order[i]].Cmp(exact[order[j]]) < 0 })
	// The full catalogue is optimal theoretically. Report its maximum envelope if a
	// different coalition exceeds it by roundoff within the explicit nesting tolerance.
	maxV := v[0]
	for _, x := range v {
		maxV = math.Max(maxV, x)
	}
	full := maxV - v[0]
	require(maxV-v[len(v)-1] <= float64(m)*gTol, "full catalogue inconsistent")
	curve := []Row{}
	area := 0.
	var b90, b90Exact any
	lastRC := 0.
	lastB := new(big.Rat)
	best := 0
	maxB := exact[order[len(order)-1]]
	for i := 0; i < len(order); {
		b := exact[order[i]]
		j := i
		for j < len(order) && exact[order[j]].Cmp(b) == 0 {
			a := order[j]
			if v[a] > v[best] || (v[a] == v[best] && (exact[a].Cmp(exact[best]) < 0 || (exact[a].Cmp(exact[best]) == 0 && a < best))) {
				best = a
			}
			j++
		}
		r := Row{}
		for k, x := range all[best] {
			r[k] = x
		}
		bf, _ := b.Float64()
		r["budget"] = bf
		r["budget_exact"] = b.FloatString(scale)
		r["RCI"] = nil
		if full > gTol {
			rc := (v[best] - v[0]) / full
			r["RCI"] = rc
			width := new(big.Rat).Sub(b, lastB)
			width.Quo(width, maxB)
			w, _ := width.Float64()
			area += w * lastRC
			lastRC = rc
			if b90 == nil && rc >= 0.9-1e-12 {
				b90 = bf
				b90Exact = b.FloatString(scale)
			}
		}
		lastB = b
		curve = append(curve, r)
		i = j
	}
	var rai, moei any
	if full > gTol {
		rai = area
	}
	if v[0] > 0 {
		moei = q / v[0]
	}
	pairs := []Row{}
	for j := 0; j < m; j++ {
		for k := j + 1; k < m; k++ {
			pairs = append(pairs, Row{"a": names[j], "b": names[k], "MII": v[(1<<j)|(1<<k)] - v[1<<j] - v[1<<k] + v[0]})
		}
	}
	return Row{"MOEI": moei, "Q": q, "V0": v[0], "internal_gain": v[0] - q, "recovery_total": full, "RAI": rai, "B90": b90, "B90_exact": b90Exact, "catalogue_roundoff": maxV - v[len(v)-1]}, curve, all, pairs
}
func simple(d Data, c Config) map[string]any {
	var v, costs []float64
	var names []string
	if c.Mode == "industry" {
		m := len(d)
		require(m >= 1 && m <= 6, "1–6 stages")
		cap, quality, exp := []float64{}, []float64{}, []float64{}
		seen := map[string]bool{}
		for _, r := range d {
			name := r["stage"]
			require(name != "" && !seen[name], "unique stage required")
			seen[name] = true
			names = append(names, name)
			a, p, q, k, x := number(r["availability"]), number(r["speed"]), number(r["quality"]), number(r["capacity"]), number(r["expansion"])/100
			require(a > 0 && a <= 1 && p > 0 && p <= 1 && q > 0 && q <= 1 && k > 0 && x >= 0 && x <= 1, "invalid stage parameters")
			cap = append(cap, k*a*p)
			quality = append(quality, q)
			exp = append(exp, x)
			costs = append(costs, number(r["cost"]))
		}
		v = make([]float64, 1<<m)
		for mask := range v {
			v[mask] = math.Inf(1)
			for j, k := range cap {
				y := k
				if mask&(1<<j) != 0 {
					y *= 1 + exp[j]
				}
				for _, q := range quality[j:] {
					y *= q
				}
				v[mask] = math.Min(v[mask], y)
			}
		}
	} else {
		names, costs = c.Names, c.Costs
		m := len(names)
		require(m >= 1 && m <= 6, "1–6 interventions")
		sc := map[string][]float64{}
		for _, r := range d {
			s, key := r["scenario"], r["mask"]
			require(s != "" && len(key) == m, "invalid scenario or mask")
			mask := 0
			for j, x := range key {
				require(x == '0' || x == '1', "binary mask required")
				if x == '1' {
					mask |= 1 << j
				}
			}
			if sc[s] == nil {
				sc[s] = make([]float64, 1<<m)
				for i := range sc[s] {
					sc[s][i] = math.NaN()
				}
			}
			require(math.IsNaN(sc[s][mask]), "duplicate scenario-mask")
			sc[s][mask] = number(r["potential"])
		}
		v = make([]float64, 1<<m)
		for i := range v {
			v[i] = math.Inf(1)
		}
		for _, a := range sc {
			for mask, x := range a {
				require(finite(x), "incomplete scenario")
				for j := 0; j < m; j++ {
					if mask&(1<<j) == 0 {
						require(x <= a[mask|(1<<j)]+tol, "non-nested scenario")
					}
				}
				v[mask] = math.Min(v[mask], x)
			}
		}
	}
	p, curve, all, pairs := profile(v, costs, names, c.Q)
	return map[string]any{"rows": []Row{p}, "profiles": curve, "coalitions": all, "interactions": pairs}
}
func dea(d Data, c Config) map[string]any {
	n, m, k := len(d), len(c.Inputs), len(c.Outputs)
	require(n >= 2 && n <= 500 && m >= 1 && m <= 8 && k >= 1 && k <= 8, "2–500 rows; 1–8 inputs/outputs")
	require(!c.Recovery || m <= 6, "recovery max 6 inputs")
	require(c.RTS == "CRS" || c.RTS == "VRS", "RTS CRS or VRS")
	require(c.Reference == "pooled" || c.Reference == "annual" || c.Reference == "historical", "invalid reference")
	require(c.Reference == "pooled" || c.Year != "", "year required")
	require(c.Orientation == "input" || c.Orientation == "output", "invalid orientation")
	require(c.Expansion >= 0 && c.Expansion <= 100, "expansion 0–100")
	if c.Recovery {
		checkCosts(c.Costs, m)
	}
	if len(c.Prices) > 0 {
		checkCosts(c.Prices, m)
	}
	if len(c.Weights) == 0 {
		c.Weights = make([]float64, k)
		for j := range c.Weights {
			c.Weights[j] = 1
		}
	}
	checkCosts(c.Weights, k)
	w := append([]float64{}, c.Weights...)
	for j := range w {
		w[j] /= sum(c.Weights)
	}
	cols := append(append([]string{}, c.Inputs...), c.Outputs...)
	seen := map[string]bool{}
	for _, h := range append(append([]string{}, cols...), c.ID, c.Year) {
		if h == "" && h == c.Year {
			continue
		}
		require(!seen[h], "duplicate selected column")
		seen[h] = true
	}
	require(c.ID != "", "ID required")
	ids := make([]string, n)
	years := make([]int, n)
	X, Y := make([][]float64, n), make([][]float64, n)
	raw := make([][]float64, n)
	idx := map[string]int{}
	first := int(^uint(0) >> 1)
	for i, r := range d {
		ids[i] = r[c.ID]
		require(ids[i] != "", "empty ID")
		if c.Year != "" {
			v, e := strconv.Atoi(r[c.Year])
			require(e == nil, "integer year required")
			years[i] = v
		}
		if years[i] < first {
			first = years[i]
		}
		key := fmt.Sprintf("%s\x00%d", ids[i], years[i])
		_, ok := idx[key]
		require(!ok, "duplicate ID/year")
		idx[key] = i
		for _, h := range cols {
			v := number(r[h])
			require(v > 0, "positive inputs/outputs required")
			raw[i] = append(raw[i], v)
		}
	}
	scale := make([]float64, m+k)
	for j := range scale {
		a := []float64{}
		for i := range d {
			if years[i] == first {
				a = append(a, raw[i][j])
			}
		}
		scale[j] = median(a)
	}
	for i := range d {
		a := make([]float64, m+k)
		for j, v := range raw[i] {
			a[j] = v / scale[j]
		}
		X[i], Y[i] = a[:m], a[m:]
	}
	calls := 0
	res := 0.
	fails := map[string]int{}
	refs := func(i int, mode string) []int {
		a := []int{}
		for j := range d {
			if mode == "pooled" || (mode == "annual" && years[j] == years[i]) || (mode == "historical" && years[j] < years[i]) {
				a = append(a, j)
			}
		}
		return a
	}
	solve := func(ix []int, x, y []float64, kind, rt string, ww []float64) Sol {
		if len(ix) == 0 {
			return Sol{Status: "no_reference"}
		}
		l := len(ix)
		rad := kind == "radial" || kind == "input" || kind == "ddf"
		extra := 0
		if rad {
			extra = 1
		}
		A := [][]float64{}
		b := []float64{}
		obj := make([]float64, l+extra)
		add := func(row []float64, val float64) { A = append(A, row); b = append(b, val) }
		for j := 0; j < m; j++ {
			if kind == "cost" {
				break
			}
			a := make([]float64, l+extra)
			for h, i := range ix {
				a[h] = X[i][j]
			}
			v := x[j]
			if kind == "input" {
				a[l] = -v
				v = 0
			}
			add(a, v)
		}
		shift := 0.
		if kind == "ddf" {
			for _, v := range y {
				shift = math.Max(shift, v)
			}
		}
		if kind != "max" {
			for j := 0; j < k; j++ {
				a := make([]float64, l+extra)
				for h, i := range ix {
					a[h] = -Y[i][j]
				}
				v := -y[j]
				if kind == "radial" {
					a[l] = y[j]
					v = 0
				}
				if kind == "ddf" {
					a[l] = 1
					v += shift
				}
				add(a, v)
			}
		}
		if rt == "VRS" {
			a, b := make([]float64, l+extra), make([]float64, l+extra)
			for j := 0; j < l; j++ {
				a[j] = 1
				b[j] = -1
			}
			add(a, 1)
			add(b, -1)
		}
		if rad {
			obj[l] = 1
			if kind == "input" {
				obj[l] = -1
			}
		} else {
			for h, i := range ix {
				if kind == "cost" {
					for j, p := range c.Prices {
						obj[h] -= p * X[i][j] * scale[j]
					}
				} else {
					obj[h] = dot(Y[i], ww)
				}
			}
		}
		calls++
		s := lp(A, b, obj)
		if s.Status != "ok" {
			fails[s.Status]++
			return s
		}
		res = math.Max(res, s.Residual)
		if kind == "input" || kind == "cost" {
			s.Value = -s.Value
		}
		s.Value -= shift
		return s
	}
	rows, profiles, coalitions, pairs, dyn := []Row{}, []Row{}, []Row{}, []Row{}, []Row{}
	annotate := func(a []Row, i int) []Row {
		for _, r := range a {
			r["DMU"] = ids[i]
			r["year"] = years[i]
		}
		return a
	}
	for i := range d {
		ix := refs(i, c.Reference)
		x, y := X[i], Y[i]
		q := dot(y, w)
		r := Row{"DMU": ids[i], "year": years[i], "Q": q, "n_reference": len(ix)}
		status := []string{}
		kind := "radial"
		if c.Orientation == "input" {
			kind = "input"
		}
		sbw := make([]float64, k)
		for j := range sbw {
			sbw[j] = 1 / (float64(k) * y[j])
		}
		var dom Sol
		for _, p := range []struct {
			n, k, rt string
			ww       []float64
		}{{"CCR", kind, "CRS", w}, {"BCC", kind, "VRS", w}, {"SBM_O", "dominant", c.RTS, sbw}, {"DDF", "ddf", c.RTS, w}, {"V", "max", c.RTS, w}, {"VD", "dominant", c.RTS, w}} {
			s := solve(ix, x, y, p.k, p.rt, p.ww)
			r[p.n] = nil
			if s.Status != "ok" {
				status = append(status, p.n+":"+s.Status)
				continue
			}
			v := s.Value
			if p.n == "SBM_O" || ((p.n == "CCR" || p.n == "BCC") && kind == "radial") {
				if v <= eps {
					continue
				}
				v = 1 / v
			}
			r[p.n] = v
			if p.n == "VD" {
				dom = s
			}
		}
		r["MOEI"], r["MOEI_PR"], r["internal_gain"], r["scale_efficiency"] = nil, nil, nil, nil
		if v, ok := r["V"].(float64); ok && v > eps {
			r["MOEI"] = q / v
		}
		if a, ok := r["CCR"].(float64); ok {
			if b, ok := r["BCC"].(float64); ok && b > eps {
				r["scale_efficiency"] = a / b
			}
		}
		if dom.Status == "ok" && dom.Value > eps {
			r["MOEI_PR"] = q / dom.Value
			r["internal_gain"] = dom.Value - q
			peer := []string{}
			for h, j := range ix {
				if dom.X[h] > tol {
					peer = append(peer, fmt.Sprintf("%s/%d:%.8g", ids[j], years[j], dom.X[h]))
				}
			}
			r["MORE_peers"] = strings.Join(peer, " | ")
			for j, h := range c.Outputs {
				v := 0.
				for a, b := range ix {
					v += dom.X[a] * Y[b][j]
				}
				r["target_"+h] = v * scale[m+j]
				r["output_slack_"+h] = (v - y[j]) * scale[m+j]
			}
			for j, h := range c.Inputs {
				v := 0.
				for a, b := range ix {
					v += dom.X[a] * X[b][j]
				}
				r["input_slack_"+h] = (x[j] - v) * scale[j]
			}
			if c.Recovery {
				v := make([]float64, 1<<m)
				v[0] = dom.Value
				complete := true
				for mask := 1; mask < len(v); mask++ {
					xx := append([]float64{}, x...)
					for j := range xx {
						if mask&(1<<j) != 0 {
							xx[j] *= 1 + c.Expansion/100
						}
					}
					s := solve(ix, xx, y, "dominant", c.RTS, w)
					if s.Status != "ok" {
						complete = false
						break
					}
					v[mask] = s.Value
				}
				if complete {
					p, a, b, e := profile(v, c.Costs, c.Inputs, math.Min(q, dom.Value))
					for _, key := range []string{"RAI", "B90", "recovery_total"} {
						r[key] = p[key]
					}
					profiles = append(profiles, annotate(a, i)...)
					coalitions = append(coalitions, annotate(b, i)...)
					pairs = append(pairs, annotate(e, i)...)
				} else {
					status = append(status, "recovery_incomplete")
				}
			}
		}
		if len(c.Prices) > 0 {
			r["cost_efficiency"], r["allocative_efficiency"] = nil, nil
			s := solve(ix, x, y, "cost", c.RTS, w)
			te := solve(ix, x, y, "input", c.RTS, w)
			actual := dot(raw[i][:m], c.Prices)
			if s.Status == "ok" && actual > eps {
				r["cost_efficiency"] = s.Value / actual
				if te.Status == "ok" && te.Value > eps {
					r["allocative_efficiency"] = s.Value / actual / te.Value
				}
			} else {
				status = append(status, "cost:"+s.Status)
			}
		}
		r["status"] = "ok"
		if len(status) > 0 {
			r["status"] = strings.Join(status, "; ")
		}
		rows = append(rows, r)
	}
	if c.Dynamic {
		require(c.Year != "", "dynamic requires year")
		for i := range d {
			j, ok := idx[fmt.Sprintf("%s\x00%d", ids[i], years[i]+1)]
			if !ok {
				continue
			}
			vals, dist := []float64{}, []float64{}
			good := true
			for _, t := range []int{i, j} {
				for _, a := range []int{i, j} {
					v := solve(refs(t, "annual"), X[a], Y[a], "max", "CRS", w)
					s := solve(refs(t, "annual"), X[a], Y[a], "radial", "CRS", w)
					if v.Status != "ok" || s.Status != "ok" || v.Value <= eps || s.Value <= eps {
						good = false
					}
					vals = append(vals, v.Value)
					dist = append(dist, s.Value)
				}
			}
			r := Row{"DMU": ids[i], "year": years[j], "status": "undefined"}
			if good {
				a, b, e, f := vals[0], vals[1], vals[2], vals[3]
				q0, q1 := dot(Y[i], w), dot(Y[j], w)
				mec := (q1 / f) / (q0 / a)
				mcc := math.Sqrt(b / a * f / e)
				mfc := math.Sqrt(e / a * f / b)
				r = Row{"DMU": ids[i], "year": years[j], "status": "ok", "MEC": mec, "MCC": mcc, "MFC": mfc, "MDI": mec * mfc, "Malmquist": math.Sqrt(dist[0] / dist[1] * dist[2] / dist[3]), "Q_change": q1 / q0, "conservation_error": math.Abs(q1/q0 - mec*mcc*mfc)}
			}
			dyn = append(dyn, r)
		}
	}
	return map[string]any{"rows": rows, "profiles": profiles, "coalitions": coalitions, "interactions": pairs, "dynamic": dyn, "audit": Row{"observations": n, "LP_calls": calls, "max_constraint_residual": res, "failures": fails, "columns": cols, "scale": scale, "weights": w, "orientation": c.Orientation, "RTS": c.RTS, "reference": c.Reference}}
}
func writeCSV(path string, rows []Row) {
	if len(rows) == 0 {
		return
	}
	keys := map[string]bool{}
	for _, r := range rows {
		for k := range r {
			keys[k] = true
		}
	}
	h := []string{}
	for k := range keys {
		h = append(h, k)
	}
	sort.Strings(h)
	f, e := os.Create(path)
	if e != nil {
		panic(e)
	}
	defer f.Close()
	w := csv.NewWriter(f)
	w.Write(h)
	for _, r := range rows {
		a := []string{}
		for _, k := range h {
			v := r[k]
			s := ""
			if v != nil {
				s = fmt.Sprint(v)
				if _, ok := v.(string); ok && len(s) > 0 && strings.ContainsRune("=+-@", rune(s[0])) {
					s = "'" + s
				}
			}
			a = append(a, s)
		}
		w.Write(a)
	}
	w.Flush()
	if w.Error() != nil {
		panic(w.Error())
	}
}
func mean(rows []Row, k string) (float64, int) {
	v := 0.
	n := 0
	for _, r := range rows {
		if x, ok := r[k].(float64); ok && finite(x) {
			v += x
			n++
		}
	}
	if n == 0 {
		return 0, 0
	}
	return v / float64(n), n
}
func run(path string) {
	b, e := os.ReadFile(path)
	if e != nil {
		panic(e)
	}
	var probe map[string]json.RawMessage
	require(json.Unmarshal(b, &probe) == nil, "invalid JSON")
	var mode string
	json.Unmarshal(probe["mode"], &mode)
	if advMode(mode) {
		var model Row
		require(json.Unmarshal(b, &model) == nil, "invalid model")
		out := solveAdvanced(model)
		out["version"] = version
		text, e := json.MarshalIndent(out, "", "  ")
		require(e == nil, fmt.Sprint(e))
		if len(os.Args) == 4 && os.Args[2] == "--out" {
			require(os.WriteFile(os.Args[3], append(text, '\n'), 0644) == nil, "cannot write results")
		} else {
			fmt.Println(string(text))
		}
		return
	}
	if _, ok := probe["variables"]; ok || string(probe["mode"]) == `"finite"` {
		var out Row
		if string(probe["mode"]) == `"finite"` {
			var f FModel
			d := json.NewDecoder(strings.NewReader(string(b)))
			d.DisallowUnknownFields()
			require(d.Decode(&f) == nil, "invalid finite model fields")
			out = finiteModel(f)
		} else {
			var g GModel
			d := json.NewDecoder(strings.NewReader(string(b)))
			d.DisallowUnknownFields()
			e := d.Decode(&g)
			require(e == nil, fmt.Sprint(e))
			out = generalized(g)
		}
		out["version"] = version
		text, e := json.MarshalIndent(out, "", "  ")
		require(e == nil, fmt.Sprint(e))
		if len(os.Args) == 4 && os.Args[2] == "--out" {
			require(os.WriteFile(os.Args[3], append(text, '\n'), 0644) == nil, "cannot write results")
		} else {
			fmt.Println(string(text))
		}
		return
	}
	var c Config
	dec := json.NewDecoder(strings.NewReader(string(b)))
	dec.DisallowUnknownFields()
	if e = dec.Decode(&c); e != nil {
		panic(e)
	}
	if c.RTS == "" {
		c.RTS = "VRS"
	}
	if c.Reference == "" {
		c.Reference = "pooled"
	}
	if c.Orientation == "" {
		c.Orientation = "output"
	}
	require(c.Output != "" && (c.Mode == "universal" || c.Data != ""), "data and output required")
	base := filepath.Dir(path)
	resolve := func(p string) string {
		if filepath.IsAbs(p) {
			return p
		}
		return filepath.Join(base, p)
	}
	var d Data
	if c.Mode != "universal" {
		d = load(resolve(c.Data))
	}
	var out map[string]any
	switch c.Mode {
	case "universal":
		require(c.Universal != nil, "universal model required")
		out = universal(*c.Universal)
	case "dea":
		require(!(c.Orientation == "input" && c.Recovery), "legacy DEA recovery is output-oriented; use universal mode for minimization")
		out = dea(d, c)
	case "industry", "catalog":
		out = simple(d, c)
	default:
		panic("mode must be dea, industry, catalog or universal")
	}
	out["version"] = version
	out["configuration"] = c
	dest := resolve(c.Output)
	if e = os.MkdirAll(dest, 0755); e != nil {
		panic(e)
	}
	for k, v := range out {
		if a, ok := v.([]Row); ok {
			writeCSV(filepath.Join(dest, k+".csv"), a)
		}
	}
	b, e = json.MarshalIndent(out, "", "  ")
	if e != nil {
		panic(e)
	}
	if e = os.WriteFile(filepath.Join(dest, "results.json"), b, 0644); e != nil {
		panic(e)
	}
	rows := out["rows"].([]Row)
	var report strings.Builder
	fmt.Fprintf(&report, "MORE %s | Operational Efficiency Analysis Program\nMode: %s | Data: %s\nObservations: %d\n\n", version, c.Mode, c.Data, len(rows))
	for _, k := range []string{"CCR", "BCC", "SBM_O", "DDF", "MOEI", "MOEI_PR", "internal_gain", "recovery_total", "RAI", "B90", "cost_efficiency", "allocative_efficiency"} {
		if v, n := mean(rows, k); n > 0 {
			fmt.Fprintf(&report, "%-24s %.8f (n=%d)\n", k, v, n)
		}
	}
	if a, ok := out["audit"]; ok {
		fmt.Fprintf(&report, "\nAudit: %v\n", a)
	}
	fmt.Fprintln(&report, "\nSee rows.csv, profiles.csv, coalitions.csv, interactions.csv, dynamic.csv when applicable; results.json contains configuration and full results.\nResearch prototype. No universal empirical cutoffs. Modelled potential is not a forecast.")
	os.WriteFile(filepath.Join(dest, "report.txt"), []byte(report.String()), 0644)
	fmt.Print(report.String())
	fmt.Println("Results:", dest)
}
func main() {
	defer func() {
		if x := recover(); x != nil {
			fmt.Fprintln(os.Stderr, "MORE error:", x)
			os.Exit(1)
		}
	}()
	if len(os.Args) > 1 && (os.Args[1] == "--version" || os.Args[1] == "--help") {
		fmt.Println("MORE " + version + " | Usage: more [instruction.json]\nWithout arguments, enter the instruction file at the prompt.")
		return
	}
	p := ""
	if len(os.Args) > 1 {
		p = os.Args[1]
	} else {
		fmt.Print("MORE " + version + " — Instruction file (.json): ")
		p, _ = bufio.NewReader(os.Stdin).ReadString('\n')
		p = strings.TrimSpace(strings.Trim(p, "\r\n"))
	}
	require(p != "", "instruction file required")
	run(p)
}

// Universal model: linear technology, nonnegative decision variables, additive RHS relaxation.
// Every objective has explicit good/bad anchors and positive weight. Robust recourse by scenario.
type UObjective struct {
	Name, Sense          string
	Coeff                []float64
	Lower, Upper, Weight float64
}
type UAction struct {
	Name  string
	Cost  float64
	Relax []float64
}
type UScenario struct {
	Name string
	RHS  []float64
}
type UniversalModel struct {
	Variables      []string
	A              [][]float64
	Baseline       []float64
	Objectives     []UObjective
	Actions        []UAction
	Scenarios      []UScenario
	NonDegradation bool
}

func universal(u UniversalModel) map[string]any {
	n, m, k := len(u.Variables), len(u.A), len(u.Actions)
	require(n >= 1 && n <= 100 && m >= 1 && m <= 200 && k >= 1 && k <= 6 && len(u.Objectives) >= 1 && len(u.Objectives) <= 16 && len(u.Scenarios) >= 1 && len(u.Scenarios) <= 20, "model size out of range")
	vec := func(a []float64, l int) {
		require(len(a) == l, "vector length mismatch")
		for _, v := range a {
			require(finite(v), "nonfinite value")
		}
	}
	unique := func(a []string) {
		seen := map[string]bool{}
		for _, v := range a {
			require(strings.TrimSpace(v) != "" && !seen[v], "empty/duplicate name")
			seen[v] = true
		}
	}
	unique(u.Variables)
	vec(u.Baseline, n)
	for _, x := range u.Baseline {
		require(x >= 0, "negative baseline")
	}
	for _, a := range u.A {
		vec(a, n)
	}
	names := []string{}
	costs := []float64{}
	for _, a := range u.Actions {
		names = append(names, a.Name)
		costs = append(costs, a.Cost)
		vec(a.Relax, m)
		for _, v := range a.Relax {
			require(v >= 0, "actions must relax constraints")
		}
	}
	unique(names)
	checkCosts(costs, k)
	require(finite(sum(costs)), "nonfinite total cost")
	namesO := []string{}
	total := 0.
	for _, o := range u.Objectives {
		namesO = append(namesO, o.Name)
		vec(o.Coeff, n)
		require((o.Sense == "min" || o.Sense == "max") && finite(o.Lower) && finite(o.Upper) && finite(o.Upper-o.Lower) && o.Upper > o.Lower && finite(o.Weight) && o.Weight > 0, "invalid objective")
		total += o.Weight
	}
	unique(namesO)
	require(finite(total), "weight sum")
	c := make([]float64, n)
	offset := 0.
	A := append([][]float64{}, u.A...)
	extra := []float64{}
	raw0 := Row{}
	for _, o := range u.Objectives {
		r := o.Upper - o.Lower
		w := o.Weight / total
		sgn := 1.
		off := -o.Lower
		if o.Sense == "min" {
			sgn = -1
			off = o.Upper
		}
		v := dot(o.Coeff, u.Baseline)
		require(v >= o.Lower-tol && v <= o.Upper+tol, "baseline outside anchors")
		raw0[o.Name] = v
		offset += w * off / r
		neg := make([]float64, n)
		for j, x := range o.Coeff {
			c[j] += w * sgn * x / r
			neg[j] = -x
		}
		A = append(A, o.Coeff, neg)
		extra = append(extra, o.Upper, -o.Lower)
		if u.NonDegradation {
			if sgn > 0 {
				A = append(A, neg)
				extra = append(extra, -v)
			} else {
				A = append(A, o.Coeff)
				extra = append(extra, v)
			}
		}
	}
	q := offset + dot(c, u.Baseline)
	require(finite(q) && q >= -tol && q <= 1+tol, "invalid baseline utility")
	// No silent clipping of utility; reject out-of-range beyond tolerance.
	sn := []string{}
	for _, s := range u.Scenarios {
		sn = append(sn, s.Name)
		vec(s.RHS, m)
		for j, a := range u.A {
			require(dot(a, u.Baseline) <= s.RHS[j]+tol, "baseline infeasible in scenario "+s.Name)
		}
	}
	unique(sn)
	v := make([]float64, 1<<k)
	targets := []Row{}
	res := 0.
	utilityBoundResidual := math.Max(0, math.Max(-q, q-1))
	for mask := range v {
		v[mask] = math.Inf(1)
		for _, s := range u.Scenarios {
			b := append([]float64{}, s.RHS...)
			for j, a := range u.Actions {
				if mask&(1<<j) != 0 {
					for i, x := range a.Relax {
						b[i] += x
					}
				}
			}
			b = append(b, extra...)
			sol := lp(A, b, c)
			require(sol.Status == "ok", fmt.Sprintf("LP %s mask %d scenario %s", sol.Status, mask, s.Name))
			val := offset + sol.Value
			require(finite(val) && val >= q-tol && val <= 1+tol, "invalid optimal utility")
			// Retain the computed utility; numerical deviations are recorded below.
			utilityBoundResidual = math.Max(utilityBoundResidual, math.Max(q-val, val-1))
			v[mask] = math.Min(v[mask], val)
			res = math.Max(res, sol.Residual)
			raw := Row{}
			for _, o := range u.Objectives {
				raw[o.Name] = dot(o.Coeff, sol.X)
			}
			targets = append(targets, Row{"mask": mask, "scenario": s.Name, "utility": val, "decisions": sol.X, "objectives": raw})
		}
	}
	p, curve, all, pairs := profile(v, costs, names, q)
	p["baseline_objectives"] = raw0
	fullPotential := v[0] + p["recovery_total"].(float64)
	p["total_gap"] = fullPotential - q
	p["full_potential"] = fullPotential
	for _, rows := range [][]Row{curve, all} {
		for _, r := range rows {
			r["potential"] = v[r["mask"].(int)]
			if _, ok := r["budget"]; ok {
				r["residual_gap"] = fullPotential - v[r["mask"].(int)]
			}
		}
	}
	return map[string]any{"rows": []Row{p}, "profiles": curve, "coalitions": all, "interactions": pairs, "targets": targets, "audit": Row{"LP_calls": len(v) * len(u.Scenarios), "max_constraint_residual": res, "robust_policy": "adaptive recourse; max_A min_s max_x utility", "non_degradation": u.NonDegradation, "max_utility_bound_residual": utilityBoundResidual, "budget_arithmetic": "exact decimal sums of round-trip input values"}}
}

// MORE 2.5 generalized engine. Nonnegative LP/MILP, finite RHS scenarios,
// exact decimal intervention resource accounting, and finite candidate adapter.
const gtol = 1e-8
const gMaxNodes = 30000

type GResource struct {
	Name           string
	Coeff          []float64
	Limit          json.Number
	ReferenceLimit json.Number `json:"reference_limit"`
}
type GAction struct {
	Name  string
	Relax []float64
	Use   map[string]json.Number
}
type GObjective struct {
	Name, Sense  string
	Coeff        []float64
	Lower, Upper float64
	Weight       *float64
}
type GModel struct {
	Name             string
	Variables, Types []string
	Baseline         []float64
	Objectives       []GObjective
	A                [][]float64
	RHS              []float64
	Scenarios        []UScenario
	Resources        []GResource
	Actions          []GAction
	NonDegradation   *bool
	Recourse         string
	ResourceGrid     bool `json:"resource_grid"`
}

func gvec(a []float64, n int) {
	require(len(a) == n, "vector length mismatch")
	for _, v := range a {
		require(finite(v), "nonfinite vector")
	}
}
func gnames(a []string) {
	seen := map[string]bool{}
	for _, v := range a {
		require(strings.TrimSpace(v) != "" && !seen[v], "empty or duplicate name")
		seen[v] = true
	}
}
func grat(v json.Number) *big.Rat {
	if v == "" {
		v = "0"
	}
	r, ok := new(big.Rat).SetString(string(v))
	require(ok && r.Sign() >= 0, "invalid decimal resource")
	return r
}
func gf(r *big.Rat) float64 {
	v, _ := r.Float64()
	require(finite(v), "resource outside numeric range")
	return v
}
func gt(r *big.Rat) string { // exact terminating decimal (all input decimals and grid fractions terminate).
	d := new(big.Int).Set(r.Denom())
	two, five := big.NewInt(2), big.NewInt(5)
	a, b := 0, 0
	for new(big.Int).Mod(d, two).Sign() == 0 {
		d.Quo(d, two)
		a++
	}
	for new(big.Int).Mod(d, five).Sign() == 0 {
		d.Quo(d, five)
		b++
	}
	require(d.Cmp(big.NewInt(1)) == 0, "nondecimal resource")
	if b > a {
		a = b
	}
	return r.FloatString(a)
}
func gscale(A [][]float64, b, c []float64) Sol {
	n := len(c)
	scale := make([]float64, n)
	for j := 0; j < n; j++ {
		u := math.Inf(1)
		for i, row := range A {
			if row[j] <= 0 || b[i] < 0 {
				continue
			}
			positive := true
			for _, v := range row {
				if v < 0 {
					positive = false
					break
				}
			}
			if positive {
				u = math.Min(u, b[i]/row[j])
			}
		}
		scale[j] = 1
		if finite(u) && u > 0 {
			scale[j] = math.Max(1e-12, math.Min(1e12, u))
		}
	}
	M := make([][]float64, len(A))
	rhs := make([]float64, len(b))
	cs := make([]float64, n)
	for j := range c {
		cs[j] = c[j] * scale[j]
	}
	for i, row := range A {
		M[i] = make([]float64, n)
		d := math.Abs(b[i])
		for j, v := range row {
			M[i][j] = v * scale[j]
			d = math.Max(d, math.Abs(M[i][j]))
		}
		if d == 0 {
			d = 1
		}
		for j := range row {
			M[i][j] /= d
		}
		rhs[i] = b[i] / d
	}
	sol := lp(M, rhs, cs)
	if sol.Status != "ok" {
		return sol
	}
	for j := range sol.X {
		sol.X[j] *= scale[j]
	}
	sol.Value = dot(c, sol.X)
	sol.Residual = gcheck(A, b, sol.X)
	return sol
}
func gcheck(A [][]float64, b, x []float64) float64 {
	r := 0.
	for _, v := range x {
		require(finite(v) && v >= -gtol, "numerical nonnegativity failure")
		r = math.Max(r, -v)
	}
	for i, row := range A {
		d := dot(row, x) - b[i]
		require(finite(d) && d <= gtol*math.Max(1, math.Abs(b[i])), "numerical primal feasibility failure")
		r = math.Max(r, d)
	}
	return r
}
func generalized(u GModel) Row {
	n, m, p, h := len(u.Variables), len(u.Actions), len(u.Resources), len(u.A)
	require(n >= 1 && n <= 100 && m <= 10 && p <= 20 && h <= 200 && len(u.Objectives) > 0 && len(u.Objectives) <= 16, "model size out of range")
	gnames(u.Variables)
	gvec(u.Baseline, n)
	for _, r := range u.A {
		gvec(r, n)
	}
	if len(u.Types) == 0 {
		u.Types = make([]string, n)
		for j := range u.Types {
			u.Types[j] = "continuous"
		}
	}
	require(len(u.Types) == n, "types length")
	ints := []int{}
	A := append([][]float64{}, u.A...)
	br := []float64{}
	c := make([]float64, n)
	offset, wSum := 0., 0.
	nd := u.NonDegradation == nil || *u.NonDegradation
	for j, t := range u.Types {
		require(t == "continuous" || t == "integer" || t == "binary", "invalid type")
		if t != "continuous" {
			ints = append(ints, j)
			require(math.Abs(u.Baseline[j]-math.Round(u.Baseline[j])) <= gtol, "fractional baseline")
		}
	}
	names := []string{}
	r0, r1 := []*big.Rat{}, []*big.Rat{}
	for _, r := range u.Resources {
		names = append(names, r.Name)
		coeff := r.Coeff
		if coeff == nil {
			coeff = make([]float64, n)
		}
		gvec(coeff, n)
		for _, v := range coeff {
			require(v >= 0, "negative resource coefficient")
		}
		A = append(A, coeff)
		require(r.Limit != "", "resource limit missing")
		a := grat(r.Limit)
		b := a
		if r.ReferenceLimit != "" {
			b = grat(r.ReferenceLimit)
		}
		require(b.Cmp(a) >= 0, "reference must expand current limits")
		r0 = append(r0, a)
		r1 = append(r1, b)
	}
	gnames(names)
	on := []string{}
	for _, o := range u.Objectives {
		on = append(on, o.Name)
		gvec(o.Coeff, n)
		require(finite(o.Lower) && finite(o.Upper) && o.Upper > o.Lower && (o.Sense == "max" || o.Sense == "min") && (o.Weight == nil || (*o.Weight > 0 && finite(*o.Weight))), "invalid objective")
		if o.Weight == nil {
			wSum++
		} else {
			wSum += *o.Weight
		}
	}
	gnames(on)
	require(finite(wSum), "invalid weight sum")
	neg := func(a []float64) []float64 {
		v := make([]float64, len(a))
		for j, x := range a {
			v[j] = -x
		}
		return v
	}
	for _, o := range u.Objectives {
		w := 1. / wSum
		if o.Weight != nil {
			w = *o.Weight / wSum
		}
		d := o.Upper - o.Lower
		sign := 1.
		k := -o.Lower / d
		if o.Sense == "min" {
			sign = -1
			k = o.Upper / d
		}
		for j, v := range o.Coeff {
			c[j] += w * sign * v / d
		}
		offset += w * k
		A = append(A, o.Coeff, neg(o.Coeff))
		br = append(br, o.Upper, -o.Lower)
		if nd {
			z := dot(o.Coeff, u.Baseline)
			if sign == 1 {
				A = append(A, neg(o.Coeff))
				br = append(br, -z)
			} else {
				A = append(A, o.Coeff)
				br = append(br, z)
			}
		}
	}
	for j, t := range u.Types {
		if t == "binary" {
			r := make([]float64, n)
			r[j] = 1
			A = append(A, r)
			br = append(br, 1)
		}
	}
	q := dot(c, u.Baseline) + offset
	require(finite(q) && q >= -gtol && q <= 1+gtol, "invalid baseline utility")
	if len(u.Scenarios) == 0 {
		u.Scenarios = []UScenario{{Name: "nominal", RHS: u.RHS}}
	}
	require(len(u.Scenarios) <= 20, "too many scenarios")
	sn := []string{}
	for _, s := range u.Scenarios {
		sn = append(sn, s.Name)
		gvec(s.RHS, h)
	}
	gnames(sn)
	mode := u.Recourse
	if mode == "" {
		mode = "adaptive"
	}
	require(mode == "adaptive" || mode == "static", "invalid recourse")
	an := []string{}
	uses := [][]*big.Rat{}
	for j, a := range u.Actions {
		an = append(an, a.Name)
		if a.Relax == nil {
			u.Actions[j].Relax = make([]float64, h)
		}
		gvec(u.Actions[j].Relax, h)
		for k := range a.Use {
			found := false
			for _, nm := range names {
				if k == nm {
					found = true
				}
			}
			require(found, "unknown resource in action")
		}
		v := []*big.Rat{}
		for _, nm := range names {
			v = append(v, grat(a.Use[nm]))
		}
		uses = append(uses, v)
	}
	gnames(an)
	calls, nodes := 0, 0
	maxres := 0.
	maxInt := 0.
	solve := func(M [][]float64, b []float64) Sol {
		best := Sol{Status: "infeasible"}
		var branch func([][]float64, []float64)
		branch = func(N [][]float64, r []float64) {
			nodes++
			require(nodes <= gMaxNodes, "node limit reached: no certified result")
			sol := gscale(N, r, c)
			if sol.Status == "infeasible" {
				return
			}
			require(sol.Status == "ok", "LP status: "+sol.Status)
			maxres = math.Max(maxres, sol.Residual)
			if best.Status == "ok" && sol.Value <= best.Value+1e-10 {
				return
			}
			j := -1
			for _, k := range ints {
				if math.Abs(sol.X[k]-math.Round(sol.X[k])) > gtol {
					j = k
					break
				}
			}
			if j < 0 {
				for _, k := range ints {
					maxInt = math.Max(maxInt, math.Abs(sol.X[k]-math.Round(sol.X[k])))
					sol.X[k] = math.Round(sol.X[k])
				}
				maxres = math.Max(maxres, gcheck(N, r, sol.X))
				sol.Value = dot(c, sol.X)
				best = sol
				return
			}
			v := make([]float64, n)
			v[j] = 1
			branch(append(append([][]float64{}, N...), v), append(append([]float64{}, r...), math.Floor(sol.X[j])))
			branch(append(append([][]float64{}, N...), neg(v)), append(append([]float64{}, r...), -math.Ceil(sol.X[j])))
		}
		calls++
		branch(M, b)
		return best
	}
	system := func(mask int, cap []*big.Rat) ([][]float64, []*big.Rat) {
		cons := make([]*big.Rat, p)
		for i := range cons {
			cons[i] = new(big.Rat)
		}
		shift := make([]float64, h)
		for j, a := range u.Actions {
			if mask>>j&1 != 0 {
				for i, v := range uses[j] {
					cons[i].Add(cons[i], v)
				}
				for i, v := range a.Relax {
					shift[i] += v
				}
			}
		}
		rem := []float64{}
		for i, v := range cons {
			if v.Cmp(cap[i]) > 0 {
				return nil, nil
			}
			rem = append(rem, gf(new(big.Rat).Sub(cap[i], v)))
		}
		bs := [][]float64{}
		for _, s := range u.Scenarios {
			r := []float64{}
			for i, v := range s.RHS {
				r = append(r, v+shift[i])
			}
			r = append(r, rem...)
			r = append(r, br...)
			bs = append(bs, r)
		}
		return bs, cons
	}
	bs, _ := system(0, r0)
	for _, b := range bs {
		gcheck(A, b, u.Baseline)
	}
	maps := func(keys []string, values []float64) Row {
		r := Row{}
		for i, k := range keys {
			r[k] = values[i]
		}
		return r
	}
	limmap := func(cap []*big.Rat) Row {
		r := Row{}
		for i, k := range names {
			r[k] = gt(cap[i])
		}
		return r
	}
	evaluate := func(mask int, cap []*big.Rat) Row {
		bs, cons := system(mask, cap)
		if bs == nil {
			return nil
		}
		sols := []Sol{}
		if mode == "static" {
			M := [][]float64{}
			b := []float64{}
			for _, r := range bs {
				M = append(M, A...)
				b = append(b, r...)
			}
			s := solve(M, b)
			for range bs {
				sols = append(sols, s)
			}
		} else {
			for _, b := range bs {
				sols = append(sols, solve(A, b))
			}
		}
		value := math.Inf(1)
		targets := []Row{}
		for i, s := range sols {
			if s.Status != "ok" {
				return nil
			}
			v := s.Value + offset
			require(finite(v) && v >= -gtol && v <= 1+gtol, "utility outside anchors")
			value = math.Min(value, v)
			ov := []float64{}
			for _, o := range u.Objectives {
				ov = append(ov, dot(o.Coeff, s.X))
			}
			ru := []float64{}
			for j := range names {
				ru = append(ru, dot(A[h+j], s.X)+gf(cons[j]))
			}
			targets = append(targets, Row{"scenario": u.Scenarios[i].Name, "decision": maps(u.Variables, s.X), "objectives": maps(on, ov), "resource_use": maps(names, ru), "utility": v})
		}
		acts := []string{}
		for j, a := range u.Actions {
			if mask>>j&1 != 0 {
				acts = append(acts, a.Name)
			}
		}
		return Row{"mask": mask, "actions": acts, "potential": value, "action_use": limmap(cons), "targets": targets}
	}
	type entry struct {
		best Row
		all  []Row
	}
	cache := map[string]entry{}
	val := func(r Row) float64 { return r["potential"].(float64) }
	best := func(cap []*big.Rat) entry {
		key := ""
		for _, v := range cap {
			key += v.RatString() + ";"
		}
		if r, ok := cache[key]; ok {
			return r
		}
		e := entry{all: []Row{}}
		for mask := 0; mask < 1<<m; mask++ {
			r := evaluate(mask, cap)
			if r == nil {
				continue
			}
			e.all = append(e.all, r)
			if e.best == nil || val(r) > val(e.best)+1e-10 || (math.Abs(val(r)-val(e.best)) <= 1e-10 && len(r["actions"].([]string)) < len(e.best["actions"].([]string))) {
				e.best = r
			}
		}
		require(e.best != nil, "no feasible policy")
		cache[key] = e
		return e
	}
	initial := evaluate(0, r0)
	require(initial != nil, "baseline optimization failed")
	cur := best(r0)
	ref := best(r1)
	v0, vc, vr := val(initial), val(cur.best), val(ref.best)
	require(v0 >= q-gtol && vc >= v0-gtol && vr >= vc-gtol, "inconsistent nested potentials")
	g := vr - v0
	ratio := func(a, b float64) any {
		if b > gtol {
			return a / b
		}
		return nil
	}
	capAt := func(fs []int, den int64) []*big.Rat {
		r := []*big.Rat{}
		for i, f := range fs {
			d := new(big.Rat).Sub(r1[i], r0[i])
			d.Mul(d, big.NewRat(int64(f), den))
			r = append(r, new(big.Rat).Add(r0[i], d))
		}
		return r
	}
	paths := []Row{}
	for f := 0; f <= 4; f++ {
		fs := make([]int, p)
		for i := range fs {
			fs[i] = f
		}
		cap := capAt(fs, 4)
		z := best(cap).best
		paths = append(paths, Row{"fraction": float64(f) / 4, "limits": limmap(cap), "potential": val(z), "RCI": ratio(val(z)-v0, g), "actions": z["actions"]})
	}
	diag := []Row{}
	for i, nm := range names {
		cap := append([]*big.Rat{}, r0...)
		cap[i] = r1[i]
		z := best(cap).best
		diag = append(diag, Row{"resource": nm, "gain": val(z) - vc, "potential": val(z)})
	}
	grid, r90, pairs := []Row{}, []Row{}, []Row{}
	if u.ResourceGrid {
		require(p <= 4, "grid limited to four resources")
		fs := make([]int, p)
		var visit func(int)
		visit = func(i int) {
			if i < p {
				for f := 0; f <= 2; f++ {
					fs[i] = f
					visit(i + 1)
				}
				return
			}
			cap := capAt(fs, 2)
			ls := []string{}
			fr := []float64{}
			for j, v := range cap {
				ls = append(ls, gt(v))
				fr = append(fr, float64(fs[j])/2)
			}
			grid = append(grid, Row{"limits": ls, "fractions": fr, "potential": val(best(cap).best)})
		}
		visit(0)
		if vr-vc > gtol {
			hits := []Row{}
			for _, a := range grid {
				if val(a) >= vc+.9*(vr-vc)-gtol {
					hits = append(hits, a)
				}
			}
			for i, a := range hits {
				dom := false
				for j, b := range hits {
					if i == j {
						continue
					}
					le, lt := true, false
					for k, s := range a["limits"].([]string) {
						x, y := grat(json.Number(b["limits"].([]string)[k])), grat(json.Number(s))
						cmp := x.Cmp(y)
						if cmp > 0 {
							le = false
						}
						if cmp < 0 {
							lt = true
						}
					}
					if le && (lt || j < i) {
						dom = true
						break
					}
				}
				if !dom {
					r90 = append(r90, a)
				}
			}
		}
		for i := 0; i < p; i++ {
			for j := i + 1; j < p; j++ {
				cap := append([]*big.Rat{}, r0...)
				cap[i] = r1[i]
				cap[j] = r1[j]
				pairs = append(pairs, Row{"resources": []string{names[i], names[j]}, "interaction": val(best(cap).best) - val(diag[i]) - val(diag[j]) + vc})
			}
		}
	}
	backend := "LP/native simplex"
	if len(ints) > 0 {
		backend = "MILP/native branch-and-bound"
	}
	return Row{"model": u.Name, "backend": backend, "recourse": mode, "resource_names": names, "Q": q, "V0": v0, "V_current": vc, "V_reference": vr, "MOEI": ratio(q, v0), "internal_gain": v0 - q, "action_gain_current": vc - v0, "resource_expansion_gain": vr - vc, "total_gain": vr - q, "conservation_residual": (vr - q) - ((v0 - q) + (vc - v0) + (vr - vc)), "RCI_current": ratio(vc-v0, g), "initial": initial, "current": cur.best, "reference": ref.best, "coalitions_current": cur.all, "path_samples": paths, "diagnostic": diag, "grid": grid, "R90_expansion_grid": r90, "resource_interactions": pairs, "lp_calls": calls, "lp_nodes": nodes, "max_primal_residual": maxres, "max_integrality_rounding": maxInt, "optimality_scope": "floating-point solver; no independent dual certificate", "node_limit": gMaxNodes}
}

type FObjective struct {
	Name, Sense  string
	Lower, Upper float64
	Weight       *float64
}
type FResource struct {
	Name           string
	Limit          json.Number
	ReferenceLimit json.Number `json:"reference_limit"`
}
type FRecord struct {
	Decision, Scenario int
	Objectives         []float64
	ResourceUse        []float64 `json:"resource_use"`
}
type FModel struct {
	Mode, Name, Kind, Recourse string
	Decisions, Scenarios       []any
	BaselineIndex              int `json:"baseline_index"`
	Objectives                 []FObjective
	Resources                  []FResource
	Records                    []FRecord
	NonDegradation             *bool
}

func finiteModel(u FModel) Row {
	nd, ns := len(u.Decisions), len(u.Scenarios)
	require(nd > 0 && ns > 0 && ns <= 100 && nd*ns <= 100000 && u.BaselineIndex >= 0 && u.BaselineIndex < nd, "invalid finite decisions/scenarios")
	mode := u.Recourse
	if mode == "" {
		mode = "static"
	}
	require(mode == "static" || mode == "adaptive", "invalid recourse")
	require(len(u.Objectives) > 0 && len(u.Objectives) <= 16 && len(u.Resources) <= 20, "invalid finite objectives/resources")
	w := []float64{}
	on, rn := []string{}, []string{}
	for _, o := range u.Objectives {
		on = append(on, o.Name)
		v := 1.
		if o.Weight != nil {
			v = *o.Weight
		}
		require(v > 0 && finite(v) && finite(o.Lower) && finite(o.Upper) && o.Upper > o.Lower && (o.Sense == "max" || o.Sense == "min"), "invalid objective")
		w = append(w, v)
	}
	gnames(on)
	ws := sum(w)
	require(finite(ws), "invalid weights")
	r0, r1 := []float64{}, []float64{}
	for _, r := range u.Resources {
		rn = append(rn, r.Name)
		require(r.Limit != "", "resource limit missing")
		a := gf(grat(r.Limit))
		b := a
		if r.ReferenceLimit != "" {
			b = gf(grat(r.ReferenceLimit))
		}
		require(b >= a, "reference must expand limits")
		r0 = append(r0, a)
		r1 = append(r1, b)
	}
	gnames(rn)
	if u.Kind == "mm1" {
		require(len(u.Objectives) == 2 && len(u.Resources) == 1 && len(u.Records) == 0, "mm1 requires two objectives and one resource")
		for i, d := range u.Decisions {
			mu, ok := d.(float64)
			require(ok && finite(mu) && mu > 0, "invalid service rate")
			for j, s := range u.Scenarios {
				a, ok := s.(float64)
				require(ok && finite(a) && a >= 0, "invalid arrival rate")
				if mu > a {
					u.Records = append(u.Records, FRecord{i, j, []float64{1 / (mu - a), mu}, []float64{mu}})
				}
			}
		}
	} else {
		require(u.Kind == "" || u.Kind == "table", "unknown finite kind")
	}
	table := map[[2]int]Row{}
	seen := map[[2]int]bool{}
	for _, r := range u.Records {
		key := [2]int{r.Decision, r.Scenario}
		require(r.Decision >= 0 && r.Decision < nd && r.Scenario >= 0 && r.Scenario < ns && !seen[key], "invalid or duplicate record")
		seen[key] = true
		gvec(r.Objectives, len(w))
		gvec(r.ResourceUse, len(r0))
		z := []float64{}
		valid := true
		for i, v := range r.Objectives {
			o := u.Objectives[i]
			if v < o.Lower || v > o.Upper {
				valid = false
			}
			a := (v - o.Lower) / (o.Upper - o.Lower)
			if o.Sense == "min" {
				a = (o.Upper - v) / (o.Upper - o.Lower)
			}
			z = append(z, a)
		}
		for _, v := range r.ResourceUse {
			require(v >= 0, "negative resource use")
		}
		if valid {
			table[key] = Row{"decision": u.Decisions[r.Decision], "scenario": u.Scenarios[r.Scenario], "objectives": r.Objectives, "resource_use": r.ResourceUse, "z": z, "utility": dot(w, z) / ws}
		}
	}
	fits := func(r Row, cap []float64) bool {
		if r == nil {
			return false
		}
		for i, v := range r["resource_use"].([]float64) {
			if v > cap[i] {
				return false
			}
		}
		return true
	}
	val := func(r Row) float64 { return r["utility"].(float64) }
	base := []Row{}
	q := math.Inf(1)
	for j := 0; j < ns; j++ {
		r := table[[2]int{u.BaselineIndex, j}]
		require(fits(r, r0), "baseline infeasible")
		base = append(base, r)
		q = math.Min(q, val(r))
	}
	allowed := func(i, j int, cap []float64) Row {
		r := table[[2]int{i, j}]
		if !fits(r, cap) {
			return nil
		}
		if u.NonDegradation == nil || *u.NonDegradation {
			for k, v := range r["z"].([]float64) {
				if v < base[j]["z"].([]float64)[k]-1e-12 {
					return nil
				}
			}
		}
		return r
	}
	best := func(cap []float64) Row {
		targets := []Row{}
		v := math.Inf(1)
		if mode == "adaptive" {
			for j := 0; j < ns; j++ {
				var r Row
				for i := 0; i < nd; i++ {
					t := allowed(i, j, cap)
					if t != nil && (r == nil || val(t) > val(r)) {
						r = t
					}
				}
				require(r != nil, "no feasible decision")
				targets = append(targets, r)
				v = math.Min(v, val(r))
			}
		} else {
			v = math.Inf(-1)
			for i := 0; i < nd; i++ {
				rr := []Row{}
				a := math.Inf(1)
				for j := 0; j < ns; j++ {
					t := allowed(i, j, cap)
					if t == nil {
						break
					}
					rr = append(rr, t)
					a = math.Min(a, val(t))
				}
				if len(rr) == ns && a > v {
					v = a
					targets = rr
				}
			}
			require(len(targets) == ns, "no common feasible decision")
		}
		return Row{"potential": v, "targets": targets}
	}
	cur, ref := best(r0), best(r1)
	v, vr := cur["potential"].(float64), ref["potential"].(float64)
	var e any
	if v > 0 {
		e = q / v
	}
	return Row{"model": u.Name, "backend": "finite enumeration", "scope": "supplied candidates only", "recourse": mode, "resource_names": rn, "evaluations": nd * ns, "Q": q, "V0": v, "V_current": v, "V_reference": vr, "MOEI": e, "internal_gain": v - q, "action_gain_current": 0., "resource_expansion_gain": vr - v, "total_gain": vr - q, "current": cur, "reference": ref}
}

// MORE 3.0 advanced modes. Appended to main.go for single-file compilation.
func advMap(x any) Row { m, ok := x.(map[string]any); require(ok, "expected object"); return m }
func advArr(x any) []any {
	if x == nil {
		return nil
	}
	a, ok := x.([]any)
	require(ok, "expected array")
	return a
}
func advNum(x any) float64 {
	v, ok := x.(float64)
	require(ok && finite(v), "expected finite number")
	return v
}
func advDefault(x any, d float64) float64 {
	if x == nil {
		return d
	}
	return advNum(x)
}
func advStr(x any) string { v, ok := x.(string); require(ok, "expected string"); return v }
func advString(x any, d string) string {
	if x == nil {
		return d
	}
	return advStr(x)
}
func advInt(x any, l, h int) int {
	v := advNum(x)
	require(v == math.Trunc(v) && v >= float64(l) && v <= float64(h), "integer out of range")
	return int(v)
}
func advVec(x any, n int) []float64 {
	a := advArr(x)
	require(len(a) == n, "vector length")
	v := make([]float64, n)
	for i, z := range a {
		v[i] = advNum(z)
	}
	return v
}
func advNames(x any) []string {
	a := advArr(x)
	s := []string{}
	for _, z := range a {
		s = append(s, advStr(z))
	}
	return s
}
func advLP(A [][]float64, b, c []float64) Sol {
	s := gscale(A, b, c)
	require(s.Status == "ok", "LP "+s.Status)
	return s
}
func advMetrics(q, v float64) Row {
	var e any
	if q >= 0 && v > 0 && q <= v {
		e = q / v
	}
	return Row{"Q": q, "V": v, "MOEI": e, "internal_gain": v - q}
}
func advMerge(a, b Row) Row {
	for k, v := range b {
		a[k] = v
	}
	return a
}
func advUtility(raw []float64, objs []any) float64 {
	require(len(raw) == len(objs) && len(raw) > 0, "objective count")
	s, w := 0., 0.
	for i, o0 := range objs {
		o := advMap(o0)
		l, u, p := advNum(o["lower"]), advNum(o["upper"]), advDefault(o["weight"], 1)
		sense := advStr(o["sense"])
		require(u > l && p > 0 && (sense == "min" || sense == "max") && finite(raw[i]), "objective anchors/weight/sense")
		z := (raw[i] - l) / (u - l)
		if sense == "min" {
			z = (u - raw[i]) / (u - l)
		}
		s += p * z
		w += p
	}
	return s / w
}
func advExpr(e any, x []float64, d int) float64 {
	require(d < 40, "expression depth")
	if v, ok := e.(float64); ok {
		return advNum(v)
	}
	a := advArr(e)
	require(len(a) >= 2, "invalid expression")
	op := advStr(a[0])
	if op == "x" {
		require(len(a) == 2, "x index")
		return x[advInt(a[1], 0, len(x)-1)]
	}
	v := advExpr(a[1], x, d+1)
	if len(a) == 2 {
		switch op {
		case "neg":
			return -v
		case "abs":
			return math.Abs(v)
		case "sqrt":
			return math.Sqrt(v)
		case "exp":
			return math.Exp(v)
		case "log":
			return math.Log(v)
		case "sin":
			return math.Sin(v)
		case "cos":
			return math.Cos(v)
		}
	}
	if len(a) == 3 {
		w := advExpr(a[2], x, d+1)
		switch op {
		case "add":
			return v + w
		case "sub":
			return v - w
		case "mul":
			return v * w
		case "div":
			return v / w
		case "pow":
			return math.Pow(v, w)
		case "min":
			return math.Min(v, w)
		case "max":
			return math.Max(v, w)
		}
	}
	panic("unknown expression operator or arity: " + op)
}
func advNLP(m Row) Row {
	bounds0 := advArr(m["bounds"])
	n := len(bounds0)
	objs, cs := advArr(m["objectives"]), advArr(m["constraints"])
	require(n >= 1 && n <= 16 && len(objs) >= 1 && len(objs) <= 16 && len(cs) <= 100, "NLP limits")
	bounds := [][]float64{}
	for _, r := range bounds0 {
		v := advVec(r, 2)
		require(v[1] > v[0], "ordered bounds")
		bounds = append(bounds, v)
	}
	base := advVec(m["baseline"], n)
	raws := func(x []float64) []float64 {
		r := []float64{}
		for _, o := range objs {
			r = append(r, advExpr(advMap(o)["expr"], x, 0))
		}
		return r
	}
	br := raws(base)
	t0 := make([]float64, n)
	for i, v := range base {
		t0[i] = (v - bounds[i][0]) / (bounds[i][1] - bounds[i][0])
		require(t0[i] >= 0 && t0[i] <= 1, "baseline outside bounds")
	}
	type point struct {
		score, viol float64
		x, raw      []float64
	}
	best := point{score: math.Inf(-1)}
	evals := 0
	assess := func(t []float64) point {
		evals++
		x := make([]float64, n)
		for i, v := range t {
			x[i] = bounds[i][0] + v*(bounds[i][1]-bounds[i][0])
		}
		raw := raws(x)
		viol := 0.
		for _, r := range cs {
			c := advMap(r)
			scale := advDefault(c["scale"], 1)
			sense := advStr(c["sense"])
			require(scale > 0 && (sense == "le" || sense == "ge" || sense == "eq"), "constraint definition")
			v := (advExpr(c["expr"], x, 0) - advDefault(c["rhs"], 0)) / scale
			if !finite(v) {
				return point{score: math.Inf(-1), viol: math.Inf(1)}
			}
			if sense == "ge" {
				v = -v
			} else if sense == "eq" {
				v = math.Abs(v)
			}
			viol = math.Max(viol, v)
		}
		for _, v := range raw {
			if !finite(v) {
				return point{score: math.Inf(-1), viol: math.Inf(1)}
			}
		}
		u := advUtility(raw, objs)
		for i, o0 := range objs {
			o := advMap(o0)
			l, h := advNum(o["lower"]), advNum(o["upper"])
			z := (raw[i] - l) / (h - l)
			viol = math.Max(viol, math.Max(-z, z-1))
			if m["nonDegradation"] == true {
				v := (raw[i] - br[i]) / (h - l)
				if o["sense"] == "max" {
					v = -v
				}
				viol = math.Max(viol, v)
			}
		}
		p := point{u, viol, x, raw}
		if viol <= 1e-7 && u > best.score {
			best = p
		}
		return p
	}
	baseline := assess(t0)
	require(baseline.viol <= 1e-7, "baseline infeasible")
	starts := advInt(advDefault(m["starts"], 12), 1, 40)
	steps := advInt(advDefault(m["iterations"], 250), 10, 1000)
	seed := uint32(123456789)
	rnd := func() float64 { seed = seed*1664525 + 1013904223; return (float64(seed) + .5) / 4294967296 }
	for k := 0; k < starts; k++ {
		t := append([]float64{}, t0...)
		if k > 0 {
			for j := range t {
				t[j] = rnd()
			}
		}
		for _, rho := range []float64{1, 100, 10000, 1000000} {
			r := assess(t)
			h := .25
			for it := 0; it < steps && h > 1e-9; it++ {
				var next []float64
				rr := r
				for j := 0; j < n; j++ {
					for _, sg := range []float64{-1, 1} {
						a := append([]float64{}, t...)
						a[j] = math.Max(0, math.Min(1, a[j]+sg*h))
						p := assess(a)
						if p.score-rho*p.viol > rr.score-rho*rr.viol+1e-14 {
							next = a
							rr = p
						}
					}
				}
				hasEq := false
				for _, c := range cs {
					if advMap(c)["sense"] == "eq" {
						hasEq = true
					}
				}
				if hasEq {
					for j := 0; j < n; j++ {
						for k := j + 1; k < n; k++ {
							for _, sj := range []float64{-1, 1} {
								for _, sk := range []float64{-1, 1} {
									a := append([]float64{}, t...)
									a[j] = math.Max(0, math.Min(1, a[j]+sj*h))
									a[k] = math.Max(0, math.Min(1, a[k]+sk*h))
									p := assess(a)
									if p.score-rho*p.viol > rr.score-rho*rr.viol+1e-14 {
										next = a
										rr = p
									}
								}
							}
						}
					}
				}
				if next == nil {
					h *= .5
				} else {
					a := make([]float64, n)
					for j := range a {
						a[j] = math.Max(0, math.Min(1, 2*next[j]-t[j]))
					}
					p := assess(a)
					if p.score-rho*p.viol > rr.score-rho*rr.viol+1e-14 {
						next = a
						rr = p
					}
					t = next
					r = rr
				}
			}
		}
	}
	return advMerge(advMetrics(baseline.score, best.score), Row{"decision": best.x, "objectives": best.raw, "baseline_objectives": br, "max_scaled_violation": best.viol, "evaluations": evals, "status": "feasible_heuristic", "scope": "bounded continuous NLP; no global or local optimality certificate; MOEI relative to best found"})
}
func advDom(a, b []float64, s []string) bool {
	strict := false
	for i, k := range s {
		d := a[i] - b[i]
		if k == "min" {
			d = -d
		}
		if d < 0 {
			return false
		}
		if d > 0 {
			strict = true
		}
	}
	return strict
}
func advPareto(m Row) Row {
	s := advNames(m["senses"])
	a := advArr(m["candidates"])
	require(len(s) >= 2 && len(s) <= 16 && len(a) >= 1 && len(a) <= 5000, "Pareto limits")
	for _, k := range s {
		require(k == "min" || k == "max", "objective sense")
	}
	v := [][]float64{}
	for _, r := range a {
		v = append(v, advVec(advMap(r)["values"], len(s)))
	}
	front := []any{}
	for i, r := range a {
		dom := false
		for j := range a {
			if i != j && advDom(v[j], v[i], s) {
				dom = true
				break
			}
		}
		if !dom {
			front = append(front, r)
		}
	}
	return Row{"front": front, "front_count": len(front), "candidate_count": len(a), "status": "complete_finite_front", "scope": "all nondominated supplied candidates (ties retained); assumes candidate feasibility and completeness"}
}
func advParetoLP(m Row) Row {
	objs := advArr(m["objectives"])
	senses := advNames(m["senses"])
	require(len(objs) == 2 && len(senses) == 2, "two linear objectives")
	n := len(advArr(objs[0]))
	rows := advArr(m["A"])
	require(n >= 1 && n <= 100 && len(rows) >= 1 && len(rows) <= 200, "LP dimensions")
	A := [][]float64{}
	for _, r := range rows {
		A = append(A, advVec(r, n))
	}
	b := advVec(m["b"], len(A))
	C := [][]float64{advVec(objs[0], n), advVec(objs[1], n)}
	O := [][]float64{append([]float64{}, C[0]...), append([]float64{}, C[1]...)}
	for i, s := range senses {
		require(s == "max" || s == "min", "sense")
		if s == "min" {
			for j := range C[i] {
				C[i][j] *= -1
			}
		}
	}
	type pt struct{ x, z, val []float64 }
	calls := 0
	solve := func(c []float64, A [][]float64, b []float64) pt {
		calls++
		require(calls <= 1000, "front resolution limit")
		r := advLP(A, b, c)
		return pt{r.X, []float64{dot(C[0], r.X), dot(C[1], r.X)}, []float64{dot(O[0], r.X), dot(O[1], r.X)}}
	}
	end := func(j int) pt {
		r := solve(C[j], A, b)
		a := append([][]float64{}, A...)
		v := append([]float64{}, C[j]...)
		for k := range v {
			v[k] *= -1
		}
		return solve(C[1-j], append(a, v), append(append([]float64{}, b...), -r.z[j]))
	}
	l, r := end(1), end(0)
	front := []pt{l}
	var rec func(pt, pt, int)
	rec = func(a, b pt, d int) {
		require(d < 100, "front recursion limit")
		dx, dy := b.z[0]-a.z[0], a.z[1]-b.z[1]
		t := 1e-8
		for _, z := range append(append([]float64{}, a.z...), b.z...) {
			t = math.Max(t, 1e-8*math.Abs(z))
		}
		require(dx >= -t && dy >= -t, "inconsistent front")
		if dx <= t || dy <= t {
			if math.Hypot(dx, dy) > t {
				front = append(front, b)
			}
			return
		}
		w := []float64{dy, dx}
		c := make([]float64, n)
		for j := range c {
			c[j] = w[0]*C[0][j] + w[1]*C[1][j]
		}
		p := solve(c, A, advVec(m["b"], len(A)))
		gap := dot(w, p.z) - dot(w, a.z)
		if gap <= t*(dx+dy) {
			front = append(front, b)
			return
		}
		require(p.z[0] > a.z[0]+t && p.z[0] < b.z[0]-t, "numerical front ambiguity")
		rec(a, p, d+1)
		rec(p, b, d+1)
	}
	rec(l, r, 0)
	out := []Row{}
	for _, p := range front {
		out = append(out, Row{"decision": p.x, "values": p.val})
	}
	return Row{"front": out, "front_count": len(out), "segments": len(out) - 1, "LP_calls": calls, "status": "numerical_linear_front", "scope": "bounded continuous biobjective LP: adjacent supported vertices connected by efficient segments; numerical tolerance, not exact certificate"}
}
func advDP(m Row) Row {
	stages := advArr(m["stages"])
	terminal := advMap(m["terminal"])
	risk := advString(m["risk"], "expected")
	discount := advDefault(m["discount"], 1)
	require(len(stages) >= 1 && len(stages) <= 100 && len(terminal) > 0 && (risk == "expected" || risk == "worst") && discount >= 0 && discount <= 1, "DP specification")
	v, q := map[string]float64{}, map[string]float64{}
	for s, z := range terminal {
		v[s] = advNum(z)
		q[s] = v[s]
	}
	policy, gaps := make([]Row, len(stages)), make([]Row, len(stages))
	states := 0
	for t := len(stages) - 1; t >= 0; t-- {
		nv, nq := map[string]float64{}, map[string]float64{}
		p, g := Row{}, Row{}
		for s, no := range advMap(stages[t]) {
			states++
			node := advMap(no)
			actions := advArr(node["actions"])
			require(states <= 10000 && len(actions) >= 1 && len(actions) <= 1000, "DP state/action limit")
			best, baseline := math.Inf(-1), math.NaN()
			chosen := ""
			ids := map[string]bool{}
			for _, a0 := range actions {
				a := advMap(a0)
				id := advStr(a["id"])
				require(!ids[id], "duplicate action")
				ids[id] = true
				next := advArr(a["next"])
				require(len(next) > 0, "empty transitions")
				prob, ev, bv, wv, wq := 0., 0., 0., math.Inf(1), math.Inf(1)
				seen := map[string]bool{}
				positive := 0
				for _, e0 := range next {
					e := advMap(e0)
					z, s2 := advNum(e["p"]), advStr(e["state"])
					vv, ok := v[s2]
					require(z >= 0 && ok && !seen[s2], "invalid successor or probability")
					seen[s2] = true
					prob += z
					if z > 0 {
						positive++
						ev += z * vv
						bv += z * q[s2]
						wv = math.Min(wv, vv)
						wq = math.Min(wq, q[s2])
					}
				}
				require(math.Abs(prob-1) <= 1e-10, "probabilities must sum to 1")
				if m["mode"] == "dynamic" {
					require(positive == 1, "dynamic mode requires deterministic transitions")
				}
				r := advNum(a["reward"])
				if risk == "worst" {
					ev = wv
					bv = wq
				}
				val, bval := r+discount*ev, r+discount*bv
				if val > best {
					best = val
					chosen = id
				}
				if id == node["baseline"] {
					baseline = bval
				}
			}
			require(finite(baseline), "baseline action required")
			nv[s] = best
			nq[s] = baseline
			p[s] = chosen
			g[s] = best - baseline
		}
		v, q = nv, nq
		policy[t] = p
		gaps[t] = g
	}
	initial := advStr(m["initial"])
	vv, ok := v[initial]
	require(ok, "initial state missing")
	return advMerge(advMetrics(q[initial], vv), Row{"policy": policy, "state_gaps": gaps, "states": states, "status": "optimal_finite_DP", "scope": "finite horizon, observed state, " + risk + " nested recursion; model probabilities and rewards assumed"})
}
func advFuzzy(m Row) Row {
	n := len(advArr(m["variables"]))
	goals, cs := advArr(m["goals"]), advArr(m["constraints"])
	require(n >= 1 && n <= 100 && len(goals) >= 1 && len(goals) <= 16 && len(cs) <= 200, "fuzzy limits")
	alpha := advDefault(m["alpha"], .5)
	side := advString(m["alpha_side"], "pessimistic")
	require(alpha >= 0 && alpha <= 1 && (side == "pessimistic" || side == "optimistic"), "invalid alpha")
	A := [][]float64{}
	b := []float64{}
	for _, r0 := range cs {
		r := advMap(r0)
		var rhs float64
		if t, ok := r["rhs"].([]any); ok {
			v := advVec(t, 3)
			require(v[0] <= v[1] && v[1] <= v[2], "triangular RHS ordering")
			rhs = v[0] + alpha*(v[1]-v[0])
			if side == "optimistic" {
				rhs = v[2] - alpha*(v[2]-v[1])
			}
		} else {
			rhs = advNum(r["rhs"])
		}
		A = append(A, append(advVec(r["coef"], n), 0))
		b = append(b, rhs)
	}
	for _, g0 := range goals {
		g := advMap(g0)
		a := advVec(g["coef"], n)
		bad, good := advNum(g["bad"]), advNum(g["good"])
		sense := advStr(g["sense"])
		sg := 1.
		if sense == "min" {
			sg = -1
		}
		require((sense == "min" || sense == "max") && sg*(good-bad) > 0, "fuzzy aspiration ordering")
		for j := range a {
			a[j] *= -sg
		}
		A = append(A, append(a, sg*(good-bad)))
		b = append(b, -sg*bad)
	}
	c := make([]float64, n+1)
	c[n] = 1
	A = append(A, append([]float64{}, c...))
	b = append(b, 1)
	s := advLP(A, b, c)
	x := s.X[:n]
	base := advVec(m["baseline"], n)
	for _, v := range base {
		require(v >= 0, "negative baseline")
	}
	for i, r0 := range cs {
		require(dot(advVec(advMap(r0)["coef"], n), base) <= b[i]+1e-8, "fuzzy baseline violates alpha-cut constraints")
	}
	members := func(x []float64) []float64 {
		a := []float64{}
		for _, g0 := range goals {
			g := advMap(g0)
			bad, good := advNum(g["bad"]), advNum(g["good"])
			a = append(a, math.Max(0, math.Min(1, (dot(advVec(g["coef"], n), x)-bad)/(good-bad))))
		}
		return a
	}
	for _, g0 := range goals {
		g := advMap(g0)
		bad, good := advNum(g["bad"]), advNum(g["good"])
		require((dot(advVec(g["coef"], n), base)-bad)/(good-bad) >= -1e-8, "fuzzy baseline below bad aspiration")
	}
	q := min(members(base))
	return advMerge(advMetrics(q, s.Value), Row{"decision": x, "lambda": s.Value, "memberships": members(x), "alpha": alpha, "alpha_side": side, "LP": Row{"A": A, "b": b, "c": c}, "status": "numerical_fuzzy_LP", "scope": "max-min satisfaction with triangular RHS alpha-cut and linear aspirations; requires all goals at least at bad threshold for lambda=0"})
}
func advSimRun(l, mu float64, servers, jobs, warm int, seed uint32) (float64, float64) {
	next := make([]float64, servers)
	arrival, wait, system := 0., 0., 0.
	rnd := func() float64 { seed = seed*1664525 + 1013904223; return (float64(seed) + .5) / 4294967296 }
	for j := 0; j < jobs+warm; j++ {
		arrival += -math.Log(rnd()) / l
		service := -math.Log(rnd()) / mu
		k := 0
		for i := 1; i < servers; i++ {
			if next[i] < next[k] {
				k = i
			}
		}
		start := math.Max(arrival, next[k])
		next[k] = start + service
		if j >= warm {
			wait += start - arrival
			system += next[k] - arrival
		}
	}
	return wait / float64(jobs), system / float64(jobs)
}
func advRep(m Row, records []any) Row {
	objs := advArr(m["objectives"])
	require(len(objs) >= 1 && len(objs) <= 16 && len(records) >= 2 && len(records) <= 200000, "simulation records limit")
	type rec struct {
		z []float64
		u float64
	}
	type design struct{ train, validation map[string]rec }
	ds := map[string]design{}
	for _, r0 := range records {
		r := advMap(r0)
		id, sp, k := advStr(r["id"]), advStr(r["split"]), advStr(r["rep"])
		require(id != "" && k != "" && (sp == "train" || sp == "validation"), "replication metadata")
		z := advVec(r["values"], len(objs))
		u := advUtility(z, objs)
		d, ok := ds[id]
		if !ok {
			d = design{map[string]rec{}, map[string]rec{}}
			ds[id] = d
		}
		mp := d.train
		if sp == "validation" {
			mp = d.validation
		}
		_, ok = mp[k]
		require(!ok, "duplicate replication")
		mp[k] = rec{z, u}
	}
	baseline := advStr(m["baseline"])
	base, ok := ds[baseline]
	require(ok, "missing baseline")
	tr, va := []string{}, []string{}
	for k := range base.train {
		tr = append(tr, k)
		_, ok := base.validation[k]
		require(!ok, "overlapping replication IDs")
	}
	for k := range base.validation {
		va = append(va, k)
	}
	sort.Strings(tr)
	sort.Strings(va)
	require(len(tr) >= 2 && len(va) >= 2, "replication count")
	summary := []Row{}
	mean := func(a []float64) float64 { return sum(a) / float64(len(a)) }
	for id, d := range ds {
		require(len(d.train) == len(tr) && len(d.validation) == len(va), "balanced paired replications required")
		a, b := []float64{}, []float64{}
		z := make([]float64, len(objs))
		for _, k := range tr {
			r, ok := d.train[k]
			require(ok, "missing training replication")
			a = append(a, r.u)
		}
		for _, k := range va {
			r, ok := d.validation[k]
			require(ok, "missing validation replication")
			b = append(b, r.u)
			for j, w := range r.z {
				z[j] += w
			}
		}
		for j := range z {
			z[j] /= float64(len(va))
		}
		summary = append(summary, Row{"id": id, "train_utility": mean(a), "validation_utility": mean(b), "validation_objectives": z})
	}
	sort.Slice(summary, func(i, j int) bool {
		a, b := summary[i]["train_utility"].(float64), summary[j]["train_utility"].(float64)
		if a == b {
			return summary[i]["id"].(string) < summary[j]["id"].(string)
		}
		return a > b
	})
	winner := summary[0]["id"].(string)
	d := ds[winner]
	diff := []float64{}
	for _, k := range va {
		diff = append(diff, d.validation[k].u-base.validation[k].u)
	}
	gain := mean(diff)
	ss := 0.
	for _, x := range diff {
		ss += (x - gain) * (x - gain)
	}
	se := math.Sqrt(ss / float64(len(diff)-1) / float64(len(diff)))
	tg := 0.
	for _, k := range tr {
		tg += d.train[k].u - base.train[k].u
	}
	tg /= float64(len(tr))
	return Row{"selected": winner, "baseline": baseline, "training_gain": tg, "validation_gain": gain, "validation_SE": se, "validation_normal_CI95": []float64{gain - 1.96*se, gain + 1.96*se}, "train_replications": len(tr), "validation_replications": len(va), "summary": summary, "status": "selected_on_training_replications", "scope": "finite simulation alternatives; holdout estimate, approximate normal paired interval; anchors are utility references, not hard constraints"}
}
func advSimulation(m Row) Row {
	l, mu := advNum(m["arrival_rate"]), advNum(m["service_rate"])
	jobs, warm, nr := advInt(advDefault(m["jobs"], 2000), 100, 20000), advInt(advDefault(m["warmup"], 500), 0, 10000), advInt(advDefault(m["replications"], 20), 2, 100)
	ss := advArr(m["servers"])
	require(l > 0 && mu > 0 && len(ss) >= 1 && len(ss) <= 20 && len(ss)*nr*2*(jobs+warm) <= 20000000, "simulation limit")
	records := []any{}
	seen := map[int]bool{}
	for _, s := range ss {
		c := advInt(s, 1, 100)
		require(l < float64(c)*mu && !seen[c], "unstable/duplicate queue candidate")
		seen[c] = true
		for _, split := range []string{"train", "validation"} {
			for j := 0; j < nr; j++ {
				seed := 1000 + j*7919
				if split == "validation" {
					seed = 100000 + j*7919
				}
				r, _ := advSimRun(l, mu, c, jobs, warm, uint32(seed))
				records = append(records, Row{"id": strconv.Itoa(c), "split": split, "rep": strconv.Itoa(seed), "values": []any{r, float64(c)}})
			}
		}
	}
	return advMerge(advRep(m, records), Row{"simulation": "FCFS M/M/c discrete-event, common random numbers", "jobs": jobs, "warmup": warm, "records": records})
}
func advRat(v any) *big.Rat {
	s := fmt.Sprint(v)
	if x, ok := v.(float64); ok {
		s = strconv.FormatFloat(x, 'g', -1, 64)
	}
	require(len(s) <= 100, "rational length")
	if i := strings.IndexAny(s, "eE"); i >= 0 {
		e, err := strconv.Atoi(s[i+1:])
		require(err == nil && e >= -300 && e <= 300, "exponent limit")
	}
	r, ok := new(big.Rat).SetString(s)
	require(ok, "invalid rational")
	return r
}
func advCertificate(m Row) Row {
	n, h := len(advArr(m["c"])), len(advArr(m["A"]))
	require(n >= 1 && n <= 100 && h >= 1 && h <= 200, "certificate dimensions")
	vec := func(x any, n int) []*big.Rat {
		a := advArr(x)
		require(len(a) == n, "certificate dimension")
		r := []*big.Rat{}
		for _, v := range a {
			r = append(r, advRat(v))
		}
		return r
	}
	A := [][]*big.Rat{}
	for _, r := range advArr(m["A"]) {
		A = append(A, vec(r, n))
	}
	b, c, x, y := vec(m["b"], h), vec(m["c"], n), vec(m["x"], n), vec(m["y"], h)
	rdot := func(a, b []*big.Rat) *big.Rat {
		r := new(big.Rat)
		for i, v := range a {
			r.Add(r, new(big.Rat).Mul(v, b[i]))
		}
		return r
	}
	pr, du := true, true
	for _, v := range x {
		pr = pr && v.Sign() >= 0
	}
	for _, v := range y {
		du = du && v.Sign() >= 0
	}
	for i, r := range A {
		pr = pr && rdot(r, x).Cmp(b[i]) <= 0
	}
	for j := 0; j < n; j++ {
		a := []*big.Rat{}
		for i := 0; i < h; i++ {
			a = append(a, A[i][j])
		}
		du = du && rdot(a, y).Cmp(c[j]) >= 0
	}
	p, d := rdot(c, x), rdot(b, y)
	cert := pr && du && p.Cmp(d) == 0
	status := "certificate_rejected"
	if cert {
		status = "exact_rational_optimality"
	}
	fmtRat := func(r *big.Rat) string { return r.Num().String() + "/" + r.Denom().String() }
	return Row{"primal_feasible": pr, "dual_feasible": du, "primal_value": fmtRat(p), "dual_value": fmtRat(d), "exact_gap": fmtRat(new(big.Rat).Sub(d, p)), "certified": cert, "status": status, "scope": "independent arithmetic check of supplied LP witnesses; does not certify MILP or NLP"}
}
func advMode(s string) bool {
	switch s {
	case "nlp", "pareto", "pareto_lp", "stochastic", "dynamic", "fuzzy", "simulation", "arena", "certificate":
		return true
	}
	return false
}
func solveAdvanced(m Row) Row {
	mode := advStr(m["mode"])
	var r Row
	switch mode {
	case "nlp":
		r = advNLP(m)
	case "pareto":
		r = advPareto(m)
	case "pareto_lp":
		r = advParetoLP(m)
	case "stochastic", "dynamic":
		r = advDP(m)
	case "fuzzy":
		r = advFuzzy(m)
	case "simulation":
		r = advSimulation(m)
	case "arena":
		r = advRep(m, advArr(m["records"]))
	case "certificate":
		r = advCertificate(m)
	default:
		panic("unknown advanced mode")
	}
	r["mode"] = mode
	return r
}
