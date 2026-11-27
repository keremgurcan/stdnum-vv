# Draft issue for arthurdejong/python-stdnum

Submit at: https://github.com/arthurdejong/python-stdnum/issues/new
Patch to attach or open as a PR: `docs/upstream_iban_fix.patch`

---

**Title:** `iban.validate()` accepts non-numeric check digits and check digits 00, 01, 99

### Description

`iban.validate()` only checks positions 3-4 of an IBAN through the ISO 7064 Mod 97, 10
checksum. It never checks that the two check digits are numeric and between 02 and 98
(ISO 13616-1). As a result, `validate()` and `is_valid()` accept IBANs that no correct
issuer can produce and that banks will reject.

```python
>>> from stdnum import iban
>>> iban.validate('TR330006100519786457841326')   # correct
'TR330006100519786457841326'
>>> iban.validate('TRLY0006100519786457841326')   # letters as check digits
'TRLY0006100519786457841326'
>>> iban.validate('TR002092209500438690125807')   # correct check digits are 97
'TR002092209500438690125807'
>>> iban.validate('TR993891206410450301290596')   # correct check digits are 02
'TR993891206410450301290596'
```

Tested with python-stdnum 2.2 and current master (7ddf2ed).

### Cause

* **Letters:** `mod_97_10` converts letters to 10..35, so about 1 in 97 random letter pairs
  give a remainder of 1. For the BBAN above, 19 alphanumeric pairs pass (`C7`, `LY`, `MV`, ...).
* **00 / 01 / 99:** 97 ≡ 0, 98 ≡ 1 and 99 ≡ 2 (mod 97), so these values give the same
  remainder as the valid check digits 97, 98 and 02.

Commit e2a2774 ("Return check digits in 02-98 range for ISO 7064 Mod 97, 10") already makes
`calc_check_digits()` return only 02-98. `validate()` still accepts the other values.

### Proposed fix

The check runs after the country lookup, so the existing `iban.validate('0001')`
→ `InvalidComponent` test (#84) keeps passing:

```diff
     info = _ibandb.info(number)
     if not info[0][1]:
         raise InvalidComponent()
+    # the check digits must be numeric and in the range 02-98 (ISO 13616)
+    if not isdigits(number[2:4]):
+        raise InvalidFormat()
+    if not 2 <= int(number[2:4]) <= 98:
+        raise InvalidChecksum()
```

The attached patch also adds doctests to `tests/test_iban.doctest`. With the patch, the full
test suite passes: 405 passed, 9 skipped, 100 % branch coverage. The patch applies cleanly
to master.

I found this while building a verification and validation test suite for the library
(differential testing against an independent ISO 13616 implementation). Thank you for
maintaining python-stdnum!
