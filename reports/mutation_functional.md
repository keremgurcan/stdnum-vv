# Mutation testing report

System under test: python-stdnum 2.2. Runtime: 82 s.
Tests used (pytest -m): `functional`

| Module | Mutants | Killed | Timeout | Error (excluded) | Survived | Score |
|---|---:|---:|---:|---:|---:|---:|
| `stdnum.tr.tckimlik` | 40 | 39 | 0 | 0 | 1 | 97.5 % |
| `stdnum.tr.vkn` | 36 | 36 | 0 | 0 | 0 | 100.0 % |
| `stdnum.iso7064.mod_97_10` | 18 | 17 | 0 | 0 | 1 | 94.4 % |
| `stdnum.iban` | 54 | 53 | 0 | 1 | 0 | 100.0 % |
| **Total** | 148 | | | 1 | 2 | **98.6 %** |

## Surviving mutants

Each survivor is either an *equivalent mutant* (same behaviour as the
original for every input) or a gap in the test suite.

| Module | # | Line | Operator | Change | Source line |
|---|---:|---:|---|---|---|
| `stdnum.tr.tckimlik` | 0 | 54 | CRP | `'https://tckimlik.nvi.gov.tr/Service/KPSPublic.asmx?WSDL' -> ''` | `tckimlik_wsdl = 'https://tckimlik.nvi.gov.tr/Service/KPSPublic.asmx?WSDL'` |
| `stdnum.iso7064.mod_97_10` | 1 | 45 | CRP | `36 -> 35` | `str(int(x, 36)) for x in number)` |
