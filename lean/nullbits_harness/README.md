# NullBits differential-test harness

`extracted.inc` holds verbatim copies of the functions from `lib/raster/null_val.c`.
`harness.c` stubs `G_fatal_error` and the size helper and reads cases from stdin.
`fuzz.py` generates random cases (including non-0/1 bytes, negative or out-of-range
`col`, `n` past `ncols`, negative `n`, and `n`/`ncols`/`cols` <= 0, which the C reports as a
fatal error) and compares the C output with a Python
model. `lean --run lean/NullBits.lean < cases.txt` runs the Lean model on the same cases.

    gcc -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -o harness harness.c
    python3 fuzz.py 1        # writes cases.txt and c_out.txt
    (cd .. && lean --run NullBits.lean < nullbits_harness/cases.txt) | cmp - c_out.txt

Result: 4 seeds x 40000 cases (about 2000 fatal-error cases each), C == Python == Lean, no sanitizer reports.

## Large `cols` (Int32 model)

`J cols` runs the real `Rast__init_null_bits` and prints the size and the last two bytes.
It overflows `int` for `cols > INT_MAX - 7`, so build it without the UB sanitizer:

    gcc -O0 -fwrapv -o harness_wrap harness.c
    (cd .. && lean --run NullBits.lean < nullbits_harness/j_cases.txt) | cmp - <(./harness_wrap < j_cases.txt)

C under `-fwrapv` and the Lean `Int32` model agree on 341 cases near `INT_MAX`; gcc -O2 gave
the same output. Result: for `cols` in `INT_MAX - 6 .. INT_MAX` with `cols % 8 != 0` the
last byte is `0xFF`, so padding bits are set (for `cols = INT_MAX`, `0xFF` instead of `0xFE`).
This is undefined behavior in C, so other compilers may differ.

## Findings

Independent review conclusion: no bug is reachable from in-tree callers. The only C change is the overflow-safe `Rast__null_bitstream_size` (finding 3).

1. Packers do not normalise. `Rast__convert_01_flags` and `G__set_flags_from_01_random`
   OR `(unsigned char)zero_ones[i] << k`; `{0,2,1}` packs to `0xA0` and reads back as
   `{1,0,1}`. `Rast__convert_flags_01` does normalise. Reproducer: `repro.c`.
   Caller check: the only caller of `Rast__convert_01_flags` is `put_null_value_row`
   (`lib/raster/put_row.c`), whose buffer is zeroed and set only to the literal `1`.
   So the bug is latent, not reachable in the tree.
2. `G__set_flags_from_01_random` with `col + n > ncols` sets padding bits. It does not
   read `zero_ones` past `n` (all indices are `< n`); the suspected over-read was not
   confirmed, but the caller's array must hold `n` values, not `ncols - col`.
   It has no callers and no header declaration; `Rast__convert_flags_01` has no callers either.
3. `Rast__null_bitstream_size` overflowed (fixed in `lib/raster/alloc_cell.c`; the harness uses the fixed form) `int` for `cols >= INT_MAX - 6` (undefined
   behaviour). Not realistic: other row-buffer arithmetic overflows far earlier. An
   overflow-safe form would be `cols / 8 + (cols % 8 != 0)`. Its message also says
   "negative" for `cols == 0`. Not modelled in Lean.
4. The comment "otherwise keep this bit the same as it was" in
   `G__set_flags_from_01_random` is wrong for padding bits: they are cleared.
