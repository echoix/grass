import Cslib.Computability.Automata.DA.Transducer

/-!
The RLE codec of `lib/gis/cmprrle.c` modelled with cslib's `SubsequentialTransducer`
(`Cslib.Computability.Automata.DA.Transducer`) instead of hand-written loops.

Both directions are finite-state machines that emit a word per input byte:

* the decoder (`G_rle_expand`) has the states `idle` (start, or just after a count
  byte), `one b` (a single `b` seen) and `two b` (`bb` seen, a count byte comes next);
* the encoder (`G_rle_compress`) has the pending run `(b, count)` as its state and
  emits it when the run ends.

cslib's `evalFrom` already concatenates the emitted words, so the accumulator lemma
needed in `RLE.lean` (`decGo_acc`, with its strong induction) disappears.

Scope: the unbounded-destination core of `RLE.lean` (round trip, size bound, truncated
input). The `dst_sz` checks and error codes are not modelled here, because a transducer
is total and cannot fail part way.
-/

open Cslib.Automata

namespace RLECslib

/-- Output for a finished run of `c` copies of `b`. -/
def flush (b : UInt8) (c : Nat) : List UInt8 :=
  if c = 1 then [b] else [b, b, c.toUInt8]

/-- `G_rle_compress`: the state is the pending run, `none` before the first byte. -/
def encoder : SubsequentialTransducer (Option (UInt8 × Nat)) UInt8 UInt8 where
  tr := fun
    | none, x => some (x, 1)
    | some (p, c), x => if p ≠ x ∨ c = 255 then some (x, 1) else some (p, c + 1)
  start := none
  emit := fun
    | none, _ => []
    | some (p, c), x => if p ≠ x ∨ c = 255 then flush p c else []
  finalOut := fun
    | none => []
    | some (p, c) => flush p c

inductive DS where
  | idle
  | one (b : UInt8)
  | two (b : UInt8)

/-- `G_rle_expand`. -/
def decoder : SubsequentialTransducer DS UInt8 UInt8 where
  tr := fun
    | .idle, y => .one y
    | .one b, y => if y = b then .two b else .one y
    | .two _, _ => .idle
  start := .idle
  emit := fun
    | .idle, _ => []
    | .one b, y => if y = b then [] else [b]
    | .two b, c => List.replicate c.toNat b
  finalOut := fun
    | .idle => []
    | .one b => [b]
    | .two _ => []

/-! Equations of the two machines. Stating them once keeps `simp` from unfolding the
structure literals. -/

@[simp] theorem encoder_tr_none (x : UInt8) : encoder.tr none x = some (x, 1) := rfl
@[simp] theorem encoder_tr_some (p : UInt8) (c : Nat) (x : UInt8) :
    encoder.tr (some (p, c)) x = if p ≠ x ∨ c = 255 then some (x, 1) else some (p, c + 1) := rfl
@[simp] theorem encoder_emit_none (x : UInt8) : encoder.emit none x = [] := rfl
@[simp] theorem encoder_emit_some (p : UInt8) (c : Nat) (x : UInt8) :
    encoder.emit (some (p, c)) x = if p ≠ x ∨ c = 255 then flush p c else [] := rfl
@[simp] theorem encoder_final_none : encoder.finalOut none = [] := rfl
@[simp] theorem encoder_final_some (p : UInt8) (c : Nat) :
    encoder.finalOut (some (p, c)) = flush p c := rfl

@[simp] theorem decoder_tr_idle (y : UInt8) : decoder.tr .idle y = .one y := rfl
@[simp] theorem decoder_tr_one (b y : UInt8) :
    decoder.tr (.one b) y = if y = b then .two b else .one y := rfl
@[simp] theorem decoder_tr_two (b y : UInt8) : decoder.tr (.two b) y = .idle := rfl
@[simp] theorem decoder_emit_idle (y : UInt8) : decoder.emit .idle y = [] := rfl
@[simp] theorem decoder_emit_one (b y : UInt8) :
    decoder.emit (.one b) y = if y = b then [] else [b] := rfl
@[simp] theorem decoder_emit_two (b c : UInt8) :
    decoder.emit (.two b) c = List.replicate c.toNat b := rfl
@[simp] theorem decoder_final_idle : decoder.finalOut .idle = [] := rfl
@[simp] theorem decoder_final_one (b : UInt8) : decoder.finalOut (.one b) = [b] := rfl
@[simp] theorem decoder_final_two (b : UInt8) : decoder.finalOut (.two b) = [] := rfl

abbrev enc := encoder.eval
abbrev dec := decoder.eval

example : enc [65, 66, 66, 67, 67, 67] = [65, 66, 66, 2, 67, 67, 3] := by decide

/-- A truncated stream (`AA` without a count byte) is accepted and the pair dropped, as
the C code does. -/
example : dec [65, 65] = [] := by decide

theorem enc_head (xs : List UInt8) :
    ∀ (p : UInt8) (c : Nat), ∃ R, encoder.evalFrom (some (p, c)) xs = p :: R := by
  induction xs with
  | nil => intro p c; simp only [SubsequentialTransducer.evalFrom, encoder_final_some, flush]; split <;> simp
  | cons x xs ih =>
    intro p c
    simp only [SubsequentialTransducer.evalFrom, encoder_tr_some, encoder_emit_some]
    split
    · simp only [flush]; split <;> simp
    · simpa using ih p (c + 1)

/-- After a flushed run the decoder is back in `idle`. -/
theorem dec_flush (p : UInt8) (c : Nat) (h1 : 1 ≤ c) (h2 : c ≤ 255) (T : List UInt8)
    (hT : ∀ x R, T = x :: R → c = 1 → p ≠ x) :
    decoder.evalFrom .idle (flush p c ++ T) =
      List.replicate c p ++ decoder.evalFrom .idle T := by
  by_cases hc : c = 1
  · subst hc
    cases T with
    | nil => simp [flush]
    | cons x R =>
      have hne : ¬ x = p := fun h => hT x R rfl rfl h.symm
      simp [flush, hne]
  · have hc8 : c.toUInt8.toNat = c := by simp [Nat.toUInt8]; omega
    simp [flush, hc, hc8]

theorem dec_encFrom (xs : List UInt8) :
    ∀ (p : UInt8) (c : Nat), 1 ≤ c → c ≤ 255 →
      decoder.evalFrom .idle (encoder.evalFrom (some (p, c)) xs) = List.replicate c p ++ xs := by
  induction xs with
  | nil =>
    intro p c h1 h2
    simpa using dec_flush p c h1 h2 [] (by simp)
  | cons x xs ih =>
    intro p c h1 h2
    simp only [SubsequentialTransducer.evalFrom, encoder_tr_some, encoder_emit_some]
    split
    · rename_i hcond
      obtain ⟨R, hR⟩ := enc_head xs x 1
      rw [dec_flush p c h1 h2 _ (by
        intro x' R' h hc1
        have h' : encoder.evalFrom (some (x, 1)) xs = x' :: R' := h
        rw [hR] at h'
        injection h' with hx
        subst hx
        rcases hcond with h | h
        · exact h
        · omega)]
      have := ih x 1 (by omega) (by omega)
      rw [this]; simp
    · rename_i hcond
      have hh : p = x ∧ c ≠ 255 := by simpa using hcond
      obtain ⟨rfl, hc⟩ := hh
      have := ih p (c + 1) (by omega) (by omega)
      simp [this, List.replicate_succ']

/-- Decoding inverts encoding. -/
theorem dec_enc (xs : List UInt8) : dec (enc xs) = xs := by
  cases xs with
  | nil => simp [enc, dec, SubsequentialTransducer.eval, encoder, decoder]
  | cons x xs =>
    have := dec_encFrom xs x 1 (by omega) (by omega)
    simpa [enc, dec, SubsequentialTransducer.eval, encoder, decoder] using this

/-- `G_rle_compress_bound`. -/
def bound (n : Nat) : Nat := (n / 2) * 3 + n % 2

theorem enc_length_from (xs : List UInt8) :
    ∀ (p : UInt8) (c : Nat), 1 ≤ c → c ≤ 255 →
      (encoder.evalFrom (some (p, c)) xs).length ≤ bound (c + xs.length) := by
  induction xs with
  | nil =>
    intro p c h1 h2
    simp only [SubsequentialTransducer.evalFrom, encoder_final_some, flush, bound]
    split <;> simp <;> omega
  | cons x xs ih =>
    intro p c h1 h2
    simp only [SubsequentialTransducer.evalFrom, encoder_tr_some, encoder_emit_some,
      List.length_cons]
    split
    · have hf : (flush p c).length ≤ bound c := by
        unfold flush bound; split <;> simp <;> omega
      have := ih x 1 (by omega) (by omega)
      simp only [List.length_append]
      unfold bound at *
      omega
    · rename_i hcond
      have hc : c ≠ 255 := fun h => hcond (Or.inr h)
      have := ih p (c + 1) (by omega) (by omega)
      simp only [List.nil_append]
      unfold bound at *
      omega

/-- The compressed size never exceeds `G_rle_compress_bound`. -/
theorem enc_length_le (xs : List UInt8) : (enc xs).length ≤ bound xs.length := by
  cases xs with
  | nil => simp [enc, encoder, bound]
  | cons x xs =>
    have := enc_length_from xs x 1 (by omega) (by omega)
    simpa [enc, SubsequentialTransducer.eval, encoder, List.length_cons, Nat.add_comm] using this

end RLECslib
