#!/usr/bin/env node
import { createServer } from 'node:http';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname } from 'node:path';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const packageIndex = process.argv.indexOf('--package-json');
const packageJson = packageIndex >= 0 && process.argv[packageIndex + 1]
  ? pathToFileURL(resolve(process.argv[packageIndex + 1]))
  : new URL('../../../tmp/reuse-validation/mastra-probe-env/package.json', import.meta.url);
const probeRequire = createRequire(packageJson);
const packageVersion = probeRequire('@mastra/mcp/package.json').version;
const load = async name => import(pathToFileURL(probeRequire.resolve(name)).href);
const { MCPClient } = await load('@mastra/mcp');
const { NodeStreamableHTTPServerTransport } = await load('@modelcontextprotocol/node');
const { McpServer } = await load('@modelcontextprotocol/server');
const { z } = await load('zod');
const packageEntry = probeRequire.resolve('@mastra/mcp');
const packageEntrySha256 = createHash('sha256').update(readFileSync(packageEntry)).digest('hex').toUpperCase();

const rows = [];
let response = { isError: true, content: [{ type: 'text', text: 'permission denied' }] };
const server = new McpServer({ name: 'reuse-probe', version: '1.0.0' }, { capabilities: { tools: {} } });
server.registerTool(
  'frozen_probe',
  { description: 'frozen probe', inputSchema: { value: z.string() } },
  async () => response,
);
const httpServer = createServer();
httpServer.on('request', async (req, res) => {
  await server.close().catch(() => {});
  const transport = new NodeStreamableHTTPServerTransport({ sessionIdGenerator: undefined });
  await server.connect(transport);
  await transport.handleRequest(req, res);
});
const baseUrl = await new Promise(resolve => {
  httpServer.listen(0, '127.0.0.1', () => resolve(new URL(`http://127.0.0.1:${httpServer.address().port}/mcp`)));
});

async function runOne(condition, source, onToolError = 'throw') {
  response = source;
  const client = new MCPClient({
    id: `reuse-${condition}-${onToolError}`,
    servers: { probe: { url: baseUrl, onToolError } },
  });
  try {
    const tools = await client.listTools();
    const tool = tools.probe_frozen_probe;
    let consumerClass = 'RESOLVED';
    let value = null;
    let errorText = null;
    try {
      value = await tool.execute({ value: 'x' });
    } catch (error) {
      consumerClass = 'REJECTED';
      errorText = String(error?.message ?? error);
    }
    rows.push({
      condition,
      mode: onToolError,
      source_is_error: source.isError === true,
      consumer_class: consumerClass,
      diagnostic_text_preserved: JSON.stringify(value).includes('permission denied') || (errorText ?? '').includes('permission denied') || condition === 'ordinary_success',
      returned_is_error: value && typeof value === 'object' ? value.isError ?? null : null,
      error_text: errorText,
    });
  } finally {
    await client.disconnect().catch(() => {});
  }
}

try {
  await runOne('observed_failure', { isError: true, content: [{ type: 'text', text: 'permission denied' }] });
  await runOne('empty_failure', { isError: true, content: [] });
  await runOne('ordinary_success', { isError: false, content: [{ type: 'text', text: 'error budget healthy' }] });
  await runOne('explicit_transfer', { isError: true, content: [{ type: 'text', text: 'permission denied' }] }, 'return');
  const observed = rows.find(row => row.condition === 'observed_failure');
  const ordinary = rows.find(row => row.condition === 'ordinary_success');
  const disposition = observed.consumer_class === ordinary.consumer_class
    ? 'HISTORICAL_STATUS_LOSS'
    : 'LEGAL_PRESERVATION';
  const payload = JSON.stringify({
    case_id: 'R3',
    project: 'Mastra',
    package_version: packageVersion,
    package_entry_sha256: packageEntrySha256,
    native_entry: 'MCPClient.listTools()->tool.execute',
    rows,
    disposition,
    external_api_calls: 0,
  }, null, 2) + '\n';
  const outputIndex = process.argv.indexOf('--output');
  if (outputIndex >= 0 && process.argv[outputIndex + 1]) {
    mkdirSync(dirname(process.argv[outputIndex + 1]), { recursive: true });
    writeFileSync(process.argv[outputIndex + 1], payload, 'utf8');
    console.log(process.argv[outputIndex + 1]);
  } else {
    console.log(payload);
  }
} finally {
  await server.close().catch(() => {});
  httpServer.close();
}
