# Mutation testing report

System under test: python-stdnum 2.2. Runtime: 81 s.
Tests used (pytest -m): `structural`

| Module | Mutants | Killed | Timeout | Error (excluded) | Survived | Score |
|---|---:|---:|---:|---:|---:|---:|
| `stdnum.tr.tckimlik` | 40 | 39 | 0 | 0 | 1 | 97.5 % |
| `stdnum.tr.vkn` | 36 | 31 | 0 | 0 | 5 | 86.1 % |
| `stdnum.iso7064.mod_97_10` | 18 | 17 | 0 | 0 | 1 | 94.4 % |
| `stdnum.iban` | 54 | 48 | 0 | 1 | 5 | 90.6 % |
| **Total** | 148 | | | 1 | 12 | **91.8 %** |

## Surviving mutants

Each survivor is either an *equivalent mutant* (same behaviour as the
original for every input) or a gap in the test suite.

| Module | # | Line | Operator | Change | Source line |
|---|---:|---:|---|---|---|
| `stdnum.tr.tckimlik` | 0 | 54 | CRP | `'https://tckimlik.nvi.gov.tr/Service/KPSPublic.asmx?WSDL' -> ''` | `tckimlik_wsdl = 'https://tckimlik.nvi.gov.tr/Service/KPSPublic.asmx?WSDL'` |
| `stdnum.tr.vkn` | 2 | 58 | CRP | `9 -> 10` | `for i, n in enumerate(reversed(number[:9]), 1):` |
| `stdnum.tr.vkn` | 3 | 58 | CRP | `9 -> 8` | `for i, n in enumerate(reversed(number[:9]), 1):` |
| `stdnum.tr.vkn` | 12 | 61 | AOR | `Pow -> Mult` | `c2 = (c1 * (2 ** i)) % 9 or 9` |
| `stdnum.tr.vkn` | 32 | 74 | CRP | `1 -> 2` | `if calc_check_digit(number) != number[-1]:` |
| `stdnum.tr.vkn` | 33 | 74 | CRP | `1 -> 0` | `if calc_check_digit(number) != number[-1]:` |
| `stdnum.iso7064.mod_97_10` | 1 | 45 | CRP | `36 -> 35` | `str(int(x, 36)) for x in number)` |
| `stdnum.iban` | 2 | 70 | CRP | `' -.' -> ''` | `return clean(number, ' -.').strip().upper()` |
| `stdnum.iban` | 43 | 114 | SDL | `raise -> pass` | `raise InvalidFormat()` |
| `stdnum.iban` | 46 | 132 | CRP | `' ' -> ''` | `def format(number: str, separator: str = ' ') -> str:` |
| `stdnum.iban` | 47 | 135 | CRP | `4 -> 5` | `return separator.join(number[i:i + 4] for i in range(0, len(number), 4))` |
| `stdnum.iban` | 52 | 135 | CRP | `4 -> 5` | `return separator.join(number[i:i + 4] for i in range(0, len(number), 4))` |
