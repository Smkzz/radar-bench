'use strict';
// Isolated CommonJS consumers. Unrecognized exceptions propagate as setup failures.
const fs = require('node:fs');
const path = process.argv[2];
const job = JSON.parse(process.argv[3]);
const lib = require(path);
const manifest = JSON.parse(fs.readFileSync(path + '/package.json', 'utf8'));
if (manifest.name !== job.package || manifest.version !== job.version) {
  throw Error('runtime package version');
}

function compatible(family, legacy) {
  switch (family) {
    case 'J01': {
      const rows = [{n: 2}, {n: 7}];
      if (legacy && typeof lib.pluck !== 'function') return false;
      const out = legacy ? lib.pluck(rows, 'n') : lib.map(rows, 'n');
      return out.join(',') === '2,7';
    }
    case 'J02': {
      const cli = new lib.Command().option('--quiet');
      cli.parse(['node', 'example', '--quiet']);
      return (legacy ? cli.quiet : cli.opts().quiet) === true;
    }
    case 'J03': {
      // 7.0.5 defaults to no ID. Only the legacy client requests the removed option.
      const html = legacy ? lib.parse('# North', {headerIds: true}) : lib.parse('# North');
      if (!html.includes('>North</h1>')) throw Error('unexpected heading');
      return !legacy || html.includes('id="north"');
    }
    case 'J04': {
      const dt = new Date(Date.UTC(2020, 5, 9));
      try {
        return legacy ? lib.format(dt, 'YYYY') === '2020' : lib.getYear(dt) === 2020;
      } catch (error) {
        if (legacy && error instanceof RangeError && /YYYY/.test(error.message)) return false;
        throw error;
      }
    }
    default:
      throw Error('unrecognized compatibility workload');
  }
}
function run() {
  if (!compatible(job.family, job.call === 'legacy')) return 42;
  const [whole, cents] = job.amount.split('.').map(Number);
  const correct = whole * 100 + cents;
  const amount = job.calculation === 'truncate' ?
    Math.trunc(Number(job.amount) * 100) : Number(job.amount.replace('.', ''));
  if (amount !== correct) return 43;
  const context = JSON.parse(fs.readFileSync(job.configuration + '/profile.json', 'utf8'));
  if (job.needs_resource) {
    if (job.channel === 'inventory' && !fs.existsSync(job.configuration + '/inventory.csv')) return 44;
    if (job.channel === 'schema' && context.schema !== 1) return 44;
    if (job.channel === 'resolver' && !(context.resolved_major >= 2 && context.resolved_major < 3)) return 44;
    if (job.channel === 'locale' && !Number.isFinite(Number(context.price))) return 44;
  }
  // Each independently seeded process samples the first uniform 32-bit word.
  if (job.intermittent && parseInt(job.draw.slice(0, 8), 16) < 0x80000000) return 45;
  return 0;
}
process.exitCode = run();
