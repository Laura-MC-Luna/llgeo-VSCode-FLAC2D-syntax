# FLAC2D / FISH syntax highlighting for VS Code

A VS Code extension that highlights Itasca **FLAC2D** data files and **FISH** code.
Its word lists come from the [Itasca 9.0 online manual](https://docs.itascacg.com/itasca900/contents.html),
not from memory: 569 commands, 1082 command keywords, 321 material properties,
38 constitutive models and 46 FISH function namespaces. Legacy **FLAC 8** files
(`prop dens=...`, `fix x i=1`, `def ... end`) are highlighted too.

## Install

1. Copy this repository folder into your VS Code extensions folder:
   - **Windows:** `%USERPROFILE%\.vscode\extensions\llgeo-flac2d-syntax`
   - **macOS / Linux:** `~/.vscode/extensions/llgeo-flac2d-syntax`
2. Restart VS Code, or run **Developer: Reload Window**.
3. Open `examples/slope_primer.f2dat` to check that it works.

The extension needs only `package.json`, `language-configuration.json` and `syntaxes/`.
The other folders are for rebuilding and testing.

### File types

These extensions are highlighted automatically: `.f2dat`, `.f2fis`, `.f3dat`, `.f3fis`,
`.fis`, `.fish`. Many FLAC projects use `.dat`, which other programs also use. To
highlight `.dat` files too, add this to your VS Code `settings.json` (or to a project's
`.vscode/settings.json`):

```json
"files.associations": { "*.dat": "flac" }
```

## What gets highlighted

Rules follow the manual's *Command Syntax*, *Syntax Utilities* and *FISH Rules and Usage* pages.

| Element | Examples |
|---|---|
| Commands: noun and verb(s), as listed in the command reference | `zone face apply`, `model solve`, `structure cable create` |
| Command keywords (only inside a command, so FISH variables named `density` stay plain) | `velocity-normal`, `ratio`, `position-y`, `gradient` |
| Material properties | `bulk`, `shear`, `poisson`, `cohesion`, `friction` |
| Constitutive models | `mohr-coulomb`, `strain-softening`, `plastic-hardening`, `p2psand`, ... |
| `range` | `range group "West" or "East"` |
| Line continuation with `...` or `&` (the next line stays part of the command) | |
| Comments `;`, strings `"..."` / `'...'` with `\` escapes, numbers | |
| Inline FISH and FISH fragments | `density [rho*1.1]`, `[my_function]` |
| FISH definitions | `fish define name(args)`, `fish operator name`, `end` |
| FISH statements | `if/then/else if/else/endif`, `loop` (`while`, `for`, `foreach`), `endloop`, `caseof/case/endcase`, `section/endsection`, `command/endcommand`, `exit`, `continue`, `return`, `lock` |
| FISH declarations | `global`, `local`, `struct` |
| FISH functions (any name under a known namespace, since the manual allows abbreviated names) | `math.sqrt`, `gp.disp.y`, `zone.list`, `io.out`, `string(...)` |
| FISH operators | `^ / // * % - +`, `== # < > <= >=`, `&` `\|` `~` / `and or not`, `+= -= *= /=`, `->`, `::` |
| Legacy FLAC 8 commands and FISH functions | `prop`, `fix`, `apply`, `ini`; `ydisp(i,j)`, `sqrt(x)` |

The editor also gets `Ctrl+/` to comment lines with `;`, bracket matching, and folding
and auto-indent for `fish define ... end`, `loop`, `if`, `section`, `caseof` and
`command` blocks.

## Rebuilding from the manual

```bash
python3 scripts/scrape_manual.py    # downloads manual pages -> vocab/*.txt
python3 scripts/build_grammar.py    # vocab/*.txt -> syntaxes/flac.tmLanguage.json
npm install && npm test             # checks tokenization with VS Code's TextMate engine
```

`scrape_manual.py` caches the pages in `.manual_cache/`. To target a later manual,
change `BASE` in the script. To add a word the manual lists doesn't cover, add it to the
right file in `vocab/` and rebuild. `node test/tokenize.js <file>` prints the scope of
every token in a file. In VS Code, **Developer: Inspect Editor Tokens and Scopes** does
the same for the word under the cursor.

## Known limitations

- Abbreviated commands (the manual allows `z a-r` for `zone apply-remove`) are not
  recognised. Itasca's own example files never use them.
- `zone cmodel assign`: the manual documents `zone cmodel` as the command and `assign` as
  its keyword, so `assign` is colored as a keyword.
- FLAC 8 constitutive model names (`mohr`, `ss`, ...) are not colored because the 9.0
  manual doesn't list them.
- Commands inside `command ... endcommand` are highlighted like any other command line.
