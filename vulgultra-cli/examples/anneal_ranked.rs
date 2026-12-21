//! Ranked root anneal: the prototype for decision 0.2 (choosing among equally
//! short forms). Evidence and variants: docs/eval/root_selection.md.
//!
//! Input is `scripts/rank_features.py` output: for each meaning, one option per
//! distinct shortest legal form, with every lect that attests it. The energy has
//! ranked tiers: one unit of a tier outweighs any amount of every tier below it.
//!
//!   hom      homophones: each pair of roots with the same form, and each root
//!            equal to an article or copula form of the spec. Same part of
//!            speech, or a small word, costs double.
//!   support  lects with a form within one sound of the pick (more is better).
//!   phones   number of sounds (fewer is better).
//!   inv      the sound inventory of the roots: max (today's rule), min,
//!            spelled (fewest sounds with no letter), average (each sound's
//!            share of the roots as close as possible to its share in the
//!            average daughter, from the input's `norm`), or off.
//!   bigrams  sound-pair variety: the number of different pairs of
//!            neighbouring sounds in the roots, word edges included (#s, ol,
//!            l#), more is better. With the sounds fixed to the daughters'
//!            common ones, the variety of their combinations is what keeps
//!            short words apart: density.
//!   last     alphabetical order of the form: a fixed last resort, not chance.
//!
//! Pins from the input are hard. Not wired into the pipeline: lib.rs and
//! main.rs are unchanged until the gate.
//!
//!   cargo run --release --example anneal_ranked -- \
//!     -i ../data/candidates_ranked.json -o ../data/lexicon_ranked.json

use clap::Parser;
use rand::rngs::StdRng;
use rand::{Rng, SeedableRng};
use serde::Deserialize;
use serde_json::{json, Map, Value};
use std::collections::{BTreeMap, HashMap};
use std::fs;
use vulgultra_cli::{
    compute_energy, enumerate_endings, format_output, CandidateDB, CandidateData,
    EndingCatalog, Genome,
};

// ── Input ───────────────────────────────────────────────────────────────

#[derive(Deserialize, Clone)]
struct SourceJson {
    lang: String,
    word: String,
    #[serde(default)]
    ipa: String,
    #[serde(default)]
    evidence: String,
    #[serde(default)]
    relation: String,
}

#[derive(Deserialize, Clone)]
struct OptJson {
    phonemes: Vec<String>,
    orthography: String,
    #[serde(default)]
    ipa: String,
    syllables: u32,
    /// The words the endings build on the root, in syllables (rank_features
    /// --measure word). Where present, it is what "shortest" counts.
    #[serde(default)]
    word_syllables: Option<u32>,
    violations: u32,
    sources: Vec<SourceJson>,
    support: i64,
    #[serde(default)]
    support_lects: Vec<String>,
    #[serde(default)]
    unspelled: Vec<String>,
    /// consonants, vowels, diphthongs, triphthongs: what the average mode counts
    #[serde(default)]
    units: Vec<String>,
}

fn one() -> i64 {
    1
}

#[derive(Deserialize, Clone)]
struct ConceptJson {
    #[serde(default)]
    pos: String,
    #[serde(default = "one")]
    weight: i64,
    /// How much longer than the shortest an option may be and stay
    /// (rank_features --measure word: its tolerance, in whole syllables).
    #[serde(default)]
    slack: u32,
    options: Vec<OptJson>,
}

#[derive(Deserialize, Clone)]
struct ReservedJson {
    phonemes: Vec<String>,
    #[serde(default)]
    form: String,
    #[serde(default)]
    what: String,
    /// The grid meaning this small word stands for (def_art, copula): never its homophone.
    #[serde(default)]
    meaning: String,
}

#[derive(Deserialize)]
struct InputJson {
    #[serde(default)]
    reserved: Vec<ReservedJson>,
    #[serde(default)]
    pins: HashMap<String, String>,
    concepts: HashMap<String, ConceptJson>,
    ending_catalog: EndingCatalog,
    #[serde(default)]
    norm: NormJson,
}

#[derive(Deserialize, Default)]
struct NormJson {
    /// each sound's share of the average daughter's sounds, in thousandths
    #[serde(default)]
    targets_per_mille: HashMap<String, i64>,
}

// ── Tiers ───────────────────────────────────────────────────────────────

const N_TIERS: usize = 6;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Tier {
    Hom = 0,
    Support = 1,
    Phones = 2,
    Inv = 3,
    Last = 4,
    Bigrams = 5,
}

impl Tier {
    fn parse(s: &str) -> Result<Tier, String> {
        match s.trim() {
            "hom" => Ok(Tier::Hom),
            "support" => Ok(Tier::Support),
            "phones" => Ok(Tier::Phones),
            "inv" => Ok(Tier::Inv),
            "last" => Ok(Tier::Last),
            "bigrams" => Ok(Tier::Bigrams),
            other => Err(format!("unknown tier {other:?} (hom, support, phones, inv, bigrams, last)")),
        }
    }
    fn name(self) -> &'static str {
        ["hom", "support", "phones", "inv", "last", "bigrams"][self as usize]
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum InvMode {
    Max,
    Min,
    Spelled,
    Average,
    Off,
}

impl InvMode {
    fn parse(s: &str) -> Result<InvMode, String> {
        match s {
            "max" => Ok(InvMode::Max),
            "min" => Ok(InvMode::Min),
            "spelled" => Ok(InvMode::Spelled),
            "average" => Ok(InvMode::Average),
            "off" => Ok(InvMode::Off),
            other => Err(format!("unknown inventory mode {other:?} (max, min, spelled, average, off)")),
        }
    }
    fn name(self) -> &'static str {
        match self {
            InvMode::Max => "max",
            InvMode::Min => "min",
            InvMode::Spelled => "spelled",
            InvMode::Average => "average",
            InvMode::Off => "off",
        }
    }
}

type Tiers = [i64; N_TIERS];

// ── Problem ─────────────────────────────────────────────────────────────

struct Opt {
    form: usize,
    segs: Vec<usize>,
    /// (unit, occurrences) for the average mode; units are segments unless
    /// the input groups them (a diphthong counts once)
    toks: Vec<(usize, i64)>,
    n_units: i64,
    support: i64,
    phones: i64,
    last: i64,
    /// spec small words with this form, other than the meaning's own
    reserved: i64,
    /// its distinct pairs of neighbouring sounds, word edges included
    bigrams: Vec<usize>,
}

struct Problem {
    ids: Vec<String>,
    pos: Vec<String>,
    weight: Vec<i64>,
    opts: Vec<Vec<Opt>>,
    allowed: Vec<Vec<usize>>,
    movable: Vec<usize>,
    max_support: Vec<i64>,
    unspelled_seg: Vec<bool>,
    /// per segment: target share in thousandths (average mode)
    target: Vec<i64>,
    n_forms: usize,
    n_segs_reachable: i64,
    n_bigrams: usize,
    n_bigrams_reachable: i64,
    order: Vec<Tier>,
    inv: InvMode,
    /// indexed by Tier as usize; 0 for a tier not in `order`
    weights: [i128; N_TIERS],
    bounds: [i64; N_TIERS],
    form_names: Vec<String>,
}

impl Problem {
    #[inline]
    fn pair(&self, a: usize, b: usize) -> i64 {
        let same = !self.pos[a].is_empty() && self.pos[a] == self.pos[b];
        self.weight[a] * self.weight[b] * if same { 2 } else { 1 }
    }

    #[inline]
    fn reserved_cost(&self, c: usize, j: usize) -> i64 {
        self.opts[c][j].reserved * 2 * self.weight[c]
    }

    fn scalar(&self, t: &Tiers) -> i128 {
        (0..N_TIERS).map(|k| self.weights[k] * t[k] as i128).sum()
    }
}

struct Built {
    problem: Problem,
    raw: Vec<ConceptJson>,
    reserved: Vec<ReservedJson>,
}

fn build(input: &InputJson, order: Vec<Tier>, inv: InvMode) -> Result<Built, String> {
    let mut ids: Vec<String> = input.concepts.keys().cloned().collect();
    ids.sort();
    let mut forms: HashMap<Vec<String>, usize> = HashMap::new();
    let mut form_names: Vec<String> = Vec::new();
    let mut segs: HashMap<String, usize> = HashMap::new();
    let mut unspelled_seg: Vec<bool> = Vec::new();
    let mut bigram_ids: HashMap<(String, String), usize> = HashMap::new();
    let mut intern_form = |p: &Vec<String>, name: &str, names: &mut Vec<String>| -> usize {
        let n = forms.len();
        *forms.entry(p.clone()).or_insert_with(|| {
            names.push(name.to_string());
            n
        })
    };

    let mut opts = Vec::new();
    let mut allowed = Vec::new();
    let mut raw = Vec::new();
    for cid in &ids {
        let c = &input.concepts[cid];
        if c.options.is_empty() {
            return Err(format!("{cid} has no options"));
        }
        let length = |o: &OptJson| o.word_syllables.unwrap_or(o.syllables);
        let best = c.options.iter().map(|o| (o.violations, length(o))).min().unwrap();
        let mut row = Vec::new();
        for (j, o) in c.options.iter().enumerate() {
            let form = intern_form(&o.phonemes, &o.orthography, &mut form_names);
            let mut ids_seg: Vec<usize> = Vec::new();
            let mut toks: Vec<(usize, i64)> = Vec::new();
            for p in &o.phonemes {
                let n = segs.len();
                let id = *segs.entry(p.clone()).or_insert(n);
                if id == unspelled_seg.len() {
                    unspelled_seg.push(o.unspelled.contains(p));
                }
                if !ids_seg.contains(&id) {
                    ids_seg.push(id);
                }
            }
            let tok_src = if o.units.is_empty() { &o.phonemes } else { &o.units };
            for u in tok_src {
                let n = segs.len();
                let id = *segs.entry(u.clone()).or_insert(n);
                if id == unspelled_seg.len() {
                    unspelled_seg.push(false);
                }
                match toks.iter_mut().find(|(s, _)| *s == id) {
                    Some(t) => t.1 += 1,
                    None => toks.push((id, 1)),
                }
            }
            let mut bigrams: Vec<usize> = Vec::new();
            for b in bigrams_of(&o.phonemes) {
                let n = bigram_ids.len();
                let id = *bigram_ids.entry(b).or_insert(n);
                if !bigrams.contains(&id) {
                    bigrams.push(id);
                }
            }
            row.push(Opt {
                form,
                segs: ids_seg,
                toks,
                n_units: tok_src.len() as i64,
                support: o.support,
                phones: o.phonemes.len() as i64,
                last: j as i64, // options arrive sorted by orthography
                reserved: input
                    .reserved
                    .iter()
                    .filter(|r| r.phonemes == o.phonemes && &r.meaning != cid)
                    .count() as i64,
                bigrams,
            });
        }
        let mut ok: Vec<usize> = (0..c.options.len())
            .filter(|&j| c.options[j].violations == best.0 && length(&c.options[j]) <= best.1 + c.slack)
            .collect();
        if let Some(pin) = input.pins.get(cid) {
            ok.retain(|&j| &c.options[j].orthography == pin);
            if ok.is_empty() {
                return Err(format!("pin {cid}={pin} is not one of its shortest forms"));
            }
        }
        opts.push(row);
        allowed.push(ok);
        raw.push(c.clone());
    }
    let n = ids.len();
    let pos: Vec<String> = ids.iter().map(|c| input.concepts[c].pos.clone()).collect();
    let weight: Vec<i64> = ids.iter().map(|c| input.concepts[c].weight.max(1)).collect();
    let movable: Vec<usize> = (0..n).filter(|&c| allowed[c].len() > 1).collect();
    let max_support: Vec<i64> = (0..n)
        .map(|c| allowed[c].iter().map(|&j| opts[c][j].support).max().unwrap())
        .collect();
    let mut reachable = vec![false; segs.len()];
    for c in 0..n {
        for &j in &allowed[c] {
            for &s in &opts[c][j].segs {
                reachable[s] = true;
            }
        }
    }
    let n_segs_reachable = reachable.iter().filter(|&&x| x).count() as i64;
    let mut reachable_bigrams = vec![false; bigram_ids.len()];
    for c in 0..n {
        for &j in &allowed[c] {
            for &b in &opts[c][j].bigrams {
                reachable_bigrams[b] = true;
            }
        }
    }
    let n_bigrams_reachable = reachable_bigrams.iter().filter(|&&x| x).count() as i64;
    // Target sounds no option has still count (their share is then missed).
    for snd in input.norm.targets_per_mille.keys() {
        if !segs.contains_key(snd) {
            let id = segs.len();
            segs.insert(snd.clone(), id);
            unspelled_seg.push(false);
        }
    }
    let mut target = vec![0i64; segs.len()];
    for (snd, &q) in &input.norm.targets_per_mille {
        target[segs[snd]] = q;
    }
    if inv == InvMode::Average && input.norm.targets_per_mille.is_empty() {
        return Err("inventory average needs the input's norm (rank_features.py --norms)".into());
    }

    let mut p = Problem {
        ids,
        pos,
        weight,
        opts,
        allowed,
        movable,
        max_support,
        unspelled_seg,
        target,
        n_forms: forms.len(),
        n_segs_reachable,
        n_bigrams: bigram_ids.len(),
        n_bigrams_reachable,
        order,
        inv,
        weights: [0; N_TIERS],
        bounds: [0; N_TIERS],
        form_names,
    };
    p.bounds = bounds(&p);
    p.weights = weights(&p.order, &p.bounds)?;
    Ok(Built { problem: p, raw, reserved: input.reserved.clone() })
}

/// Upper bound of each tier's raw value over every assignment.
fn bounds(p: &Problem) -> [i64; N_TIERS] {
    let n = p.ids.len();
    let mut b = [0i64; N_TIERS];
    let mut takers: Vec<Vec<usize>> = vec![Vec::new(); p.n_forms];
    for c in 0..n {
        let mut res = 0;
        for &j in &p.allowed[c] {
            let f = p.opts[c][j].form;
            if !takers[f].contains(&c) {
                takers[f].push(c);
            }
            res = res.max(p.reserved_cost(c, j));
        }
        b[Tier::Hom as usize] += res;
        b[Tier::Support as usize] += p.max_support[c]
            - p.allowed[c].iter().map(|&j| p.opts[c][j].support).min().unwrap();
        b[Tier::Phones as usize] += p.allowed[c].iter().map(|&j| p.opts[c][j].phones).max().unwrap();
        b[Tier::Last as usize] += p.allowed[c].iter().map(|&j| p.opts[c][j].last).max().unwrap();
    }
    for t in &takers {
        for i in 0..t.len() {
            for k in (i + 1)..t.len() {
                b[Tier::Hom as usize] += p.pair(t[i], t[k]);
            }
        }
    }
    b[Tier::Inv as usize] = match p.inv {
        // Σ|1000·n_s − q_s·N| ≤ 1000·N + N·Σq
        InvMode::Average => {
            let n_max = b[Tier::Phones as usize];
            n_max * (1000 + p.target.iter().sum::<i64>())
        }
        _ => p.n_segs_reachable,
    };
    b[Tier::Bigrams as usize] = p.n_bigrams_reachable;
    b
}

/// The pairs of neighbouring sounds of a form, with # for the word's edges.
fn bigrams_of(phonemes: &[String]) -> Vec<(String, String)> {
    let mut s: Vec<&str> = vec!["#"];
    s.extend(phonemes.iter().map(|p| p.as_str()));
    s.push("#");
    s.windows(2).map(|w| (w[0].to_string(), w[1].to_string())).collect()
}

/// The lowest tier weighs 1; each tier above weighs more than every
/// possible change of all tiers below it together.
fn weights(order: &[Tier], b: &[i64; N_TIERS]) -> Result<[i128; N_TIERS], String> {
    let mut w = [0i128; N_TIERS];
    let mut cur: i128 = 1;
    for &t in order.iter().rev() {
        w[t as usize] = cur;
        cur = cur
            .checked_mul(b[t as usize] as i128 + 1)
            .ok_or("tier weights overflow i128")?;
    }
    Ok(w)
}

// ── State with incremental tier totals ──────────────────────────────────

#[derive(Clone)]
struct State {
    sel: Vec<usize>,
    form_users: Vec<Vec<usize>>,
    seg_count: Vec<u32>,
    /// occurrences of each segment in the selected roots, and their total
    seg_tok: Vec<i64>,
    n_tok: i64,
    bigram_count: Vec<u32>,
    t: Tiers,
}

impl State {
    fn new(p: &Problem, sel: Vec<usize>) -> State {
        let mut st = State {
            sel: vec![usize::MAX; sel.len()],
            form_users: vec![Vec::new(); p.n_forms],
            seg_count: vec![0; p.unspelled_seg.len()],
            seg_tok: vec![0; p.unspelled_seg.len()],
            n_tok: 0,
            bigram_count: vec![0; p.n_bigrams],
            t: [0; N_TIERS],
        };
        if p.inv == InvMode::Max {
            st.t[Tier::Inv as usize] = p.n_segs_reachable;
        }
        // Counted as the reachable pairs not used, so that lower is better.
        st.t[Tier::Bigrams as usize] = p.n_bigrams_reachable;
        for (c, &j) in sel.iter().enumerate() {
            st.place(p, c, j);
        }
        st
    }

    fn place(&mut self, p: &Problem, c: usize, j: usize) {
        let o = &p.opts[c][j];
        let mut d = [0i64; N_TIERS];
        for &u in &self.form_users[o.form] {
            d[Tier::Hom as usize] += p.pair(c, u);
        }
        self.form_users[o.form].push(c);
        d[Tier::Hom as usize] += p.reserved_cost(c, j);
        d[Tier::Support as usize] += p.max_support[c] - o.support;
        d[Tier::Phones as usize] += o.phones;
        d[Tier::Last as usize] += o.last;
        for &s in &o.segs {
            if self.seg_count[s] == 0 {
                d[Tier::Inv as usize] += inv_gain(p, s);
            }
            self.seg_count[s] += 1;
        }
        for &b in &o.bigrams {
            if self.bigram_count[b] == 0 {
                d[Tier::Bigrams as usize] -= 1;
            }
            self.bigram_count[b] += 1;
        }
        if p.inv == InvMode::Average {
            let before = self.average_cost(p);
            for &(s, k) in &o.toks {
                self.seg_tok[s] += k;
            }
            self.n_tok += o.n_units;
            d[Tier::Inv as usize] += self.average_cost(p) - before;
        }
        self.sel[c] = j;
        for k in 0..N_TIERS {
            self.t[k] += d[k];
        }
    }

    fn unplace(&mut self, p: &Problem, c: usize) {
        let o = &p.opts[c][self.sel[c]];
        let mut d = [0i64; N_TIERS];
        let users = &mut self.form_users[o.form];
        let at = users.iter().position(|&u| u == c).expect("user listed");
        users.swap_remove(at);
        for &u in users.iter() {
            d[Tier::Hom as usize] -= p.pair(c, u);
        }
        d[Tier::Hom as usize] -= p.reserved_cost(c, self.sel[c]);
        d[Tier::Support as usize] -= p.max_support[c] - o.support;
        d[Tier::Phones as usize] -= o.phones;
        d[Tier::Last as usize] -= o.last;
        for &s in &o.segs {
            self.seg_count[s] -= 1;
            if self.seg_count[s] == 0 {
                d[Tier::Inv as usize] -= inv_gain(p, s);
            }
        }
        for &b in &o.bigrams {
            self.bigram_count[b] -= 1;
            if self.bigram_count[b] == 0 {
                d[Tier::Bigrams as usize] += 1;
            }
        }
        if p.inv == InvMode::Average {
            let before = self.average_cost(p);
            for &(s, k) in &o.toks {
                self.seg_tok[s] -= k;
            }
            self.n_tok -= o.n_units;
            d[Tier::Inv as usize] += self.average_cost(p) - before;
        }
        self.sel[c] = usize::MAX;
        for k in 0..N_TIERS {
            self.t[k] += d[k];
        }
    }

    /// Σ over sounds of |1000·(its occurrences) − target·(all occurrences)|:
    /// 1000·N times the distance between the roots' shares and the target's.
    fn average_cost(&self, p: &Problem) -> i64 {
        (0..self.seg_tok.len())
            .map(|s| (1000 * self.seg_tok[s] - p.target[s] * self.n_tok).abs())
            .sum()
    }

    /// Move concept `c` to option `j`; returns the change of every tier.
    fn set(&mut self, p: &Problem, c: usize, j: usize) -> Tiers {
        let before = self.t;
        if self.sel[c] != j {
            self.unplace(p, c);
            self.place(p, c, j);
        }
        let mut d = [0i64; N_TIERS];
        for k in 0..N_TIERS {
            d[k] = self.t[k] - before[k];
        }
        d
    }
}

/// Change of the inventory tier when segment `s` enters the root inventory.
#[inline]
fn inv_gain(p: &Problem, s: usize) -> i64 {
    match p.inv {
        InvMode::Max => -1,
        InvMode::Min => 1,
        InvMode::Spelled => i64::from(p.unspelled_seg[s]),
        InvMode::Average | InvMode::Off => 0,
    }
}

/// Every tier recounted from scratch (tests and a final check).
fn recount(p: &Problem, sel: &[usize]) -> Tiers {
    State::new(p, sel.to_vec()).t
}

// ── Annealing ───────────────────────────────────────────────────────────

struct RunResult {
    sel: Vec<usize>,
    t: Tiers,
    iterations: u64,
    accepted: u64,
    t0: f64,
}

fn propose(p: &Problem, st: &State, rng: &mut StdRng, compound: f64) -> Vec<(usize, usize)> {
    let c = p.movable[rng.gen_range(0..p.movable.len())];
    let pick_other = |c: usize, rng: &mut StdRng| -> usize {
        let a = &p.allowed[c];
        loop {
            let j = a[rng.gen_range(0..a.len())];
            if j != st.sel[c] {
                return j;
            }
        }
    };
    let j = pick_other(c, rng);
    let mut moves = vec![(c, j)];
    if rng.gen::<f64>() < compound {
        // Whoever holds the target form steps aside in the same move.
        let holders: Vec<usize> = st.form_users[p.opts[c][j].form]
            .iter()
            .copied()
            .filter(|&d| d != c && p.allowed[d].len() > 1)
            .collect();
        if !holders.is_empty() {
            let d = holders[rng.gen_range(0..holders.len())];
            moves.push((d, pick_other(d, rng)));
        }
    }
    moves
}

fn apply(p: &Problem, st: &mut State, moves: &[(usize, usize)]) -> (Tiers, Vec<(usize, usize)>) {
    let mut total = [0i64; N_TIERS];
    let mut undo = Vec::with_capacity(moves.len());
    for &(c, j) in moves {
        undo.push((c, st.sel[c]));
        let d = st.set(p, c, j);
        for k in 0..N_TIERS {
            total[k] += d[k];
        }
    }
    (total, undo)
}

fn revert(p: &Problem, st: &mut State, undo: &[(usize, usize)]) {
    for &(c, j) in undo.iter().rev() {
        st.set(p, c, j);
    }
}

/// Descend until no single move, and no move of one root together with
/// whoever holds its target form, lowers the energy.
fn quench(p: &Problem, st: &mut State) {
    loop {
        let mut improved = false;
        for &c in &p.movable {
            for &j in &p.allowed[c] {
                let old = st.sel[c];
                if j == old {
                    continue;
                }
                let d1 = p.scalar(&st.set(p, c, j));
                if d1 < 0 {
                    improved = true;
                    continue;
                }
                let holders: Vec<usize> = st.form_users[p.opts[c][j].form]
                    .iter()
                    .copied()
                    .filter(|&h| h != c && p.allowed[h].len() > 1)
                    .collect();
                let mut kept = false;
                'pair: for h in holders {
                    let h_old = st.sel[h];
                    for &k in &p.allowed[h] {
                        if k == h_old {
                            continue;
                        }
                        let d2 = p.scalar(&st.set(p, h, k));
                        if d1 + d2 < 0 {
                            kept = true;
                            break 'pair;
                        }
                        st.set(p, h, h_old);
                    }
                }
                if kept {
                    improved = true;
                } else {
                    st.set(p, c, old);
                }
            }
        }
        if !improved {
            return;
        }
    }
}

fn anneal(p: &Problem, seed: u64, iters: u64, compound: f64) -> RunResult {
    let mut rng = StdRng::seed_from_u64(seed);
    let sel: Vec<usize> = (0..p.ids.len())
        .map(|c| p.allowed[c][rng.gen_range(0..p.allowed[c].len())])
        .collect();
    let mut st = State::new(p, sel);
    if p.movable.is_empty() {
        return RunResult { sel: st.sel.clone(), t: st.t, iterations: 0, accepted: 0, t0: 0.0 };
    }

    // Start where about half of the uphill moves are accepted.
    let mut ups: Vec<f64> = Vec::new();
    for _ in 0..2000 {
        let moves = propose(p, &st, &mut rng, compound);
        let (d, undo) = apply(p, &mut st, &moves);
        let e = p.scalar(&d);
        if e > 0 {
            ups.push(e as f64);
        }
        revert(p, &mut st, &undo);
    }
    ups.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let t0 = if ups.is_empty() { 1.0 } else { ups[ups.len() / 2] / std::f64::consts::LN_2 };
    let t_end = 0.3_f64; // a one-unit loss in the lowest tier is then refused 96% of the time
    let alpha = (t_end / t0).powf(1.0 / iters.max(1) as f64);

    let mut temp = t0;
    let mut energy = p.scalar(&st.t);
    let mut best = st.sel.clone();
    let mut best_e = energy;
    let mut accepted = 0u64;
    for _ in 0..iters {
        let moves = propose(p, &st, &mut rng, compound);
        let (d, undo) = apply(p, &mut st, &moves);
        let de = p.scalar(&d);
        if de <= 0 || rng.gen::<f64>() < (-(de as f64) / temp).exp() {
            energy += de;
            accepted += 1;
            if energy < best_e {
                best_e = energy;
                best.clone_from(&st.sel);
            }
        } else {
            revert(p, &mut st, &undo);
        }
        temp *= alpha;
    }
    let mut st = State::new(p, best);
    quench(p, &mut st);
    RunResult { sel: st.sel.clone(), t: st.t, iterations: iters, accepted, t0 }
}

// ── Explanations ────────────────────────────────────────────────────────

struct Why {
    decided_by: String,
    runner_up: Option<usize>,
    delta: Tiers,
}

fn explain(p: &Problem, sel: &[usize], c: usize, pinned: bool) -> Why {
    if pinned {
        return Why { decided_by: "pin".into(), runner_up: None, delta: [0; N_TIERS] };
    }
    if p.allowed[c].len() < 2 {
        return Why { decided_by: "only shortest form".into(), runner_up: None, delta: [0; N_TIERS] };
    }
    let mut st = State::new(p, sel.to_vec());
    let mut best: Option<(i128, usize, Tiers)> = None;
    for &j in &p.allowed[c] {
        if j == sel[c] {
            continue;
        }
        let d = st.set(p, c, j);
        st.set(p, c, sel[c]);
        let e = p.scalar(&d);
        if best.as_ref().map(|b| e < b.0).unwrap_or(true) {
            best = Some((e, j, d));
        }
    }
    let (_, j, d) = best.unwrap();
    let decided = p
        .order
        .iter()
        .find(|t| d[**t as usize] != 0)
        .map(|t| t.name().to_string())
        .unwrap_or_else(|| "exact tie".into());
    Why { decided_by: decided, runner_up: Some(j), delta: d }
}

fn tiers_json(p: &Problem, t: &Tiers) -> Value {
    let mut m = Map::new();
    for tier in &p.order {
        m.insert(tier.name().into(), json!(t[*tier as usize]));
    }
    Value::Object(m)
}

// ── CLI ─────────────────────────────────────────────────────────────────

#[derive(Parser)]
#[command(about = "Ranked root anneal (decision 0.2 prototype)")]
struct Cli {
    #[arg(short, long, default_value = "../data/candidates_ranked.json")]
    input: String,
    #[arg(short, long, default_value = "../data/lexicon_ranked.json")]
    output: String,
    /// Tier order, best first. Leave a tier out to switch it off.
    #[arg(long, default_value = "hom,support,phones,inv,last")]
    order: String,
    /// Inventory tier: max (today's rule), min, spelled, average, off
    #[arg(long, default_value = "max")]
    inventory: String,
    /// Iterations per restart
    #[arg(short = 'n', long, default_value_t = 400_000)]
    iterations: u64,
    #[arg(long, default_value_t = 16)]
    restarts: u64,
    #[arg(short, long, default_value_t = 42)]
    seed: u64,
    /// Share of moves that also move whoever holds the target form
    #[arg(long, default_value_t = 0.25)]
    compound: f64,
}

fn main() {
    let cli = Cli::parse();
    let text = fs::read_to_string(&cli.input).unwrap_or_else(|e| die(&format!("{}: {e}", cli.input)));
    let input: InputJson = serde_json::from_str(&text).unwrap_or_else(|e| die(&format!("{}: {e}", cli.input)));
    let order: Vec<Tier> = cli
        .order
        .split(',')
        .filter(|s| !s.trim().is_empty())
        .map(Tier::parse)
        .collect::<Result<_, _>>()
        .unwrap_or_else(|e| die(&e));
    let inv = InvMode::parse(&cli.inventory).unwrap_or_else(|e| die(&e));
    let built = build(&input, order, inv).unwrap_or_else(|e| die(&e));
    let p = &built.problem;

    println!(
        "{} meanings, {} with a choice; order {}; inventory {}",
        p.ids.len(),
        p.movable.len(),
        cli.order,
        inv.name()
    );

    let runs: Vec<RunResult> = (0..cli.restarts)
        .map(|r| anneal(p, cli.seed + r, cli.iterations, cli.compound))
        .collect();
    let best_idx = (0..runs.len()).min_by_key(|&i| p.scalar(&runs[i].t)).unwrap();
    let best = &runs[best_idx];
    let best_e = p.scalar(&best.t);
    assert_eq!(recount(p, &best.sel), best.t, "incremental tiers drifted");
    let reached = runs.iter().filter(|r| p.scalar(&r.t) == best_e).count();
    let form_of = |sel: &[usize], c: usize| p.opts[c][sel[c]].form;
    let unstable: Vec<usize> = (0..p.ids.len())
        .filter(|&c| runs.iter().any(|r| form_of(&r.sel, c) != form_of(&best.sel, c)))
        .collect();
    let true_ties: Vec<usize> = (0..p.ids.len())
        .filter(|&c| {
            runs.iter()
                .filter(|r| p.scalar(&r.t) == best_e)
                .any(|r| form_of(&r.sel, c) != form_of(&best.sel, c))
        })
        .collect();
    println!(
        "best {} reached by {reached}/{} restarts; {} meanings differ between restarts, {} at equal energy",
        tiers_json(p, &best.t),
        runs.len(),
        unstable.len(),
        true_ties.len()
    );

    // Endings and the standard lexicon output, then the ranking record.
    let by_index: Vec<Vec<CandidateData>> = built
        .raw
        .iter()
        .zip(&p.ids)
        .map(|(c, cid)| {
            c.options
                .iter()
                .map(|o| CandidateData {
                    concept: cid.clone(),
                    source_lang: o.sources[0].lang.clone(),
                    source_word: o.sources[0].word.clone(),
                    ipa: if o.ipa.is_empty() { o.sources[0].ipa.clone() } else { o.ipa.clone() },
                    vulgultra_phonemes: o.phonemes.clone(),
                    orthography: o.orthography.clone(),
                    syllables: o.syllables,
                    violations: o.violations,
                    evidence: o.sources[0].evidence.clone(),
                    relation: o.sources[0].relation.clone(),
                    pos: c.pos.clone(),
                })
                .collect()
        })
        .collect();
    let db = CandidateDB { by_index };
    let (noun, verb, noun_theme, verb_lect) =
        enumerate_endings(&input.ending_catalog, &best.sel, &p.ids, &db).unwrap_or_else(|e| die(&e));
    let genome = Genome {
        selections: best.sel.clone(),
        concept_ids: p.ids.clone(),
        adj_endings: noun.clone(),
        noun_endings: vec![noun],
        verb_endings: vec![verb],
        noun_theme,
        verb_lect,
        vowels: input.ending_catalog.vowels.clone(),
    };
    let bd = compute_energy(&genome, &db);
    let iterations: u64 = runs.iter().map(|r| r.iterations).sum();
    let accepted: u64 = runs.iter().map(|r| r.accepted).sum();
    let out = format_output(&genome, &db, &bd, iterations, accepted, bd.total);
    let mut v = serde_json::to_value(&out).expect("serialize");

    let mut decided: BTreeMap<String, usize> = BTreeMap::new();
    for (c, cid) in p.ids.iter().enumerate() {
        let o = &built.raw[c].options[best.sel[c]];
        let why = explain(p, &best.sel, c, input.pins.contains_key(cid));
        *decided.entry(why.decided_by.clone()).or_insert(0) += 1;
        let root = v["roots"][cid].as_object_mut().expect("root");
        root.insert("sources".into(), json!(o.sources.iter().map(|s| json!({"lang": s.lang, "word": s.word})).collect::<Vec<_>>()));
        root.insert("support".into(), json!(o.support));
        root.insert("support_lects".into(), json!(o.support_lects));
        root.insert("unspelled".into(), json!(o.unspelled));
        root.insert(
            "selection".into(),
            json!({
                "choices": p.allowed[c].len(),
                "decided_by": why.decided_by,
                "runner_up": why.runner_up.map(|j| built.raw[c].options[j].orthography.clone()),
                "runner_up_delta": tiers_json(p, &why.delta),
                "stable_across_restarts": !unstable.contains(&c),
            }),
        );
    }

    let mut homophones = Vec::new();
    let st = State::new(p, best.sel.clone());
    for f in 0..p.n_forms {
        let users = &st.form_users[f];
        if users.len() < 2 && users.iter().all(|&c| p.opts[c][st.sel[c]].reserved == 0) {
            continue;
        }
        let mut names: Vec<&String> = users.iter().map(|&c| &p.ids[c]).collect();
        names.sort();
        let phon = &built.raw[users[0]].options[best.sel[users[0]]].phonemes;
        let small: Vec<String> = built
            .reserved
            .iter()
            .filter(|r| &r.phonemes == phon && !users.iter().any(|&c| p.ids[c] == r.meaning))
            .map(|r| format!("{} ({})", r.form, r.what))
            .collect();
        homophones.push(json!({"form": p.form_names[f], "meanings": names, "small_words": small}));
    }
    homophones.sort_by(|a, b| a["form"].as_str().cmp(&b["form"].as_str()));

    let mut weights = Map::new();
    for t in &p.order {
        weights.insert(t.name().into(), json!(p.weights[*t as usize].to_string()));
    }
    v.as_object_mut().unwrap().insert(
        "ranked_selection".into(),
        json!({
            "input": cli.input,
            "order": p.order.iter().map(|t| t.name()).collect::<Vec<_>>(),
            "inventory": inv.name(),
            "tiers": tiers_json(p, &best.t),
            "weights": weights,
            "decided_by": decided,
            "homophones": homophones,
            "restarts": {
                "n": runs.len(),
                "seeds": format!("{}..{}", cli.seed, cli.seed + cli.restarts - 1),
                "iterations_each": cli.iterations,
                "reached_best": reached,
                "unstable_meanings": unstable.iter().map(|&c| p.ids[c].clone()).collect::<Vec<_>>(),
                "equal_energy_differences": true_ties.iter().map(|&c| p.ids[c].clone()).collect::<Vec<_>>(),
                "t0": runs.iter().map(|r| r.t0).collect::<Vec<_>>(),
                "tiers": runs.iter().map(|r| tiers_json(p, &r.t)).collect::<Vec<_>>(),
            },
        }),
    );
    fs::write(&cli.output, serde_json::to_string_pretty(&v).unwrap()).unwrap_or_else(|e| die(&format!("{}: {e}", cli.output)));
    println!("decided by: {decided:?}");
    println!("homophone groups: {}", homophones.len());
    println!("wrote {}", cli.output);
}

fn die(msg: &str) -> ! {
    eprintln!("{msg}");
    std::process::exit(2);
}

// ── Tests ───────────────────────────────────────────────────────────────

#[cfg(test)]
mod tests {
    use super::*;

    fn opt(ortho: &str, phones: &[&str], support: i64, lang: &str) -> OptJson {
        OptJson {
            phonemes: phones.iter().map(|s| s.to_string()).collect(),
            orthography: ortho.into(),
            ipa: String::new(),
            syllables: 1,
            word_syllables: None,
            violations: 0,
            sources: vec![SourceJson {
                lang: lang.into(),
                word: ortho.into(),
                ipa: String::new(),
                evidence: String::new(),
                relation: String::new(),
            }],
            support,
            support_lects: vec![],
            unspelled: phones.iter().filter(|p| **p == "ɛ").map(|s| s.to_string()).collect(),
            units: vec![],
        }
    }

    fn fixture(pins: &[(&str, &str)]) -> InputJson {
        let mut concepts = HashMap::new();
        let c = |pos: &str, options: Vec<OptJson>| ConceptJson { pos: pos.into(), weight: 1, slack: 0, options };
        concepts.insert("cat".into(), c("noun", vec![
            opt("gat", &["ɡ", "a", "t"], 21, "ca"),
            opt("ka", &["k", "a"], 5, "nrf"),
            opt("xa", &["ʃ", "a"], 4, "fr"),
        ]));
        concepts.insert("dog".into(), c("noun", vec![
            opt("ka", &["k", "a"], 3, "xx"),
            opt("kan", &["k", "a", "n"], 18, "gl"),
        ]));
        concepts.insert("water".into(), c("noun", vec![
            opt("o", &["o"], 1, "fr"),
            opt("ya", &["j", "a"], 3, "pcd"),
            opt("y\u{27e8}ɛ\u{27e9}", &["j", "ɛ"], 3, "wa"),
        ]));
        concepts.insert("night".into(), c("noun", vec![
            opt("nit", &["n", "i", "t"], 5, "ca"),
            opt("not", &["n", "o", "t"], 11, "lmo"),
        ]));
        InputJson {
            reserved: vec![ReservedJson {
                phonemes: vec!["o".into()],
                form: "o".into(),
                what: "article".into(),
                meaning: "def_art".into(),
            }],
            pins: pins.iter().map(|(a, b)| (a.to_string(), b.to_string())).collect(),
            concepts,
            norm: NormJson {
                targets_per_mille: [("a", 300), ("o", 200), ("k", 150), ("n", 150), ("t", 100), ("j", 100)]
                    .iter()
                    .map(|(s, q)| (s.to_string(), *q))
                    .collect(),
            },
            ending_catalog: EndingCatalog {
                noun_slots: vec![],
                verb_slots: vec![],
                noun_blocks: HashMap::new(),
                verb_blocks: HashMap::new(),
                vowels: vec![],
            },
        }
    }

    fn default_order() -> Vec<Tier> {
        vec![Tier::Hom, Tier::Support, Tier::Phones, Tier::Inv, Tier::Last]
    }

    #[test]
    fn incremental_matches_recount() {
        for inv in [InvMode::Max, InvMode::Min, InvMode::Spelled, InvMode::Average, InvMode::Off] {
            let mut order = default_order();
            order.insert(4, Tier::Bigrams);
            let b = build(&fixture(&[]), order, inv).unwrap();
            let p = &b.problem;
            let mut rng = StdRng::seed_from_u64(3);
            let sel: Vec<usize> = (0..p.ids.len()).map(|c| p.allowed[c][0]).collect();
            let mut st = State::new(p, sel);
            for _ in 0..500 {
                let moves = propose(p, &st, &mut rng, 0.5);
                let (_, undo) = apply(p, &mut st, &moves);
                if rng.gen::<bool>() {
                    revert(p, &mut st, &undo);
                }
                assert_eq!(st.t, recount(p, &st.sel), "{inv:?}");
            }
        }
    }

    #[test]
    fn average_counts_a_diphthong_once() {
        // "bwe" as units b + we matches a target of half b, half we exactly.
        let mut input = fixture(&[]);
        let mut o = opt("bwe", &["b", "w", "e"], 1, "es");
        o.units = vec!["b".into(), "we".into()];
        input.concepts.clear();
        input.concepts.insert("good".into(), ConceptJson { pos: "adj".into(), weight: 1, slack: 0, options: vec![o] });
        input.norm.targets_per_mille = [("b", 500), ("we", 500)].iter().map(|(k, v)| (k.to_string(), *v)).collect();
        let b = build(&input, default_order(), InvMode::Average).unwrap();
        let t = recount(&b.problem, &[0]);
        assert_eq!(t[Tier::Inv as usize], 0);
    }

    #[test]
    fn a_form_within_the_slack_of_the_shortest_stays() {
        // Counted as words, "nwi" is one syllable in 432 shorter than "nòte":
        // with no slack it is the only choice, within the slack both are.
        let mut short = opt("nwi", &["n", "w", "i"], 1, "fr");
        short.word_syllables = Some(431);
        let mut long = opt("note", &["n", "o", "t", "e"], 30, "it");
        long.word_syllables = Some(432);
        long.syllables = 2;
        let mut far = opt("noapte", &["n", "w", "a", "p", "t", "e"], 2, "ro");
        far.word_syllables = Some(648);
        far.syllables = 2;
        let allowed = |slack: u32| {
            let mut input = fixture(&[]);
            input.concepts.clear();
            input.concepts.insert("night".into(), ConceptJson {
                pos: "noun".into(),
                weight: 1,
                slack,
                options: vec![short.clone(), long.clone(), far.clone()],
            });
            build(&input, default_order(), InvMode::Max).unwrap().problem.allowed[0].clone()
        };
        assert_eq!(allowed(0), vec![0]);
        assert_eq!(allowed(54), vec![0, 1]);
    }

    #[test]
    fn bigrams_prefer_a_new_pair_of_sounds() {
        // "at" is fixed: #a, at, t#. For the other meaning, "ap" reuses #a and
        // adds two pairs; "pa" adds three (#p, pa, a#). The alphabet alone
        // would take "ap".
        let mut input = fixture(&[]);
        input.concepts.clear();
        let c = |options: Vec<OptJson>| ConceptJson { pos: String::new(), weight: 1, slack: 0, options };
        input.concepts.insert("one".into(), c(vec![opt("at", &["a", "t"], 1, "xx")]));
        input.concepts.insert("two".into(), c(vec![opt("ap", &["a", "p"], 1, "xx"), opt("pa", &["p", "a"], 1, "xx")]));
        let pick = |order: Vec<Tier>| {
            let b = build(&input, order, InvMode::Off).unwrap();
            let sel = anneal(&b.problem, 1, 5_000, 0.25).sel;
            (b.raw[1].options[sel[1]].orthography.clone(), recount(&b.problem, &sel)[Tier::Bigrams as usize])
        };
        assert_eq!(pick(vec![Tier::Last]).0, "ap");
        // 8 pairs are reachable; with "pa" 6 are used and 2 left (with "ap", 3).
        assert_eq!(pick(vec![Tier::Bigrams, Tier::Last]), ("pa".to_string(), 2));
    }

    #[test]
    fn higher_tier_outweighs_all_lower_tiers() {
        let b = build(&fixture(&[]), default_order(), InvMode::Max).unwrap();
        let p = &b.problem;
        for k in 0..p.order.len() - 1 {
            let hi = p.weights[p.order[k] as usize];
            let lower: i128 = p.order[k + 1..]
                .iter()
                .map(|t| p.weights[*t as usize] * p.bounds[*t as usize] as i128)
                .sum();
            assert!(hi > lower, "tier {:?}", p.order[k]);
        }
    }

    fn forms_of(b: &Built, sel: &[usize]) -> Vec<String> {
        (0..sel.len()).map(|c| b.raw[c].options[sel[c]].orthography.clone()).collect()
    }

    #[test]
    fn same_answer_from_every_seed() {
        let b = build(&fixture(&[]), default_order(), InvMode::Spelled).unwrap();
        let p = &b.problem;
        let first = anneal(p, 1, 20_000, 0.25).sel;
        for seed in 2..8 {
            assert_eq!(anneal(p, seed, 20_000, 0.25).sel, first);
        }
        // cat gat and dog kan (support; ka would also clash), night not,
        // water ya: o is the article, and y⟨ɛ⟩ adds a sound with no letter.
        assert_eq!(p.ids, vec!["cat", "dog", "night", "water"]);
        assert_eq!(forms_of(&b, &first), vec!["gat", "kan", "not", "ya"]);
    }

    #[test]
    fn inventory_max_prefers_the_new_sound() {
        let b = build(&fixture(&[]), default_order(), InvMode::Max).unwrap();
        let sel = anneal(&b.problem, 5, 20_000, 0.25).sel;
        assert_eq!(forms_of(&b, &sel)[3], "y\u{27e8}ɛ\u{27e9}");
    }

    #[test]
    fn pins_hold() {
        let b = build(&fixture(&[("cat", "ka"), ("night", "nit")]), default_order(), InvMode::Max).unwrap();
        let p = &b.problem;
        for seed in 0..4 {
            let sel = anneal(p, seed, 10_000, 0.5).sel;
            assert_eq!(b.raw[0].options[sel[0]].orthography, "ka");
            assert_eq!(b.raw[2].options[sel[2]].orthography, "nit");
            // dog must leave ka to the pinned cat
            assert_eq!(b.raw[1].options[sel[1]].orthography, "kan");
        }
        assert!(build(&fixture(&[("cat", "miaw")]), default_order(), InvMode::Max).is_err());
    }

    #[test]
    fn small_word_is_not_its_own_homophone() {
        let mut input = fixture(&[]);
        input.concepts.insert("def_art".into(), ConceptJson {
            pos: "det".into(),
            weight: 1,
            slack: 0,
            options: vec![opt("el", &["e", "l"], 3, "es"), opt("o", &["o"], 5, "pt")],
        });
        let b = build(&input, default_order(), InvMode::Spelled).unwrap();
        let sel = anneal(&b.problem, 4, 20_000, 0.25).sel;
        let i = b.problem.ids.iter().position(|c| c == "def_art").unwrap();
        assert_eq!(b.raw[i].options[sel[i]].orthography, "o");
        // water still keeps off the article's form
        let w = b.problem.ids.iter().position(|c| c == "water").unwrap();
        assert_ne!(b.raw[w].options[sel[w]].orthography, "o");
    }

    #[test]
    fn homophone_beats_support() {
        // With support off and phones first, dog would take ka; the clash with cat's
        // ka must still keep the two apart when hom is first.
        let b = build(&fixture(&[("cat", "ka")]), vec![Tier::Hom, Tier::Phones, Tier::Last], InvMode::Off).unwrap();
        let p = &b.problem;
        let sel = anneal(p, 9, 10_000, 0.25).sel;
        assert_eq!(b.raw[1].options[sel[1]].orthography, "kan");
        assert_eq!(recount(p, &sel)[Tier::Hom as usize], 0);
    }
}
