// Checks the GitHub gate job wiring. Run: node --test .github/workflows/gate-prerequisites.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const ci = readFileSync(join(here, 'ci.yml'), 'utf8');
const setup = readFileSync(join(here, 'gate-setup.sh'), 'utf8');

// Shared image digest the gate job must use.
const IMAGE = 'ghcr.io/ricemath/ricemath-gate@sha256:ad930e5e98f76171649eafdd00cad7a1fdb547d96f7a3e5f65a85d20c2404bc9';

test('gate job runs in the shared image by sha256 digest', () => {
  assert.ok(ci.includes(`image: ${IMAGE}`));
  assert.match(ci, /image: ghcr\.io\/ricemath\/ricemath-gate@sha256:[0-9a-f]{64}\n/);
});

test('gate job checkout has fetch-depth 0', () => {
  assert.match(ci, /actions\/checkout@[0-9a-f]{40}[^\n]*\n\s+with:\n\s+fetch-depth: 0\n/);
});

test('gate job sets safe.directory for the workspace', () => {
  assert.ok(ci.includes('git config --global --add safe.directory "$GITHUB_WORKSPACE"'));
});

test('gate-setup.sh installs no tool or language', () => {
  const forbidden = /\b(apt-get|apt|pip|pip3|npm|npx|rustup|curl|wget|setup-python|setup-node|cargo install|install -y|brew)\b/;
  for (const line of setup.split('\n')) {
    if (line.trimStart().startsWith('#')) continue;
    assert.doesNotMatch(line, forbidden, `tool install in: ${line}`);
  }
});

test('gate job makes the Python environment with tools/make_env.sh before the gate', () => {
  const steps = [...ci.matchAll(/^      - run: (.*)$/gm)].map((m) => m[1]);
  const env = steps.indexOf('bash tools/make_env.sh');
  const gate = steps.indexOf('nice -n 10 tools/gate.sh');
  assert.ok(env >= 0, 'no step runs tools/make_env.sh');
  assert.ok(gate > env, 'the gate must run after tools/make_env.sh');
});

test('gate job has no other install step', () => {
  assert.doesNotMatch(ci, /pip install|apt-get|setup-python|setup-node/);
});

test('gate fails when the Python environment (a tool) is missing', () => {
  const r = spawnSync('bash', [join(root, 'tools', 'gate.sh')], {
    cwd: root,
    env: { ...process.env, RICEMATH_MCP_ENV: join(here, 'no-such-env-dir') },
    encoding: 'utf8',
  });
  assert.notEqual(r.status, 0);
  assert.match(r.stdout + r.stderr, /FAILED: no Python environment/);
});
