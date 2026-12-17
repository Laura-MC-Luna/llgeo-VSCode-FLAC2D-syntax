// Checks that key FLAC2D / FISH constructs get the expected scopes.
//   npm test
const { tokenize } = require('./tokenize');

// [source, token text, expected scope (prefix), occurrence (default 0)]
const cases = [
  // comments, strings, numbers
  ['model new ; clear', '; clear', 'comment.line'],
  ['model save "my file"', 'my file', 'string.quoted.double'],
  ["model save 'my file'", 'my file', 'string.quoted.single'],
  ['model gravity 9.81', '9.81', 'constant.numeric'],
  ['model solve ratio 1e-5', '1e-5', 'constant.numeric'],
  // commands: noun + verb(s) from the manual; hyphenated keywords stay whole
  ['zone face apply velocity-normal 0 range group "West"', 'zone face apply', 'keyword.other.command'],
  ['zone face apply velocity-normal 0 range group "West"', 'velocity-normal', 'variable.parameter.keyword'],
  ['zone face apply velocity-normal 0 range group "West"', 'range', 'keyword.other.range'],
  ['zone gridpoint fix velocity-x range position-x 0', 'velocity-x', 'variable.parameter.keyword'],
  ['model large-strain on', 'model large-strain', 'keyword.other.command'],
  ['zone initialize-stresses ratio 0.5', 'zone initialize-stresses', 'keyword.other.command'],
  ['structure cable create by-ray (1,0) (1,0) 4 segments 4', 'structure cable create', 'keyword.other.command'],
  // constitutive models and properties
  ['zone cmodel assign mohr-coulomb', 'mohr-coulomb', 'entity.name.type.model'],
  ['zone cmodel assign strain-softening', 'strain-softening', 'entity.name.type.model'],
  ['zone property bulk 1e8 shear 3e7 poisson 0.3', 'poisson', 'variable.parameter.property'],
  // inline FISH
  ['zone property density [rho*1.1]', 'rho', 'meta.embedded.fish'],
  ['zone property density [rho*1.1]', '*', 'keyword.operator.arithmetic'],
  ['[my_function]', '[', 'punctuation.section.embedded'],
  // continuation keeps the command open on the next line, '&' too
  ['zone create quadrilateral ...\n    size 10 10', 'size', 'variable.parameter.keyword'],
  ['zone create quadrilateral & ; note\n    size 10 10', 'size', 'variable.parameter.keyword'],
  ['zone create quadrilateral ...\n    size 10 10', '...', 'punctuation.separator.continuation'],
  ['zone create quadrilateral size 10 10\nsize = 3', 'size', 'source.flac', 1],
  // FISH definitions and statements
  ['fish define my_fn(a, b)', 'fish define', 'keyword.control.define'],
  ['fish define my_fn(a, b)', 'my_fn', 'entity.name.function'],
  ['fish operator op_fn', 'op_fn', 'entity.name.function'],
  ['  loop foreach local z zone.list', 'foreach', 'keyword.control'],
  ['  loop foreach local z zone.list', 'local', 'storage.type'],
  ['  loop foreach local z zone.list', 'zone.list', 'support.function.fish'],
  ['  if x # 0 then', '#', 'keyword.operator.comparison'],
  ['  else if x >= 1 then', 'else', 'keyword.control'],
  ['  endif', 'endif', 'keyword.control'],
  ['  end_loop', 'end_loop', 'keyword.control'],
  ['  end-loop', 'end-loop', 'keyword.control'],
  ['  caseof n', 'caseof', 'keyword.control'],
  ['  command', 'command', 'keyword.control'],
  ['  global density = 2000', 'global', 'storage.type'],
  ['  global density = 2000', 'density', 'source.flac'],          // FISH name, not keyword
  ['  a = gp.pos(p)->x', '->', 'keyword.operator.member'],
  ['  s += math.sqrt(2)', '+=', 'keyword.operator.assignment'],
  ['  s += math.sqrt(2)', 'math.sqrt', 'support.function.fish'],
  ['  io.out("x = " + string(x))', 'string', 'support.function.fish'],
  ['  x = a // b', '//', 'keyword.operator.arithmetic'],
  ['  ok = true and not done', 'and', 'keyword.operator.logical'],
  ['  ok = true and not done', 'true', 'constant.language'],
  // legacy FLAC 8
  ['prop dens=2000 bulk=1e8', 'prop', 'keyword.other.command.legacy'],
  ['prop dens=2000 bulk=1e8', 'dens', 'variable.parameter.keyword'],
  ['fix x i=1', 'fix', 'keyword.other.command.legacy'],
  ['def get_disp', 'get_disp', 'entity.name.function'],
  ['  d = ydisp(11,11)', 'ydisp', 'support.function.fish.legacy'],
];

(async () => {
  let failed = 0;
  for (const [src, text, want, nth = 0] of cases) {
    const toks = (await tokenize(src)).flat().filter(t => t.text.trim() === text);
    const tok = toks[nth];
    const scope = tok ? tok.scopes[tok.scopes.length - 1] : '(token not found)';
    const ok = tok && scope.startsWith(want);
    if (!ok) { failed++; console.log(`FAIL  ${JSON.stringify(src)}\n      "${text}" -> ${scope}, expected ${want}`); }
  }
  console.log(`${cases.length - failed}/${cases.length} passed`);
  process.exit(failed ? 1 : 0);
})();
