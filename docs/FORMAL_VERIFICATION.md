# Formal Verification (hand proofs)

These proofs show that the implementation matches the specification for
*all* inputs, which testing alone cannot do. Each theorem is also checked
empirically by a property-based test (named in brackets).

Notation: a TCKN is `d1 d2 ... d11`; `O = d1+d3+d5+d7+d9`, `E = d2+d4+d6+d8`.
All congruences are modulo 10 unless stated otherwise.

## Theorem 1 - stdnum's TCKN formula equals the NVI specification

*Specification (NVI):* `d10 = (7*O - E) mod 10`, `d11 = (d1 + ... + d10) mod 10`.

*Implementation (`tckimlik.calc_check_digits`):*
`check1 = (10 - sum(w_i * d_i)) mod 10` with weights `w = (3,1,3,1,3,1,3,1,3)`,
`check2 = (check1 + d1 + ... + d9) mod 10`.

*Proof.* `sum(w_i * d_i) = 3*O + E`. Since `7 = -3 (mod 10)`,
`7*O - E = -3*O - E = -(3*O + E) = 10 - (3*O + E) (mod 10)`, so `check1 = d10`.
Python's `%` always returns a value in 0..9 for a positive modulus, so no negative
remainder can occur. Substituting `d10 = check1` gives `check2 = d11`. ∎
[`test_p1_tckn_check_digits_agree_with_oracle`]

## Theorem 2 - the last digit of every valid TCKN is even

*Proof.* `d11 = d10 + O + E = -(3*O + E) + O + E = -2*O (mod 10)`, and `-2*O mod 10`
is always even. ∎ Consequence: half of all 11-digit strings can be rejected from the
last digit alone. [`test_p5_tckn_last_digit_is_even`,
`test_p5_numbers_with_odd_last_digit_are_never_valid`]

## Theorem 3 - undetected adjacent transpositions in TCKN

Swap two adjacent different digits `a, b` at positions `j, j+1` with `j+1 <= 10`.

* The digit sum `d1 + ... + d10` is unchanged, so the `d11` equation still holds.
* For `j+1 <= 9`, one of the two positions has weight 3 and the other weight 1, so
  `3*O + E` changes by `±(3a + b - 3b - a) = ±2(a - b)`.
* For `j = 9` (swap of `d9` and `d10`), the new `d10' = d9 = a` must equal
  `-(3*(O - a + b) + E) = d10 + 3a - 3b = b + 3a - 3b`, i.e. `2(a - b) = 0`.

In both cases the error is undetected **iff `2(a - b) = 0 (mod 10)`, i.e. `|a - b| = 5`**.
A swap of `d10` and `d11` is always detected (it would require `d10 = d11`).
Our first hypothesis covered only positions 1-9; the exhaustive measurement refuted it
(incident R-01). Measured transposition detection rate: **≈ 90 %**.
[`test_tckn_error_detection` asserts the exact predicted set]

## Theorem 4 - correctly generated IBAN check digits are always in 02..98

`calc_check_digits` returns `98 - r` with `r = (N * 100) mod 97 ∈ {0, ..., 96}`,
hence the result is in `{2, ..., 98}`. ∎
So an IBAN with check digits 00, 01 or 99 can never be produced by a correct issuer;
accepting it (INC-02) is a defect, not a tolerated variant.
[`test_mod97_calc_check_digits_range`]

## Theorem 5 - stdnum's VKN formula equals the GIB specification

GIB iterates `k = 1..9` from the left with power `p = 10 - k`. stdnum iterates
`reversed(number[:9])` with `i = 1..9`, so the digit at left index `k` gets
`i = 10 - k = p`. Both compute `t = (d + p) mod 10`, `u = (t * 2^p) mod 9` replaced
by 9 when `t != 0` and `u = 0` (stdnum: `... % 9 or 9` inside `if c1:`), and add
nothing when `t = 0`. Finally `(10 - S) mod 10 = (10 - S mod 10) mod 10`. ∎
[`test_p1_vkn_check_digit_agrees_with_oracle`]

## Theorem 6 - single digit substitutions are always detected

* TCKN: changing `d_j` by `δ ≠ 0` changes `3*O + E` by `3δ` or `δ`; since
  `gcd(3, 10) = 1`, neither is `0 (mod 10)`. Changing `d10` or `d11` directly breaks
  its own equation.
* MOD 97-10: changing one decimal digit at place `10^k` by `δ` changes `N` by
  `δ * 10^k`; 97 is prime and divides neither `δ` (|δ| ≤ 9) nor `10^k`. ∎
  This does **not** hold for a letter replaced by a digit (a letter expands to two
  decimal digits) - observation OBS-01 / incident R-02.
[`test_p3_*`, `test_*_error_detection`]
