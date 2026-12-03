import Std.Tactic.BVDecide

/-!
Lean 4 model of the raster NULL bit packing in `lib/raster/null_val.c`:
`Rast__convert_01_flags`, `Rast__convert_flags_01`, `Rast__init_null_bits`,
`G__set_flags_from_01_random`, `Rast__check_null_bit`, and
`Rast__null_bitstream_size` (`lib/raster/alloc_cell.c`).

A stream packs one flag per bit, MSB first, `(n + 7) / 8` bytes, with zero padding bits.

Modelling choices:
- Bytes are `UInt8`. C's `(unsigned char)x << k` is computed in `int` and truncated when
  stored back into an `unsigned char`, which is exactly `UInt8` shifting for `k < 8`.
- The 0/1 input array is a function `z : Nat → UInt8` (the C `const char *`, cast to
  `unsigned char`). The functions only read `z c` for `c < n`.
- Every packer is `assemble g`: byte `i` is the OR of `g (8i+j) <<< (7-j)`. Packers differ
  only in the contribution `g c` of bit `c`. Faithfully, no `!= 0` normalisation happens,
  which is why a value other than 0 or 1 spreads over the neighbouring bits.
- `G_fatal_error` in `Rast__null_bitstream_size` (`cols <= 0`) is modelled by the `...C`
  wrappers (`convert01C`, `initBitsC`, `setFlagsC`), which return `none`. The core
  functions (`convert01`, `initBits`, `setFlags`) take `Nat` sizes and assume `> 0`.
- `size` is `(n + 7) / 8` on `Nat`; `sizeC_eq` shows the overflow-safe form now in C is equal.
  `col`, `n` are `Int` as in C (`int`). Other values are `Nat`: no `int` overflow is
  modelled. `counters_fit` states the range where the C loop counters do not overflow
  (`n + 7 <= INT_MAX`); proofs hold as stated for all `Nat`, so for `n` above that range
  they describe the mathematical intent, not the C behavior.

Proved (no `sorry`):
- `roundtrip`: `flagsTo01 (convert01 z n) = z` for `z` in {0,1}^n.
- `init_eq`: `initBits cols = convert01 (all ones) cols`.
- `setFlags_bit`: for 0/1 input the bits of `G__set_flags_from_01_random` inside `ncols`
  that change are exactly `col .. col+n-1`. `setFlags_padding` gives each padding bit
  exactly; `setFlags_padding_clean`: padding stays 0 if `col + n <= ncols`.
- Findings, as concrete theorems: `pack_non01` (a value other than 0/1 corrupts other
  flags), `setFlags_padding_dirty` (`col + n > ncols` sets padding bits, which breaks the
  documented `ncols`-bit contract; nothing reads them). Neither is reachable from in-tree
  callers.

The `bv_decide` proofs rely on its native-evaluation axioms, not only on the kernel.

Model check: the `main` below was run against the C functions extracted verbatim into
`lean/nullbits_harness` (ASan/UBSan) on random cases, see `lean/nullbits_harness/README.md`.
-/

namespace NullBits

/-- `Rast__null_bitstream_size` for `cols > 0`, as written in the C code (overflow-safe). -/
def sizeC (n : Nat) : Nat := n / 8 + (if n % 8 ≠ 0 then 1 else 0)

/-- The size used by the model: `(n + 7) / 8`. -/
def size (n : Nat) : Nat := (n + 7) / 8

theorem sizeC_eq (n : Nat) : sizeC n = size n := by unfold sizeC size; split <;> omega

/-- `INT_MAX`. -/
def intMax : Nat := 2 ^ 31 - 1

/-- Every counter of the loops (`count`, `(i + 1) * 8`) stays at most `8 * size n <= n + 7`,
so no `int` overflows when `n + 7 <= INT_MAX`. For `n` in `(INT_MAX - 7, INT_MAX]` the C
loops overflow `int` (undefined behavior); the proofs below do not cover that range. -/
theorem counters_fit (n : Nat) (h : n + 7 ≤ intMax) : 8 * size n ≤ intMax := by
  unfold size intMax at *; omega

/-- Byte `i` of a stream where bit `c` contributes `g c`, shifted to bit position `7 - c % 8`. -/
def assemble (g : Nat → UInt8) (i : Nat) : UInt8 :=
  (g (8*i) <<< 7) ||| (g (8*i+1) <<< 6) ||| (g (8*i+2) <<< 5) ||| (g (8*i+3) <<< 4) |||
  (g (8*i+4) <<< 3) ||| (g (8*i+5) <<< 2) ||| (g (8*i+6) <<< 1) ||| g (8*i+7)

def bitAt (b : UInt8) (j : Nat) : Bool := decide ((b &&& (0x80 >>> j.toUInt8)) ≠ 0)

/-- Bit `c` of a stream (the byte list); bytes past the end read as 0. -/
def streamBit (s : List UInt8) (c : Nat) : Bool := bitAt (s.getD (c / 8) 0) (c % 8)

/-- `Rast__check_null_bit` (for an in-range `c`). -/
def checkBit (flags : List UInt8) (c : Nat) : Bool := streamBit flags c

/-- `Rast__convert_01_flags`. -/
def convert01 (z : Nat → UInt8) (n : Nat) : List UInt8 :=
  (List.range (size n)).map (assemble fun c => if c < n then z c else 0)

/-- Element `c` of the output of `Rast__convert_flags_01`. -/
def flagsTo01 (flags : List UInt8) (c : Nat) : UInt8 :=
  if decide ((flags.getD (c / 8) 0 &&& (1 <<< (7 - c % 8).toUInt8)) ≠ 0) then 1 else 0

/-- `Rast__init_null_bits`. -/
def initBits (cols : Nat) : List UInt8 :=
  (List.range (size cols)).map fun i =>
    if (i + 1) * 8 ≤ cols then 255 else 255 <<< ((i + 1) * 8 - cols).toUInt8

/-- `Rast__init_null_bits`, including the fatal error of `Rast__null_bitstream_size`. -/
def initBitsC (cols : Int) : Option (List UInt8) :=
  if cols ≤ 0 then none else some (initBits cols.toNat)

/-- `Rast__convert_01_flags`, including the fatal error for `n <= 0`. -/
def convert01C (z : Nat → UInt8) (n : Int) : Option (List UInt8) :=
  if n ≤ 0 then none else some (convert01 z n.toNat)

/-- Contribution of bit `c` in `G__set_flags_from_01_random`. -/
def contrib (z : Nat → UInt8) (flags : List UInt8) (col n : Int) (ncols : Nat) (c : Nat) :
    UInt8 :=
  if col ≤ (c : Int) ∧ (c : Int) < col + n then z ((c : Int) - col).toNat
  else if c < ncols then (if checkBit flags c then 1 else 0)
  else 0

/-- `G__set_flags_from_01_random`: return value and resulting flags. -/
def setFlags (z : Nat → UInt8) (flags : List UInt8) (col n : Int) (ncols : Nat) :
    Nat × List UInt8 :=
  if col = 0 ∧ n = ncols then (0, convert01 z ncols)
  else (1, (List.range (size ncols)).map (assemble (contrib z flags col n ncols)))

/-- `G__set_flags_from_01_random`, including the fatal error for `ncols <= 0`: the early
branch calls `Rast__convert_01_flags` with `n = ncols`, the other calls
`Rast__null_bitstream_size ncols`, so both are fatal. -/
def setFlagsC (z : Nat → UInt8) (flags : List UInt8) (col n ncols : Int) :
    Option (Nat × List UInt8) :=
  if ncols ≤ 0 then none else some (setFlags z flags col n ncols.toNat)

/-! ### Bit-level lemmas -/

theorem assemble_bit (g : Nat → UInt8) (h : ∀ c, g c ≤ 1) (i j : Nat) (hj : j < 8) :
    bitAt (assemble g i) j = decide (g (8*i+j) = 1) := by
  have h0 := h (8*i); have h1 := h (8*i+1); have h2 := h (8*i+2); have h3 := h (8*i+3)
  have h4 := h (8*i+4); have h5 := h (8*i+5); have h6 := h (8*i+6); have h7 := h (8*i+7)
  unfold assemble bitAt
  have : j = 0 ∨ j = 1 ∨ j = 2 ∨ j = 3 ∨ j = 4 ∨ j = 5 ∨ j = 6 ∨ j = 7 := by omega
  rcases this with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> try simp only [Nat.add_zero]
  all_goals
    simp only [show Nat.toUInt8 0 = 0 from rfl, show Nat.toUInt8 1 = 1 from rfl,
      show Nat.toUInt8 2 = 2 from rfl, show Nat.toUInt8 3 = 3 from rfl,
      show Nat.toUInt8 4 = 4 from rfl, show Nat.toUInt8 5 = 5 from rfl,
      show Nat.toUInt8 6 = 6 from rfl, show Nat.toUInt8 7 = 7 from rfl]
    generalize g (8*i) = a0 at *; generalize g (8*i+1) = a1 at *
    generalize g (8*i+2) = a2 at *; generalize g (8*i+3) = a3 at *
    generalize g (8*i+4) = a4 at *; generalize g (8*i+5) = a5 at *
    generalize g (8*i+6) = a6 at *; generalize g (8*i+7) = a7 at *
    bv_decide

theorem getD_map_range {α : Type} [Inhabited α] (f : Nat → α) (m i : Nat) (h : i < m) :
    ((List.range m).map f).getD i default = f i := by
  simp [List.getD_eq_getElem?_getD, h]

/-- Bit `c < 8 * m` of the stream `map (assemble g) (range m)`. -/
theorem stream_bit (g : Nat → UInt8) (h : ∀ c, g c ≤ 1) (m c : Nat) (hc : c < 8 * m) :
    streamBit ((List.range m).map (assemble g)) c = decide (g c = 1) := by
  unfold streamBit
  have := getD_map_range (α := UInt8) (assemble g) m (c / 8) (by omega)
  have e : (default : UInt8) = 0 := rfl
  rw [e] at this
  rw [this, assemble_bit g h (c / 8) (c % 8) (by omega)]
  have : 8 * (c / 8) + c % 8 = c := by omega
  rw [this]

theorem le_one_cases (a : UInt8) (h : a ≤ 1) : a = 0 ∨ a = 1 := by revert h; bv_decide

/-! ### Round trip -/

theorem mask_eq (j : Nat) (hj : j < 8) :
    (1 : UInt8) <<< (7 - j).toUInt8 = 0x80 >>> j.toUInt8 := by
  have : j = 0 ∨ j = 1 ∨ j = 2 ∨ j = 3 ∨ j = 4 ∨ j = 5 ∨ j = 6 ∨ j = 7 := by omega
  rcases this with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> decide

/-- `Rast__convert_flags_01 (Rast__convert_01_flags z n) = z` for `z` in {0,1}^n. -/
theorem roundtrip (z : Nat → UInt8) (n : Nat) (hz : ∀ c, c < n → z c ≤ 1) :
    ∀ c, c < n → flagsTo01 (convert01 z n) c = z c := by
  intro c hc
  have hg : ∀ c, (if c < n then z c else 0) ≤ 1 := by
    intro c; by_cases h : c < n
    · simp only [h, ite_true]; exact hz c h
    · simp only [h, ite_false]; decide
  have hb := stream_bit _ hg (size n) c (by unfold size; omega)
  simp only [hc, ite_true] at hb
  unfold streamBit bitAt at hb
  unfold flagsTo01 convert01
  rw [mask_eq (c % 8) (by omega)]
  rw [hb]
  rcases le_one_cases _ (hz c hc) with h | h <;> simp [h]

/-! ### `init_null_bits` -/

theorem init_byte (cols i : Nat) (hi : i < size cols) :
    (if (i + 1) * 8 ≤ cols then (255 : UInt8) else 255 <<< ((i + 1) * 8 - cols).toUInt8) =
    assemble (fun c => if c < cols then 1 else 0) i := by
  unfold size at hi
  by_cases h : (i + 1) * 8 ≤ cols
  · simp only [h, ↓reduceIte]
    unfold assemble
    simp only [show 8*i < cols by omega, show 8*i+1 < cols by omega,
      show 8*i+2 < cols by omega, show 8*i+3 < cols by omega, show 8*i+4 < cols by omega,
      show 8*i+5 < cols by omega, show 8*i+6 < cols by omega, show 8*i+7 < cols by omega,
      ite_true]
    decide
  · simp only [h, ↓reduceIte]
    obtain ⟨r, hr⟩ : ∃ r, cols = 8 * i + r := ⟨cols - 8 * i, by omega⟩
    have hr' : r = 1 ∨ r = 2 ∨ r = 3 ∨ r = 4 ∨ r = 5 ∨ r = 6 ∨ r = 7 := by omega
    subst hr
    unfold assemble
    rcases hr' with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;>
      simp only [show (i + 1) * 8 - (8 * i + 1) = 7 by omega,
        show (i + 1) * 8 - (8 * i + 2) = 6 by omega,
        show (i + 1) * 8 - (8 * i + 3) = 5 by omega,
        show (i + 1) * 8 - (8 * i + 4) = 4 by omega,
        show (i + 1) * 8 - (8 * i + 5) = 3 by omega,
        show (i + 1) * 8 - (8 * i + 6) = 2 by omega,
        show (i + 1) * 8 - (8 * i + 7) = 1 by omega] <;>
      simp (config := {decide := true}) [Nat.add_lt_add_iff_left] <;> decide

/-- `Rast__init_null_bits cols` is `Rast__convert_01_flags` of all ones. -/
theorem init_eq (cols : Nat) : initBits cols = convert01 (fun _ => 1) cols := by
  unfold initBits convert01
  apply List.map_congr_left
  intro i hi
  have := init_byte cols i (List.mem_range.mp hi)
  simpa using this

/-! ### `G__set_flags_from_01_random` -/

theorem contrib_le (z : Nat → UInt8) (flags : List UInt8) (col n : Int) (ncols : Nat)
    (hz : ∀ j : Nat, (j : Int) < n → z j ≤ 1) (c : Nat) :
    contrib z flags col n ncols c ≤ 1 := by
  unfold contrib
  by_cases h : col ≤ (c : Int) ∧ (c : Int) < col + n
  · simp only [h, and_self, ite_true]
    exact hz _ (by omega)
  · simp only [h, ite_false]
    by_cases h2 : c < ncols
    · simp only [h2, ite_true]; split <;> decide
    · simp only [h2, ite_false]; decide

/-- Bits of the result inside `ncols`. Changed bits are exactly those in `col .. col+n-1`. -/
theorem setFlags_bit (z : Nat → UInt8) (flags : List UInt8) (col n : Int) (ncols : Nat)
    (hz : ∀ j : Nat, (j : Int) < n → z j ≤ 1) (c : Nat) (hc : c < ncols) :
    streamBit (setFlags z flags col n ncols).2 c =
      (if col ≤ (c : Int) ∧ (c : Int) < col + n then decide (z ((c : Int) - col).toNat = 1)
       else streamBit flags c) := by
  unfold setFlags
  by_cases h0 : col = 0 ∧ n = ncols
  · obtain ⟨rfl, rfl⟩ := h0
    simp only [and_self, ite_true]
    unfold convert01
    have hg : ∀ c, (if c < ncols then z c else 0) ≤ 1 := by
      intro c; by_cases h : c < ncols
      · simp only [h, ite_true]; exact hz c (by omega)
      · simp only [h, ite_false]; decide
    rw [stream_bit _ hg _ c (by unfold size; omega)]
    simp [hc]
  · simp only [h0, ite_false]
    rw [stream_bit _ (contrib_le z flags col n ncols hz) _ c (by unfold size; omega)]
    unfold contrib
    by_cases h : col ≤ (c : Int) ∧ (c : Int) < col + n
    · simp [h]
    · simp only [h, ite_false, hc, ite_true]
      unfold checkBit
      split <;> simp_all

/-- Padding bits (`ncols <= c < 8 * size`): set only by a value written there. -/
theorem setFlags_padding (z : Nat → UInt8) (flags : List UInt8) (col n : Int) (ncols : Nat)
    (hz : ∀ j : Nat, (j : Int) < n → z j ≤ 1) (c : Nat) (hc1 : ncols ≤ c)
    (hc2 : c < 8 * size ncols) :
    streamBit (setFlags z flags col n ncols).2 c =
      decide (col ≤ (c : Int) ∧ (c : Int) < col + n ∧ z ((c : Int) - col).toNat = 1) := by
  unfold setFlags
  by_cases h0 : col = 0 ∧ n = ncols
  · obtain ⟨rfl, rfl⟩ := h0
    simp only [and_self, ite_true]
    unfold convert01
    have hg : ∀ c, (if c < ncols then z c else 0) ≤ 1 := by
      intro c; by_cases h : c < ncols
      · simp only [h, ite_true]; exact hz c (by omega)
      · simp only [h, ite_false]; decide
    rw [stream_bit _ hg _ c hc2]
    have h1 : ¬ c < ncols := by omega
    have h2 : ¬ (0 ≤ (c : Int) ∧ (c : Int) < 0 + (ncols : Int)) := by omega
    simp [h1]
  · simp only [h0, ite_false]
    rw [stream_bit _ (contrib_le z flags col n ncols hz) _ c hc2]
    unfold contrib
    have : ¬ c < ncols := by omega
    by_cases h : col ≤ (c : Int) ∧ (c : Int) < col + n
    · simp [h]
    · simp [h, this]
      intro h1 h2; exact absurd ⟨h1, h2⟩ h

/-- With the range inside `ncols`, padding bits stay clean. -/
theorem setFlags_padding_clean (z : Nat → UInt8) (flags : List UInt8) (col n : Int)
    (ncols : Nat) (hz : ∀ j : Nat, (j : Int) < n → z j ≤ 1) (hin : col + n ≤ ncols)
    (c : Nat) (hc1 : ncols ≤ c) (hc2 : c < 8 * size ncols) :
    streamBit (setFlags z flags col n ncols).2 c = false := by
  rw [setFlags_padding z flags col n ncols hz c hc1 hc2]
  simp only [decide_eq_false_iff_not]
  omega

/-! ### Bugs -/

/-- Bug 1: `convert01` does not normalise. `[0, 2, 1]` packs to `0xA0`, which unpacks as
`[1, 0, 1]`: the `2` landed in the bit of the preceding element. -/
theorem pack_non01 :
    convert01 (fun c => [0, 2, 1].getD c 0) 3 = [0xA0] ∧
    (List.range 3).map (flagsTo01 [0xA0]) = [1, 0, 1] := by decide

/-- A value of 255 in the last slot of a byte sets all eight bits. -/
theorem pack_255 : convert01 (fun c => if c = 7 then 255 else 0) 8 = [0xFF] := by decide

/-- Bug 2: `col + n > ncols` writes padding bits. With `ncols = 3`, `col = 1`, `n = 4`,
and all-ones input, bits 3 and 4 (padding) become 1. -/
theorem setFlags_padding_dirty :
    (setFlags (fun _ => 1) [0] 1 4 3).2 = [0x78] ∧
    streamBit (setFlags (fun _ => 1) [0] 1 4 3).2 3 = true := by decide

/-! ### Differential test driver

`lean --run lean/NullBits.lean < cases` reads the case format of
`lean/nullbits_harness/harness.c` and prints the same lines. -/

def hex2 (b : UInt8) : String :=
  let d := "0123456789abcdef".toList
  String.ofList [d[(b.toNat / 16)]!, d[(b.toNat % 16)]!]

def hexs (l : List UInt8) : String := String.join (l.map hex2)

def toByte (i : Int) : UInt8 := UInt8.ofNat (i % 256).toNat

def runCase (ws : List String) : String :=
  match ws with
  | "P" :: n :: rest =>
    let n := n.toInt!
    let zs := (rest.map fun s => toByte s.toInt!).toArray
    let z := fun c => zs.getD c 0
    match convert01C z n with
    | none => "FATAL"
    | some f =>
      hexs f ++ " " ++ String.join ((List.range n.toNat).map fun c => toString (flagsTo01 f c))
  | "I" :: c :: _ =>
    match initBitsC c.toInt! with
    | none => "FATAL"
    | some l => hexs l
  | "S" :: ncols :: col :: n :: rest =>
    let ncols := ncols.toInt!
    let col := col.toInt!
    let n := n.toInt!
    let sz := size ncols.toNat
    let fs := (rest.take sz).map fun s => (s.toList.foldl (fun (a : Nat) (ch : Char) =>
      a * 16 + (if ch.isDigit then ch.toNat - 48 else ch.toNat - 87)) 0).toUInt8
    let zs := ((rest.drop sz).map fun s => toByte s.toInt!).toArray
    match setFlagsC (fun c => zs.getD c 0) fs col n ncols with
    | none => "FATAL"
    | some (r, o) => toString r ++ " " ++ hexs o
  | _ => "BAD"

partial def loop (h : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  let ws := (line.trimAscii.toString.splitOn " ").filter (· ≠ "")
  if !ws.isEmpty then IO.println (runCase ws)
  loop h

end NullBits

def main : IO Unit := do
  NullBits.loop (← IO.getStdin)
