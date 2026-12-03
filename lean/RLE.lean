/-!
Lean 4 model of the modified RLE codec in `lib/gis/cmprrle.c`.

Input `ABBCCC` is encoded as `ABB2CC3`: a single byte is stored literally, a run
of two or more is the byte twice followed by a count byte, runs are capped at 255.

The model ignores `dst_sz` and `int` limits (the destination is unbounded).
`dec` mirrors the C state machine in `G_rle_expand` (`prev`, `cnt`), including
its behavior on a stream that ends right after a doubled byte.

Proved (Lean 4.36, no `sorry`): `dec_enc` (decoding inverts encoding for every
input) and `enc_length_le` (the output never exceeds `G_rle_compress_bound`).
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
