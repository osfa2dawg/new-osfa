// Renders the Django templates to tests/js/.rendered before any spec runs,
// so the JS under test is always the current template source.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');

function findPython() {
  if (process.env.PYTHON) return process.env.PYTHON;
  for (const candidate of ['.venv/Scripts/python.exe', '.venv/bin/python']) {
    const full = path.join(ROOT, candidate);
    if (fs.existsSync(full)) return full;
  }
  return 'python';
}

export default function setup() {
  execFileSync(findPython(), [path.join(HERE, 'render_templates.py')], { cwd: ROOT, stdio: 'inherit' });
}
