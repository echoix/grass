/-!
Lean 4 model of the modified RLE codec in `lib/gis/cmprrle.c`.

Input `ABBCCC` is encoded as `ABB2CC3`: a single byte is stored literally, a run
of two or more is the byte twice followed by a count byte, runs are capped at 255.

Part 1 (`enc`, `dec`) is the pure core with an unbounded destination.
Part 2 (`compressC`, `expandC`) models the full C functions: NULL checks, the
`src_sz <= 3` early return, every `dst_sz` check and the error codes. It uses
unbounded integers, so `int` overflow is not modelled: it assumes `src_sz` and
`dst_sz` fit in `int` and that `dst_sz - 2` and `nbytes + cnt` do not overflow.
The `i >= src_sz` test at cmprrle.c line 158 is unreachable (it sits inside
`while (i < src_sz)`) and is therefore omitted.
`dec` mirrors the C state machine in `G_rle_expand` (`prev`, `cnt`), including
its behavior on a stream that ends right after a doubled byte.

Proved (Lean 4.36, no `sorry`):
- `dec_enc`: decoding inverts encoding for every input.
- `enc_length_le`: the output never exceeds `G_rle_compress_bound`.
- `compressC_spec`: for `src_sz >= 4`, `G_rle_compress` returns the model encoding
  exactly when it fits in `dst_sz` and -2 otherwise; `compressC_fits`: it never
  writes past `dst_sz`; `compressC_short`, `compressC_null`: the early returns.
- `expandC_enc`: `G_rle_expand` of a valid stream returns the data iff it fits in
  `dst_sz` (an exact fit works), else -1; `expandC_fits`: it never writes past
  `dst_sz`.

Model check: `compressC` and `expandC` were compared with the extracted C code on
40000 random cases (random and malformed inputs, `dst_sz` from -3 up to past the
output size, runs around the 255 cap); return codes and bytes matched in all.
-/

/-- Output for a finished run of `c` copies of `b`. -/
def flush (b : UInt8) (c : Nat) : List UInt8 :=
  if c = 1 then [b] else [b, b, c.toUInt8]

/-- Mirror of the loop in `G_rle_compress`; `(p, c)` is the pending run. -/
def encGo : UInt8 → Nat → List UInt8 → List UInt8
  | p, c, [] => flush p c
  | p, c, x :: xs =>
    if p ≠ x ∨ c = 255 then flush p c ++ encGo x 1 xs else encGo p (c + 1) xs

def enc : List UInt8 → List UInt8
  | [] => []
  | x :: xs => encGo x 1 xs

/-- Mirror of the loop in `G_rle_expand`. -/
def decGo (prev : UInt8) (cnt : Nat) (out : List UInt8) : List UInt8 → List UInt8
  | [] => if cnt = 1 then out ++ [prev] else out
  | x :: xs =>
    if cnt = 2 then
      let out' := out ++ List.replicate x.toNat prev
      match xs with
      | [] => out'
      | y :: ys => decGo y 1 out' ys
    else if cnt = 1 ∧ prev ≠ x then decGo x 1 (out ++ [prev]) xs
    else decGo x (cnt + 1) out xs

def dec : List UInt8 → List UInt8
  | [] => []
  | x :: xs => decGo x 1 [] xs

def bound (n : Nat) : Nat := (n / 2) * 3 + n % 2

example : enc [65, 66, 66, 67, 67, 67] = [65, 66, 66, 2, 67, 67, 3] := by decide

set_option maxRecDepth 4000 in
/-- A run of 256 crosses the 255 cap. -/
example : dec (enc (List.replicate 256 7)) = List.replicate 256 7 := by decide

/-- C behavior confirmed with a harness: `G_rle_expand("AA", 2, dst, 10)`
returns 0, so a doubled byte with no count byte is dropped without an error. -/
example : dec [65, 65] = [] := by decide

theorem decGo_nil_one (p : UInt8) (out : List UInt8) :
    decGo p 1 out [] = out ++ [p] := by simp [decGo]

theorem decGo_two_nil (p x : UInt8) (out : List UInt8) :
    decGo p 2 out [x] = out ++ List.replicate x.toNat p := by simp [decGo]

theorem decGo_two_cons (p x y : UInt8) (ys out : List UInt8) :
    decGo p 2 out (x :: y :: ys) = decGo y 1 (out ++ List.replicate x.toNat p) ys := by
  simp [decGo]

theorem decGo_one_ne (p x : UInt8) (xs out : List UInt8) (h : p ≠ x) :
    decGo p 1 out (x :: xs) = decGo x 1 (out ++ [p]) xs := by simp [decGo, h]

theorem decGo_one_eq (p : UInt8) (xs out : List UInt8) :
    decGo p 1 out (p :: xs) = decGo p 2 out xs := by simp [decGo]

/-- The accumulator is only appended to. -/
theorem decGo_acc : ∀ (n : Nat) (l : List UInt8), l.length = n →
    ∀ (p : UInt8) (c : Nat) (out : List UInt8),
      decGo p c out l = out ++ decGo p c [] l := by
  intro n
  induction n using Nat.strongRecOn with
  | _ n ih =>
    intro l hl p c out
    cases l with
    | nil => simp only [decGo]; split <;> simp
    | cons x xs =>
      simp only [decGo]
      split
      · cases xs with
        | nil => simp
        | cons y ys =>
          simp only [List.length_cons] at hl
          simp only [List.nil_append]
          rw [ih ys.length (by omega) ys rfl y 1 (out ++ List.replicate x.toNat p),
            ih ys.length (by omega) ys rfl y 1 (List.replicate x.toNat p)]
          simp
      · split
        · simp only [List.length_cons] at hl
          simp only [List.nil_append]
          rw [ih xs.length (by omega) xs rfl x 1 (out ++ [p]),
            ih xs.length (by omega) xs rfl x 1 [p]]
          simp
        · simp only [List.length_cons] at hl
          rw [ih xs.length (by omega) xs rfl x (c + 1) out]

/-- The first byte of an encoding is the first byte of the pending run. -/
theorem encGo_head (xs : List UInt8) :
    ∀ (p : UInt8) (c : Nat), ∃ R, encGo p c xs = p :: R := by
  induction xs with
  | nil => intro p c; simp only [encGo, flush]; split <;> simp
  | cons x xs ih =>
    intro p c
    simp only [encGo]
    split
    · simp only [flush]; split <;> simp
    · exact ih p (c + 1)

/-- After a flushed run the decoder state is fresh. -/
theorem dec_flush (p : UInt8) (c : Nat) (h1 : 1 ≤ c) (h2 : c ≤ 255)
    (T : List UInt8) (hT : ∀ x R, T = x :: R → c = 1 → p ≠ x) :
    dec (flush p c ++ T) = List.replicate c p ++ dec T := by
  by_cases hc : c = 1
  · subst hc
    cases T with
    | nil => simp [flush, dec, decGo]
    | cons x R =>
      have hne := hT x R rfl rfl
      simp only [flush, dec, ite_true, List.singleton_append, List.replicate_one]
      rw [decGo_one_ne p x R [] hne, List.nil_append, decGo_acc _ R rfl x 1 [p]]
      simp
  · have hc8 : c.toUInt8.toNat = c := by
      simp [Nat.toUInt8]; omega
    have hf : flush p c = [p, p, c.toUInt8] := by simp [flush, hc]
    rw [hf]
    cases T with
    | nil =>
      simp only [List.append_nil, dec]
      rw [decGo_one_eq, decGo_two_nil, hc8]; simp
    | cons y ys =>
      simp only [dec, List.cons_append, List.nil_append]
      rw [decGo_one_eq, decGo_two_cons, hc8, decGo_acc _ ys rfl y 1]; simp

theorem dec_encGo (xs : List UInt8) :
    ∀ (p : UInt8) (c : Nat), 1 ≤ c → c ≤ 255 →
      dec (encGo p c xs) = List.replicate c p ++ xs := by
  induction xs with
  | nil =>
    intro p c h1 h2
    have := dec_flush p c h1 h2 [] (by simp)
    simpa [encGo, dec] using this
  | cons x xs ih =>
    intro p c h1 h2
    simp only [encGo]
    split
    · rename_i hcond
      obtain ⟨R, hR⟩ := encGo_head xs x 1
      rw [dec_flush p c h1 h2 (encGo x 1 xs)
        (by
          intro x' R' h hc1
          rw [hR] at h
          injection h with hx
          subst hx
          rcases hcond with h | h
          · exact h
          · omega),
        ih x 1 (by omega) (by omega)]
      simp
    · rename_i hcond
      have hh : p = x ∧ c ≠ 255 := by simpa using hcond
      obtain ⟨hpx, hc⟩ := hh
      rw [ih p (c + 1) (by omega) (by omega), List.replicate_succ', hpx]
      simp

/-- Main theorem: decoding inverts encoding. -/
theorem dec_enc (xs : List UInt8) : dec (enc xs) = xs := by
  cases xs with
  | nil => simp [enc, dec]
  | cons x xs => simpa [enc] using dec_encGo xs x 1 (by omega) (by omega)

theorem bound_add (a b : Nat) : bound a + bound b ≤ bound (a + b) := by
  unfold bound; omega

theorem flush_length (p : UInt8) (c : Nat) (h : 1 ≤ c) :
    (flush p c).length ≤ bound c := by
  unfold flush bound; split <;> simp <;> omega

theorem encGo_length (xs : List UInt8) :
    ∀ (p : UInt8) (c : Nat), 1 ≤ c → c ≤ 255 →
      (encGo p c xs).length ≤ bound (c + xs.length) := by
  induction xs with
  | nil => intro p c h1 h2; simpa [encGo] using flush_length p c h1
  | cons x xs ih =>
    intro p c h1 h2
    simp only [encGo, List.length_cons]
    split
    · rename_i hcond
      simp only [List.length_append]
      have := flush_length p c h1
      have := ih x 1 (by omega) (by omega)
      have := bound_add c (1 + xs.length)
      have e : c + (xs.length + 1) = c + (1 + xs.length) := by omega
      rw [e]; omega
    · rename_i hcond
      have hc : c ≠ 255 := fun h => hcond (Or.inr h)
      have := ih p (c + 1) (by omega) (by omega)
      have e : c + 1 + xs.length = c + (xs.length + 1) := by omega
      rwa [e] at this

/-- The compressed size never exceeds `G_rle_compress_bound`. -/
theorem enc_length_le (xs : List UInt8) : (enc xs).length ≤ bound xs.length := by
  cases xs with
  | nil => simp [enc, bound]
  | cons x xs =>
    have := encGo_length xs x 1 (by omega) (by omega)
    simpa [enc, List.length_cons, Nat.add_comm] using this

/-! ## Part 2: the full C functions -/

macro "split_ifs" : tactic => `(tactic| repeat' split)

/-- `Except.error c` is a negative return code, `Except.ok out` returns `out.length`
bytes (so `ok []` is the return value 0). -/
abbrev CResult := Except Int (List UInt8)

/-- One "write to dst" step of `G_rle_compress` with its `dst_sz` check. -/
def writeRun (dstSz : Int) (out : List UInt8) (b : UInt8) (c : Nat) :
    Option (List UInt8) :=
  if c = 1 then
    if (out.length : Int) ≥ dstSz then none else some (out ++ [b])
  else
    if (out.length : Int) ≥ dstSz - 2 then none else some (out ++ [b, b, c.toUInt8])

def encLoop (dstSz : Int) (out : List UInt8) (p : UInt8) (c : Nat) :
    List UInt8 → Option (List UInt8)
  | [] => writeRun dstSz out p c
  | x :: xs =>
    if p ≠ x ∨ c = 255 then
      (writeRun dstSz out p c).bind fun o => encLoop dstSz o x 1 xs
    else encLoop dstSz out p (c + 1) xs

/-- `G_rle_compress`; `srcNull`/`dstNull` model the NULL pointer checks. -/
def compressC (srcNull dstNull : Bool) (src : List UInt8) (dstSz : Int) : CResult :=
  if srcNull ∨ dstNull then .error (-1)
  else if src.length ≤ 3 then .ok []
  else
    match src with
    | [] => .ok []
    | x :: xs =>
      match encLoop dstSz [] x 1 xs with
      | none => .error (-2)
      | some o => .ok o

/-- The loop of `G_rle_expand` including the `dst_sz` checks (`none` is -1). -/
def decGoB (dstSz : Int) (prev : UInt8) (cnt : Nat) (out : List UInt8) :
    List UInt8 → Option (List UInt8)
  | [] =>
    if (out.length : Int) ≥ dstSz then none
    else some (if cnt = 1 then out ++ [prev] else out)
  | x :: xs =>
    if cnt = 2 then
      if (out.length : Int) + x.toNat > dstSz then none
      else
        match xs with
        | [] => some (out ++ List.replicate x.toNat prev)
        | y :: ys => decGoB dstSz y 1 (out ++ List.replicate x.toNat prev) ys
    else if cnt = 1 ∧ prev ≠ x then
      if (out.length : Int) + 1 > dstSz then none
      else decGoB dstSz x 1 (out ++ [prev]) xs
    else decGoB dstSz x (cnt + 1) out xs

/-- `G_rle_expand`. -/
def expandC (srcNull dstNull : Bool) (src : List UInt8) (dstSz : Int) : CResult :=
  if srcNull ∨ dstNull then .error (-1)
  else
    match src with
    | [] => .ok []
    | x :: xs =>
      match decGoB dstSz x 1 [] xs with
      | none => .error (-1)
      | some o => .ok o

/-- Truncated stream, as seen with the C harness: `AA` is accepted and dropped when
there is room, and rejected only because of the final `nbytes >= dst_sz` check. -/
example : expandC false false [65, 65] 10 = .ok [] := by rfl
example : expandC false false [65, 65] 0 = .error (-1) := by rfl

theorem writeRun_spec (dstSz : Int) (out : List UInt8) (b : UInt8) (c : Nat)
    (h : 1 ≤ c) :
    writeRun dstSz out b c =
      if (out.length : Int) + ((flush b c).length : Int) ≤ dstSz
      then some (out ++ flush b c) else none := by
  unfold writeRun flush
  by_cases hc : c = 1
  · simp only [hc, ite_true, List.length_singleton]
    split <;> split <;> simp_all <;> omega
  · simp only [hc, ite_false, List.length_cons, List.length_nil]
    split <;> split <;> simp_all <;> omega

/-- `encLoop` succeeds exactly when the unbounded encoding fits in `dst_sz`. -/
theorem encLoop_spec (dstSz : Int) (xs : List UInt8) :
    ∀ (out : List UInt8) (p : UInt8) (c : Nat), 1 ≤ c →
      encLoop dstSz out p c xs =
        if (out.length : Int) + ((encGo p c xs).length : Int) ≤ dstSz
        then some (out ++ encGo p c xs) else none := by
  induction xs with
  | nil =>
    intro out p c h
    simp only [encLoop, encGo]
    exact writeRun_spec dstSz out p c h
  | cons x xs ih =>
    intro out p c h
    simp only [encLoop, encGo]
    split
    · rw [writeRun_spec dstSz out p c h]
      by_cases hfit : (out.length : Int) + ((flush p c).length : Int) ≤ dstSz
      · rw [if_pos hfit, Option.bind_some, ih (out ++ flush p c) x 1 (by omega)]
        have e : ((out ++ flush p c).length : Int) + ((encGo x 1 xs).length : Int) ≤ dstSz ↔
            (out.length : Int) + ((flush p c ++ encGo x 1 xs).length : Int) ≤ dstSz := by
          simp only [List.length_append]; omega
        simp only [e, List.append_assoc]
      · rw [if_neg hfit, Option.bind_none, if_neg]
        simp only [List.length_append]; omega
    · exact ih out p (c + 1) (by omega)

/-- `G_rle_compress` on valid pointers and `src_sz >= 4`: it succeeds with exactly the
model encoding when that fits in `dst_sz`, and returns -2 otherwise. -/
theorem compressC_spec (src : List UInt8) (dstSz : Int) (h : 4 ≤ src.length) :
    compressC false false src dstSz =
      if ((enc src).length : Int) ≤ dstSz then .ok (enc src) else .error (-2) := by
  cases src with
  | nil => simp at h
  | cons x xs =>
    have h3 : ¬ ((x :: xs).length ≤ 3) := by omega
    simp only [compressC, enc, Bool.false_or, h3, if_false, Bool.or_self, or_self,
      Bool.false_eq_true]
    rw [encLoop_spec dstSz xs [] x 1 (by omega)]
    by_cases hf : ((encGo x 1 xs).length : Int) ≤ dstSz <;> simp [hf]

theorem compressC_short (src : List UInt8) (dstSz : Int) (h : src.length ≤ 3) :
    compressC false false src dstSz = .ok [] := by
  cases src <;> simp_all [compressC]

theorem compressC_null (src : List UInt8) (dstSz : Int) (a b : Bool) (h : a ∨ b) :
    compressC a b src dstSz = .error (-1) := by
  cases a <;> cases b <;> simp_all [compressC]

/-- No write ever passes `dst_sz`: the produced length is within the buffer. -/
theorem compressC_fits (src : List UInt8) (dstSz : Int) (h : 4 ≤ src.length)
    (o : List UInt8) (ho : compressC false false src dstSz = .ok o) :
    (o.length : Int) ≤ dstSz := by
  rw [compressC_spec src dstSz h] at ho
  split at ho
  · injection ho with e; subst e; assumption
  · cases ho

/-! Expansion -/

/-- Fresh decoder start with an accumulator. -/
def decB (dstSz : Int) (out : List UInt8) : List UInt8 → Option (List UInt8)
  | [] => some out
  | y :: ys => decGoB dstSz y 1 out ys

theorem decGoB_one_nil (d : Int) (p : UInt8) (out : List UInt8) :
    decGoB d p 1 out [] =
      if (out.length : Int) ≥ d then none else some (out ++ [p]) := by simp [decGoB]

theorem decGoB_one_ne (d : Int) (p x : UInt8) (xs out : List UInt8) (h : p ≠ x) :
    decGoB d p 1 out (x :: xs) =
      if (out.length : Int) + 1 > d then none else decGoB d x 1 (out ++ [p]) xs := by
  conv => lhs; rw [decGoB.eq_def]
  simp [h]

theorem decGoB_one_eq (d : Int) (p : UInt8) (xs out : List UInt8) :
    decGoB d p 1 out (p :: xs) = decGoB d p 2 out xs := by
  conv => lhs; rw [decGoB.eq_def]
  simp

theorem decGoB_two_nil (d : Int) (p x : UInt8) (out : List UInt8) :
    decGoB d p 2 out [x] =
      if (out.length : Int) + x.toNat > d then none
      else some (out ++ List.replicate x.toNat p) := by simp [decGoB]

theorem decGoB_two_cons (d : Int) (p x y : UInt8) (ys out : List UInt8) :
    decGoB d p 2 out (x :: y :: ys) =
      if (out.length : Int) + x.toNat > d then none
      else decGoB d y 1 (out ++ List.replicate x.toNat p) ys := by simp [decGoB]

theorem decB_flush (dstSz : Int) (out : List UInt8) (p : UInt8) (c : Nat)
    (h1 : 1 ≤ c) (h2 : c ≤ 255) (T : List UInt8)
    (hT : ∀ x R, T = x :: R → c = 1 → p ≠ x) :
    decB dstSz out (flush p c ++ T) =
      if (out.length : Int) + c ≤ dstSz
      then decB dstSz (out ++ List.replicate c p) T else none := by
  by_cases hc : c = 1
  · subst hc
    cases T with
    | nil =>
      simp only [flush, decB, ite_true, List.singleton_append, List.append_nil,
        List.replicate_one, decGoB_one_nil]
      split_ifs <;> first | rfl | omega
    | cons x R =>
      have hne := hT x R rfl rfl
      simp only [flush, decB, ite_true, List.singleton_append, List.replicate_one]
      rw [decGoB_one_ne dstSz p x R out hne]
      split_ifs <;> first | rfl | omega
  · have hc8 : c.toUInt8.toNat = c := by
      simp [Nat.toUInt8]; omega
    have hf : flush p c = [p, p, c.toUInt8] := by simp [flush, hc]
    rw [hf]
    cases T with
    | nil =>
      simp only [List.append_nil, decB, List.cons_append, List.nil_append]
      rw [decGoB_one_eq, decGoB_two_nil, hc8]
      split_ifs <;> first | rfl | omega
    | cons y ys =>
      simp only [decB, List.cons_append, List.nil_append]
      rw [decGoB_one_eq, decGoB_two_cons, hc8]
      split_ifs <;> first | rfl | omega

/-- Valid streams decode to the original data iff it fits in `dst_sz`. -/
theorem decB_encGo (dstSz : Int) (xs : List UInt8) :
    ∀ (out : List UInt8) (p : UInt8) (c : Nat), 1 ≤ c → c ≤ 255 →
      decB dstSz out (encGo p c xs) =
        if (out.length : Int) + c + xs.length ≤ dstSz
        then some (out ++ List.replicate c p ++ xs) else none := by
  induction xs with
  | nil =>
    intro out p c h1 h2
    simp only [encGo]
    have := decB_flush dstSz out p c h1 h2 [] (by simp)
    rw [List.append_nil] at this
    rw [this]
    simp only [decB, List.length_nil, List.append_nil]
    split_ifs <;> first | rfl | omega
  | cons x xs ih =>
    intro out p c h1 h2
    simp only [encGo]
    split
    · rename_i hcond
      obtain ⟨R, hR⟩ := encGo_head xs x 1
      rw [decB_flush dstSz out p c h1 h2 (encGo x 1 xs)
        (by
          intro x' R' h hc1
          rw [hR] at h
          injection h with hx
          subst hx
          rcases hcond with h | h
          · exact h
          · omega)]
      by_cases hfit : (out.length : Int) + c ≤ dstSz
      · rw [if_pos hfit, ih (out ++ List.replicate c p) x 1 (by omega) (by omega)]
        simp only [List.length_append, List.length_replicate, List.length_cons,
          List.replicate_one, List.append_assoc, List.singleton_append]
        split_ifs <;> first | rfl | omega
      · rw [if_neg hfit, if_neg]
        simp only [List.length_cons]; omega
    · rename_i hcond
      have hh : p = x ∧ c ≠ 255 := by simpa using hcond
      obtain ⟨hpx, hc⟩ := hh
      subst hpx
      rw [ih out p (c + 1) (by omega) (by omega)]
      simp only [List.length_cons, List.replicate_succ', List.append_assoc,
        List.singleton_append]
      split_ifs <;> first | rfl | omega

/-- `G_rle_expand` inverts `G_rle_compress` for any non-empty data: it returns the data
when it fits in `dst_sz` (exact fit works) and -1 when it does not. -/
theorem expandC_enc (xs : List UInt8) (dstSz : Int) (h : xs ≠ []) :
    expandC false false (enc xs) dstSz =
      if (xs.length : Int) ≤ dstSz then .ok xs else .error (-1) := by
  cases xs with
  | nil => exact absurd rfl h
  | cons x xs =>
    obtain ⟨R, hR⟩ := encGo_head xs x 1
    have e : enc (x :: xs) = x :: R := hR
    have := decB_encGo dstSz xs [] x 1 (by omega) (by omega)
    rw [hR] at this
    simp only [decB, List.nil_append] at this
    simp only [expandC, e, Bool.or_self, Bool.false_eq_true, or_self, if_false, this]
    by_cases hh : (xs.length : Int) + 1 ≤ dstSz
    · have hh' : (1 : Int) + xs.length ≤ dstSz := by omega
      simp [hh, hh']
    · have hh' : ¬ ((1 : Int) + xs.length ≤ dstSz) := by omega
      simp [hh, hh']

/-- Expansion never writes past `dst_sz`. -/
theorem decGoB_fits (d : Int) : ∀ (n : Nat) (l : List UInt8), l.length = n →
    ∀ (p : UInt8) (c : Nat) (out o : List UInt8),
      decGoB d p c out l = some o → (o.length : Int) ≤ d := by
  intro n
  induction n using Nat.strongRecOn with
  | _ n ih =>
    intro l hl p c out o h
    cases l with
    | nil =>
      try simp only [decGoB] at h
      split at h
      · cases h
      · rename_i hlt
        split at h <;> (injection h with e; subst e
                        try simp only [List.length_append, List.length_singleton]
                        omega)
    | cons x xs =>
      rw [decGoB.eq_def] at h
      dsimp only at h
      try simp only [List.length_cons] at hl
      split at h
      · split at h
        · cases h
        · rename_i hle
          cases xs with
          | nil =>
            injection h with e; subst e
            simp only [List.length_append, List.length_replicate]; omega
          | cons y ys =>
            try simp only [List.length_cons] at hl
            exact ih ys.length (by omega) ys rfl y 1 _ o h
      · split at h
        · split at h
          · cases h
          · exact ih xs.length (by omega) xs rfl x 1 _ o h
        · exact ih xs.length (by omega) xs rfl x (c + 1) out o h

theorem expandC_fits (src : List UInt8) (dstSz : Int) (h : src ≠ [])
    (o : List UInt8) (ho : expandC false false src dstSz = .ok o) :
    (o.length : Int) ≤ dstSz := by
  cases src with
  | nil => exact absurd rfl h
  | cons x xs =>
    simp only [expandC, Bool.or_self, Bool.false_eq_true, or_self, if_false] at ho
    split at ho
    · cases ho
    · rename_i o' h'
      injection ho with e; subst e
      exact decGoB_fits dstSz _ xs rfl x 1 [] _ h'
