# Third-party files the dashboard ships

Copied into the repository so that nothing is fetched from another service while
a game runs (AW-399, founder approval yes 6 and yes 7 on issue #609; the three
typefaces of the case-file design system, founder approval of the L1a plan on
issue #696). No package was installed.

| File | Source | Version | Licence |
|---|---|---|---|
| `qrcodegen/qrcodegen.ts` | https://github.com/nayuki/QR-Code-generator `typescript-javascript/qrcodegen.ts` | tag `v1.8.0` (commit `720f62bddb7226106071d4728c292cb1df519ceb`) | MIT, header kept in the file. Added: three lines at the top and `export { qrcodegen };` at the end |
| `fonts/Cinzel.ttf` | https://github.com/google/fonts `ofl/cinzel/` (renamed from `Cinzel[wght].ttf`) | commit `214da10a99e5a6d390cb7465c4bd217f4d3f41ce` | SIL OFL 1.1, `fonts/Cinzel-OFL.txt` |
| `fonts/CormorantGaramond-Italic.ttf` | same repository, `ofl/cormorantgaramond/` (renamed from `CormorantGaramond-Italic[wght].ttf`) | same commit | SIL OFL 1.1, `fonts/CormorantGaramond-OFL.txt` |
| `fonts/DMSans.ttf` | same repository, `ofl/dmsans/` (renamed from `DMSans[opsz,wght].ttf`) | same commit | SIL OFL 1.1, `fonts/DMSans-OFL.txt` |
| `fonts/ZillaSlab-500.woff2`, `-600`, `-700` | https://fonts.googleapis.com `Zilla Slab`, the Latin files of weights 500, 600 and 700 (founder approval 25 December 2026, pull request #785) | `v12` | SIL OFL 1.1, `fonts/ZillaSlab-OFL.txt` |
