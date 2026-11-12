# Third-party notices: settings workbook template

The `correlations` sheet of `optim_settings.xlsx` is seeded from OpenPyTEA's transcription of
Turton et al. (2018), *Analysis, Synthesis and Design of Chemical Processes*, 5th ed., Table A.1:
the purchased-cost coefficients K1, K2, K3 and the size ranges of the 94 Turton rows of
`src/openpytea/data/cost_correlations.csv` at commit `f863c507377b0c4308041d1604be6ed3678f1aec`
(<https://github.com/pbtamarona/OpenPyTEA>), read on 2026-11-12 and kept in
`tools/optim/turton_a1_openpytea.py`. OpenPyTEA is distributed under the MIT License:

```text
MIT License

Copyright (c) 2025 Panji Tamarona

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

The pressure factors, bare-module constants and material factors of the sheet are not taken
from any software: they are transcribed by hand from Turton's Tables A.2 to A.6.
