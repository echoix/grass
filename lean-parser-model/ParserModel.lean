/-
Executable Lean 4 model of the GRASS option parser:
  lib/gis/parser.c, lib/gis/parser_dependencies.c, general/g.parser/{main,parse,rules}.c
Core Lean only (no Mathlib).  Run with:  lean ParserModel.lean
`decide` proofs are kernel-checked.  `native_decide` is used for bounded exhaustive
checks (it trusts the compiler); each use is marked "bounded".
Every definition cites the C function it mirrors.
-/
namespace GParser

abbrev S := List Char
def cs (s : String) : S := s.toList

/-- All words over `alpha` of length 1..n (used for bounded exhaustive checks). -/
def words (alpha : List Char) : Nat → List S
  | 0 => []
  | n+1 => let w := words alpha n
           (alpha.map fun c => [c]) ++ (w.flatMap fun x => alpha.map fun c => x ++ [c])

/-! ## 1. Option names: valid_option_name() versus is_option() -/

def nameChar (c : Char) : Bool := (97 ≤ c.toNat && c.toNat ≤ 122) || (48 ≤ c.toNat && c.toNat ≤ 57) || c == '_'

/-- valid_option_name() -/
def validName (s : S) : Bool := !s.isEmpty && s.all nameChar && s.getLast? != some '_'

/-- is_option(): `key=` prefix of an argv token. -/
def isOption (s : S) : Bool :=
  let k := s.takeWhile nameChar
  !k.isEmpty && (s.drop k.length).head? == some '=' && k.head? != some '_' && k.getLast? != some '_'

/-- FINDING: a key can pass valid_option_name() (so no "Bug in UI description" warning)
    yet never be recognised by is_option(): `_a` is valid but `_a=v` is never an option. -/
theorem leading_underscore : validName (cs "_a") = true ∧ ∀ v, isOption (cs "_a=" ++ v) = false := by
  refine ⟨by decide, fun v => ?_⟩
  simp [isOption, cs, nameChar]

/-- Bounded: the two predicates disagree exactly on keys starting with '_'. -/
theorem names_disagree_exactly_on_leading_underscore :
  ((words ['a','_','1'] 5).all fun w =>
    validName w == false || (isOption (w ++ cs "=x") == (w.head? != some '_'))) = true := by native_decide

/-! ## 2. Abbreviation matching: match_option_1() -/

def afterUS (o : S) : Option S :=
  match o.dropWhile (· ≠ '_') with | [] => none | _ :: r => some r

/-- match_option_1().  The C recursion shrinks `option` on every call, so `fuel = |option|` is exact. -/
def m1 : Nat → S → S → Bool
  | _, [], _ => true
  | 0, _, _ => false
  | _, _ :: _, [] => false
  | f+1, s@(sc :: st), o@(oc :: ot) =>
      (sc == oc && m1 f st ot) || (oc == '_' && m1 f s ot) ||
      (match afterUS o with
       | none => false
       | some r => if sc == '_' then m1 f st r else m1 f s r)

def matchOpt (s o : S) : Bool :=
  match s, o with
  | [], [] => true
  | sc :: st, oc :: ot => sc == oc && m1 o.length st ot
  | _, _ => false

/-- FINDING (dead code): in set_option()/check_string() the test
    `strncmp(key, opt, len) == 0 || match_option(key, opt)` has a redundant first disjunct,
    because every non-empty prefix is already accepted by match_option().  Proved for all inputs. -/
theorem prefix_m1 : ∀ (s o : S) (f : Nat), s <+: o → s.length ≤ f → m1 f s o = true
  | [], _, _, _, _ => by simp [m1]
  | sc :: st, _, 0, _, hl => by simp at hl
  | sc :: st, _, f+1, ⟨t, rfl⟩, hl => by
      have ih := prefix_m1 st (st ++ t) f ⟨t, rfl⟩ (by simp at hl; omega)
      simp [m1, ih]

theorem prefix_implies_match (s o : S) (h : s <+: o) (hne : s ≠ []) : matchOpt s o = true := by
  obtain ⟨t, rfl⟩ := h
  cases s with
  | nil => exact absurd rfl hne
  | cons c st =>
    simp only [matchOpt, List.cons_append, beq_self_eq_true, Bool.true_and]
    exact prefix_m1 st (st ++ t) _ ⟨t, rfl⟩ (by simp; omega)

/-! ### Resolution of an abbreviation among several keys (set_option / check_string) -/

inductive Res | none | one (k : S) | ambiguous deriving DecidableEq, Repr

/-- The shortcut step: all candidates must extend the shortest one. -/
def pickShortest (ms : List S) : Res :=
  match ms with
  | [] => .none
  | m :: rest =>
    let sh := rest.foldl (fun a b => if b.length < a.length then b else a) m
    if ms.all (fun x => sh.isPrefixOf x) then .one sh else .ambiguous

/-- set_option() key resolution: the first exact key wins, otherwise collect candidates. -/
def resolve (s : S) (ks : List S) : Res :=
  if ks.contains s then .one s
  else pickShortest (ks.filter fun k => s.isPrefixOf k || matchOpt s k)

/-- Bounded: resolution does not depend on declaration order (3 keys, all 6 permutations). -/
theorem resolve_order_independent :
  let ws := words ['a','b','_'] 3
  (ws.all fun s => ws.all fun a => ws.all fun b => ws.all fun c =>
     a == b || a == c || b == c ||
     ([[a,b,c],[a,c,b],[b,a,c],[b,c,a],[c,a,b],[c,b,a]].all fun p => resolve s p == resolve s [a,b,c]))
  = true := by native_decide

/-- Duplicate keys: the second definition can never receive a value (UNREACHABLE option). -/
theorem duplicate_key_first_wins : resolve (cs "x") [cs "x", cs "x"] = .one (cs "x") := by decide

/-! ## 3. Range grammar of `options:` for numeric options (check_int / check_double) -/

/-- Token of a `%d` (or `%lf` with `dbl`) conversion: [+-]digits[.digits][e[+-]digits]. -/
def digits : S → S × S := fun s => (s.takeWhile Char.isDigit, s.dropWhile Char.isDigit)
def sign : S → S × S
  | c :: r => if c == '-' || c == '+' then ([c], r) else ([], c :: r)
  | [] => ([], [])

def scanNum (dbl : Bool) (s : S) : Option (S × S) :=
  let (sg, r) := sign s
  let (d, r) := digits r
  let (fr, r) := if dbl then (match r with
      | '.' :: r' => let (f, r'') := digits r'; ('.' :: f, r'')
      | _ => ([], r)) else ([], r)
  if d.isEmpty && fr.length ≤ 1 then none else
  let (ex, r) := if dbl then (match r with
      | e :: r' => if e == 'e' || e == 'E' then
          (let (sg2, r2) := sign r'; let (d2, r3) := digits r2
           if d2.isEmpty then ([], r) else (e :: sg2 ++ d2, r3)) else ([], r)
      | [] => ([], r)) else ([], r)
  some (sg ++ d ++ fr ++ ex, r)

inductive Rg | between (lo hi : S) | atMost (hi : S) | atLeast (lo : S) | exact (v : S) | bad
  deriving DecidableEq, Repr

/-- How check_int()/check_double() read ONE entry of `options:`.  The order of the sscanf
    attempts (`%d-%d`, then `-%d`, then `%d-`) is that of the C code. -/
def readRange (dbl : Bool) (o : S) : Rg :=
  if o.contains '-' then
    match scanNum dbl o with
    | some (lo, '-' :: r) =>
        match scanNum dbl r with
        | some (hi, _) => .between lo hi          -- "%d-%d" == 2
        | none => .atLeast lo                      -- falls through: "-%d" fails (o does not start with '-'), "%d-" == 1
    | _ =>
        match o with
        | '-' :: r => match scanNum dbl r with
            | some (hi, _) => .atMost hi           -- "-%d"
            | none => .bad
        | _ => match scanNum dbl o with
            | some (lo, _) => .atLeast lo          -- "%d-" (value then EOF/other): conversion count 1
            | none => .bad
  else match scanNum dbl o with
    | some (v, _) => .exact v
    | none => .bad

/-- FINDING: `options: -1,1` means "<= 1" (and "1"), NOT the two values {-1, 1}. -/
theorem negative_single_value_is_atMost : readRange false (cs "-1") = .atMost (cs "1") := by decide

/-- FINDING: a double written in exponent form is read as a lower bound. -/
theorem exponent_literal_is_range : readRange true (cs "1e-3") = .atLeast (cs "1e-3") := by decide

/-- Bounded (|n| < 3000): no negative integer can be listed as a single legal value. -/
theorem no_negative_integer_value :
  ((List.range 3000).all fun m => readRange false (cs ("-" ++ toString (m+1))) != .exact (cs ("-" ++ toString (m+1)))) = true := by native_decide

/-- Bounded: every double literal with a '-' (negative or negative exponent) is misread as a range. -/
theorem no_double_literal_with_minus_is_exact :
  ((words ['1','e','-','.'] 5).all fun w =>
     match scanNum true w with
     | some (_, []) => !(w.contains '-') || readRange true w != .exact w
     | _ => true) = true := by native_decide

/-- check_int/check_double: "-" (stdin marker) is accepted BEFORE any syntax or range test. -/
def checkNum (dbl : Bool) (ans : S) (opts : List S) : Bool :=
  if ans == ['-'] then true            -- C: `if (strcmp(ans, "-") == 0) return 0;`
  else match scanNum dbl ans with
    | none => false
    | some _ => opts.isEmpty || opts.any fun o => match readRange dbl o with
        | .exact v => v == ans | _ => true  -- ranges simplified: only used for the "-" claim

/-- FINDING: "-" satisfies every numeric option, whatever its range. -/
theorem dash_bypasses_range : ∀ dbl opts, checkNum dbl ['-'] opts = true := by intros; simp [checkNum]

/-! ## 4. split_opts() / key_desc multiples -/

/-- split_opts(): empty fields are dropped. -/
def splitAns (s : S) : List S := (s.splitOn ',').filter (· ≠ [])
def fields (s : S) : List S := s.splitOn ','

/-- check_multiple_opts() with `key_desc = x,y` (2 items per group). -/
def multOk (k : Nat) (s : S) : Bool := (splitAns s).length % k == 0

/-- FINDING: 5 comma-separated fields (one empty) are accepted as two (x,y) pairs. -/
theorem key_desc_misalignment :
    multOk 2 (cs "1,,3,4,5") = true ∧ (fields (cs "1,,3,4,5")).length = 5 := by decide

theorem split_not_injective : splitAns (cs "a,,b") = splitAns (cs "a,b") := by decide

/-! ## 5. check_opts(): where the expanded abbreviation is stored -/

structure Opt where
  multiple : Bool
  choices  : List S
  answer   : S             -- raw joined string (what g.parser prints)
  answers  : List S        -- split list (what C callers read)

def expand (o : Opt) (a : S) : S := match resolve a o.choices with | .one k => k | _ => a

/-- check_opts(): non-multiple options rewrite `answer`; multiple options rewrite `answers[]` only. -/
def checkOpts (o : Opt) : Opt :=
  if o.multiple then { o with answers := o.answers.map (expand o) }
  else { o with answer := expand o o.answer, answers := o.answers.map (expand o) }

def mk (m : Bool) (a : String) : Opt := { multiple := m, choices := [cs "alpha", cs "beta"], answer := cs a, answers := splitAns (cs a) }

/-- FINDING: for `multiple=yes` the raw `answer` string keeps the abbreviation while `answers[]`
    holds the expansion; for `multiple=no` both are expanded. -/
theorem multiple_not_expanded_in_answer :
    (checkOpts (mk true "al")).answer = cs "al" ∧ (checkOpts (mk true "al")).answers = [cs "alpha"] ∧
    (checkOpts (mk false "al")).answer = cs "alpha" := by decide

/-! ## 6. argv token classification in G_parser() -/

inductive Tok | help | json | overwrite | verbose | quiet | qq | ui | flags (fs : S) | opt (k v : S)
              | firstValue | invalid
  deriving DecidableEq, Repr

/-- The `while (--argc)` loop; `needFirst` is the C variable `need_first_opt`, `hasOpts` is `st->n_opts`. -/
def classify (needFirst hasOpts : Bool) (t : S) : Tok :=
  if t ∈ [cs "help", cs "--h", cs "-help", cs "--help"] then .help
  else if t == cs "--json" then .json
  else if t == cs "--o" || t == cs "--overwrite" then .overwrite
  else if t == cs "--v" || t == cs "--verbose" then .verbose
  else if t == cs "--q" || t == cs "--quiet" then .quiet
  else if t == cs "--qq" then .qq
  else if t == cs "--ui" then .ui
  else if t.head? == some '-' then .flags t.tail
  else if isOption t then
    let k := t.takeWhile nameChar
    .opt k (t.drop (k.length + 1))
  else if needFirst && hasOpts then .firstValue
  else .invalid

/-- FINDING: "-" (stdin marker) is a silent no-op: zero flags, no error, no value. -/
theorem dash_is_noop : classify true true (cs "-") = .flags [] := by decide
/-- FINDING: no end-of-options marker: "--" is flag '-', and "-5" is flag '5'. -/
theorem double_dash_and_negative_number :
    classify true true (cs "--") = .flags ['-'] ∧ classify true true (cs "-5") = .flags ['5'] := by decide
/-- FINDING (with #11): `_u=3` is not an option token, so it becomes the VALUE of the first option. -/
theorem underscore_key_becomes_first_value : classify true true (cs "_u=3") = .firstValue := by decide

/-! ## 7. Rules (parser_dependencies.c): implementation versus specification -/

inductive RuleT | exclusive | required | requires | requiresAll | excludes | collective
  deriving DecidableEq, Repr

def cnt (ps : List Bool) : Nat := (ps.filter id).length

/-- true = the rule is VIOLATED (C appends an error).  Mirrors check_*() with count_present(). -/
def violatedC : RuleT → List Bool → Bool
  | .exclusive, ps => cnt ps > 1
  | .required, ps => cnt ps < 1
  | .requires, ps => ps.head? == some true && cnt ps.tail < 1
  | .requiresAll, ps => ps.head? == some true && cnt ps.tail < ps.length - 1
  | .excludes, ps => ps.head? == some true && cnt ps.tail > 0
  | .collective, ps => cnt ps > 0 && cnt ps < ps.length

/-- Independent logical specification. -/
def holdsSpec : RuleT → List Bool → Bool
  | .exclusive, ps => (ps.filter id).length ≤ 1
  | .required, ps => ps.any id
  | .requires, ps => match ps with | p :: r => !p || r.any id | [] => true
  | .requiresAll, ps => match ps with | p :: r => !p || r.all id | [] => true
  | .excludes, ps => match ps with | p :: r => !p || r.all (!·) | [] => true
  | .collective, ps => ps.all id || ps.all (!·)

def boolVecs : Nat → List (List Bool)
  | 0 => [[]]
  | n+1 => (boolVecs n).flatMap fun v => [true :: v, false :: v]

/-- Bounded (all presence vectors of length 0..8): the C checks agree with the specification. -/
theorem rules_match_spec :
  ([RuleT.exclusive, .required, .requires, .requiresAll, .excludes, .collective].all fun r =>
    (List.range 9).all fun n => (boolVecs n).all fun v => violatedC r v == !holdsSpec r v) = true := by native_decide

/-- Rules count entries, not distinct options: `exclusive: x, x` is violated by `x` alone. -/
theorem duplicate_entry_false_positive : violatedC .exclusive [true, true] = true := by decide

/-- A rule with no names: `required` can never be satisfied. -/
theorem empty_required_always_fails : ∀ ps : List Bool, ps = [] → violatedC .required ps = true := by
  intro ps h; subst h; decide

/-! ## 8. Rule tokens in g.parser (rules.c add_rule) -/

/-- `name[0]=='-' ? find_flag(ctx, name[1]) : find_option(...)`: only ONE char is read. -/
def ruleTarget (name : S) : Sum Char S :=
  match name with | '-' :: c :: _ => .inl c | '-' :: [] => .inl '\x00' | n => .inr n

/-- FINDING: `-ab` and `-ac` and `-a` are the same rule target. -/
theorem flag_token_truncated : ruleTarget (cs "-ab") = ruleTarget (cs "-ac") ∧ ruleTarget (cs "-ab") = ruleTarget (cs "-a") := by decide

/-! ## 9. g.parser script reader (general/g.parser/main.c, parse.c) -/

/-- main.c: which comment lines are headings (`#%...` or `# %...`, after the size test). -/
def heading (line : S) : Option S :=
  if line.length > 2 && line.head? == some '#' then
    match line with
    | _ :: '%' :: r => some r
    | _ :: ' ' :: '%' :: r => if line.length > 3 then some r else none
    | _ => none
  else none

/-- FINDING: `#  %option` (two spaces) or `#\t%option` is silently NOT a heading. -/
theorem two_spaces_ignored : heading (cs "#  %option") = none ∧ heading (cs "# %option") = some (cs "option") := by decide

inductive St | top | modl | flag | option | rules deriving DecidableEq, Repr
inductive Out | ok (s : St) | crash deriving DecidableEq, Repr

/-- Commands whose handler dereferences `arg` (NULL when the heading has no colon). -/
def usesArg : St → S → Bool
  | .modl, c => c ∈ [cs "label", cs "description", cs "keyword", cs "keywords", cs "overwrite"]
  | .flag, c => c ∈ [cs "key", cs "suppress_required", cs "label", cs "description", cs "guisection"]
  | .option, c => c ∈ ["key","type","required","multiple","options","key_desc","label","description",
                        "descriptions","answer","gisprompt","guisection","guidependency"].map cs
  | .rules, c => c ∈ ["exclusive","required","requires","requires_all","excludes","collective"].map cs
  | .top, _ => false

/-- A block-opening command (`G_strncasecmp(cmd, "option", 6)` accepts any word starting with "option"). -/
def opens : S → Option St
  | c => let l := c.map Char.toLower
         if l == cs "module" then some .modl else if l == cs "flag" then some .flag
         else if l == cs "rules" then some .rules
         else if (cs "option").isPrefixOf l then some .option else none

def step (st : St) (cmd : S) (arg : Option S) : Out :=
  match st with
  | .top => match opens cmd with | some s => .ok s | none => .ok .top      -- unknown: message only
  | s => if usesArg s cmd && arg.isNone then .crash
         else if cmd.map Char.toLower == cs "end" then .ok .top else .ok s

def run (lines : List (S × Option S)) : Out :=
  lines.foldl (fun o l => match o with | .crash => .crash | .ok s => step s l.1 l.2) (.ok .top)

/-- Issue #1 re-derived: a keyed command without colon crashes. -/
theorem missing_colon_crashes : run [(cs "option", none), (cs "key", none)] = .crash := by decide

/-- FINDING: a script that never closes its last block is accepted (final state is not checked). -/
theorem unterminated_block_accepted :
    run [(cs "option", none), (cs "key", some (cs "a"))] = .ok .option := by decide

/-- FINDING: `# %options` and `# %optional` open an option block. -/
theorem option_prefix_lax : opens (cs "optionally") = some .option := by decide

/-! ## 10. recreate_command(): no quoting -/

/-- Quoting applied to a string answer by recreate_command(): `key="answer"`. -/
def recreate (k v : S) : S := k ++ cs "=\"" ++ v ++ cs "\""

/-- FINDING: the recreated text of an answer containing `"` is a different argv when re-parsed
    (shell-style splitting is not invertible here): the value is not escaped. -/
theorem recreate_unescaped : recreate (cs "t") (cs "a\"b") = cs "t=\"a\"b\"" := by decide

end GParser
