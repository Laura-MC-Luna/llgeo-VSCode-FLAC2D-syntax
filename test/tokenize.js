// Print how VS Code's TextMate engine tokenizes a file with this grammar.
//   npm install && node test/tokenize.js examples/slope_primer.f2dat
const fs = require('fs'), path = require('path');
const vt = require('vscode-textmate'), onig = require('vscode-oniguruma');

const grammarPath = path.join(__dirname, '..', 'syntaxes', 'flac.tmLanguage.json');
const wasm = fs.readFileSync(require.resolve('vscode-oniguruma/release/onig.wasm')).buffer;
const onigLib = onig.loadWASM(wasm).then(() => ({
  createOnigScanner: p => new onig.OnigScanner(p),
  createOnigString: s => new onig.OnigString(s),
}));
const registry = new vt.Registry({
  onigLib,
  loadGrammar: async () => vt.parseRawGrammar(fs.readFileSync(grammarPath, 'utf8'), grammarPath),
});

module.exports.tokenize = async function tokenize(text) {
  const grammar = await registry.loadGrammar('source.flac');
  let state = vt.INITIAL;
  return text.split('\n').map(line => {
    const r = grammar.tokenizeLine(line, state);
    state = r.ruleStack;
    return r.tokens.map(t => ({ text: line.slice(t.startIndex, t.endIndex), scopes: t.scopes }));
  });
};

if (require.main === module) {
  const short = s => s.replace(/\.flac$/, '').split('.').slice(0, 3).join('.');
  module.exports.tokenize(fs.readFileSync(process.argv[2], 'utf8')).then(lines => {
    for (const toks of lines) {
      const shown = toks.filter(t => t.text.trim() && t.scopes.length > 1 &&
        !t.scopes[t.scopes.length - 1].startsWith('meta.'));
      if (!shown.length) continue;
      console.log(shown.map(t => `${t.text.trim()}‹${short(t.scopes[t.scopes.length - 1])}›`).join(' '));
    }
  });
}
