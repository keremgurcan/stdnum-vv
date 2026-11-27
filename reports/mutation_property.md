# Mutation testing report

System under test: python-stdnum 2.2. Runtime: 141 s.
Tests used (pytest -m): `property`

| Module | Mutants | Killed | Timeout | Error (excluded) | Survived | Score |
|---|---:|---:|---:|---:|---:|---:|
| `stdnum.tr.tckimlik` | 40 | 38 | 0 | 0 | 2 | 95.0 % |
| `stdnum.tr.vkn` | 36 | 35 | 0 | 0 | 1 | 97.2 % |
| `stdnum.iso7064.mod_97_10` | 18 | 18 | 0 | 0 | 0 | 100.0 % |
| `stdnum.iban` | 54 | 44 | 0 | 1 | 9 | 83.0 % |
| **Total** | 148 | | | 1 | 12 | **91.8 %** |

## Surviving mutants

Each survivor is either an *equivalent mutant* (same behaviour as the
original for every input) or a gap in the test suite.

| Module | # | Line | Operator | Change | Source line |
|---|---:|---:|---|---|---|
| `stdnum.tr.tckimlik` | 0 | 54 | CRP | `'https://tckimlik.nvi.gov.tr/Service/KPSPublic.asmx?WSDL' -> ''` | `tckimlik_wsdl = 'https://tckimlik.nvi.gov.tr/Service/KPSPublic.asmx?WSDL'` |
| `stdnum.tr.tckimlik` | 28 | 77 | CRP | `'0' -> ''` | `if not isdigits(number) or number[0] == '0':` |
| `stdnum.tr.vkn` | 27 | 71 | SDL | `raise -> pass` | `raise InvalidFormat()` |
| `stdnum.iban` | 9 | 86 | CRP | `'a' -> ''` | `'a': '[A-Z]',` |
| `stdnum.iban` | 12 | 86 | CRP | `'[A-Z]' -> ''` | `'a': '[A-Z]',` |
| `stdnum.iban` | 23 | 97 | CRP | `'iban' -> ''` | `_country_modules[cc] = get_cc_module(cc, 'iban')` |
| `stdnum.iban` | 32 | 109 | CRP | `1 -> 0` | `if not info[0][1]:` |
| `stdnum.iban` | 34 | 110 | SDL | `raise -> pass` | `raise InvalidComponent()` |
| `stdnum.iban` | 43 | 114 | SDL | `raise -> pass` | `raise InvalidFormat()` |
| `stdnum.iban` | 44 | 117 | CRP | `2 -> 3` | `module = _get_cc_module(number[:2])` |
| `stdnum.iban` | 45 | 117 | CRP | `2 -> 1` | `module = _get_cc_module(number[:2])` |
| `stdnum.iban` | 46 | 132 | CRP | `' ' -> ''` | `def format(number: str, separator: str = ' ') -> str:` |
