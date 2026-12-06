# Third-party files the dashboard ships

Copied into the repository so that nothing is fetched from another service while
a game runs (AW-399, founder approval yes 6 and yes 7 on issue #609). No
package was installed.

| File | Source | Version | Licence |
|---|---|---|---|
| `qrcodegen/qrcodegen.ts` | https://github.com/nayuki/QR-Code-generator `typescript-javascript/qrcodegen.ts` | tag `v1.8.0` (commit `720f62bddb7226106071d4728c292cb1df519ceb`) | MIT, header kept in the file. Added: three lines at the top and `export { qrcodegen };` at the end |
| `fonts/Shrikhand-Regular.ttf` | https://github.com/google/fonts `ofl/shrikhand/` | commit `4662aa00aa3cbe69de11428b65ead922c2ab9683` | SIL OFL 1.1, `fonts/Shrikhand-OFL.txt` |
| `fonts/Fraunces.ttf`, `fonts/Fraunces-Italic.ttf` | same repository, `ofl/fraunces/` (renamed from `Fraunces[SOFT,WONK,opsz,wght].ttf` and `Fraunces-Italic[SOFT,WONK,opsz,wght].ttf`) | same commit | SIL OFL 1.1, `fonts/Fraunces-OFL.txt` |
| `fonts/WorkSans.ttf` | same repository, `ofl/worksans/` (renamed from `WorkSans[wght].ttf`) | same commit | SIL OFL 1.1, `fonts/WorkSans-OFL.txt` |
| `fonts/SpecialElite-Regular.ttf` | same repository, `apache/specialelite/` | same commit | Apache 2.0, `fonts/SpecialElite-LICENSE.txt` |
