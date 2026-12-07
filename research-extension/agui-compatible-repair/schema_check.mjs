// Load the full pinned TS schema. Only erase types and resolve imports locally.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {stripTypeScriptTypes} from 'node:module';

const [resultDir, zodPackage] = process.argv.slice(2);
if (!resultDir || !zodPackage) throw new Error('Usage: schema_check.mjs RESULT_DIR ZOD_PACKAGE_DIR');
const root = path.resolve(resultDir);
const resultPath = path.join(root, 'schema.json');
if (fs.existsSync(resultPath)) throw new Error('Refusing to overwrite schema receipt');
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const packageInfo = JSON.parse(fs.readFileSync(path.join(zodPackage, 'package.json'), 'utf8'));
const zodMain = path.resolve(zodPackage, packageInfo.module);
const evidence = [];
for (const name of ['metadata', 'types']) {
  const raw = fs.readFileSync(path.join(root, 'pinned', name + '.ts'));
  let js = stripTypeScriptTypes(raw.toString('utf8'), {mode: 'strip'});
  js = js.replace('from "zod"', 'from ' + JSON.stringify(pathToFileURL(zodMain).href));
  js = js.replace('from "./metadata"', 'from "./metadata.mjs"');
  fs.writeFileSync(path.join(root, name + '.mjs'), js);
  evidence.push({file: name + '.ts', pinned_sha256: sha(raw), transformed_sha256: sha(js)});
}
const {ToolMessageSchema} = await import(pathToFileURL(path.join(root, 'types.mjs')).href);
const receipt = JSON.parse(fs.readFileSync(path.join(root, 'native.json'), 'utf8'));
const observations = [];
const check = (cell, condition, message) => {
  const parsed = ToolMessageSchema.safeParse(message);
  observations.push({cell, condition, message_id: message.id, valid: parsed.success,
    issues: parsed.success ? [] : parsed.error.issues});
};
for (const cell of receipt.cells) {
  for (const [condition, observation] of Object.entries(cell.observations)) {
    for (const message of observation.wire) check(cell.id, condition, message);
  }
}
for (const message of receipt.mixed.wire) check('mixed', 'candidate', message);
for (const item of receipt.passthrough) check('passthrough', 'candidate', item.wire);
const counts = {};
for (const row of observations) {
  counts[row.condition] ??= {valid: 0, invalid: 0};
  counts[row.condition][row.valid ? 'valid' : 'invalid']++;
}
const payload = {node: process.version, zod_version: packageInfo.version,
  zod_entry_sha256: sha(fs.readFileSync(zodMain)), sources: evidence,
  input_sha256: sha(fs.readFileSync(path.join(root, 'native.json'))),
  claim: 'Pinned ToolMessageSchema checks, not the complete AG-UI conformance suite',
  counts, observations};
fs.writeFileSync(resultPath, JSON.stringify(payload, null, 2) + '\n');
console.log(JSON.stringify(counts));
if (counts.candidate.invalid !== 0 || counts.historical.invalid !== 2) process.exitCode = 1;
