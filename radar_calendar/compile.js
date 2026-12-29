'use strict';
// Local type checking only. The workload and library are never executed.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const [root, compiler, name, release, context] = process.argv.slice(2);
const ts = require('/work/compiler/lib/typescript.js');
const pkg = path.join(root, 'node_modules', name);
const manifest = JSON.parse(fs.readFileSync(path.join(pkg,'package.json'), 'utf8'));
assert.equal(process.version, 'v20.18.1');
assert.equal(ts.version, compiler);
assert.equal(manifest.name, name);
assert.equal(manifest.version, release);
assert.ok(['0', '1'].includes(context));

const user = path.join(root,'example.ts');
const control = path.join(root,'control.ts');
const program = ts.createProgram([user,control], {
  target: ts.ScriptTarget.ES2020,
  module: ts.ModuleKind.CommonJS,
  moduleResolution: ts.ModuleResolutionKind.NodeJs,
  types: [],
  skipLibCheck: context === '0',
  strict: true,
  noEmit: true
});
const declarations = program.getSourceFiles().filter(f =>
  f.isDeclarationFile && f.fileName.startsWith(pkg + '/')).length;
assert.ok(declarations > 0, 'selected library declarations were not loaded');
const errors = ts.getPreEmitDiagnostics(program).filter(d => d.category === ts.DiagnosticCategory.Error);
const sentinels = errors.filter(d => d.file && d.file.fileName === control);
assert.deepEqual(sentinels.map(d => d.code), [2322], 'control did not produce the required error');
const counts = {};
const locations = [];
for (const d of errors) {
  assert.ok(d.file, 'configuration or compiler error ' + d.code);
  const file = d.file.fileName;
  if (file === control) continue;
  const origin = file === user ? 'consumer' : file.startsWith(pkg + '/') ? 'library'
    : file.startsWith('/work/compiler/lib/') ? 'standard' : null;
  assert.ok(origin, 'unrecognized source');
  assert.ok(![2307,2688,2792,6053,7016].includes(d.code), 'missing import ' + d.code);
  const key = origin + '/' + d.code;
  counts[key] = (counts[key] || 0) + 1;
  if (locations.length < 3) {
    const pos = d.file.getLineAndCharacterOfPosition(d.start || 0);
    locations.push([key, path.relative('/work',file), pos.line + 1, pos.character + 1]);
  }
}
process.stdout.write(JSON.stringify({
  declarations, sentinel: 2322, counts, errors: errors.length - 1, locations
}));
