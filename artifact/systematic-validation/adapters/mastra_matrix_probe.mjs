#!/usr/bin/env node
import { createServer } from 'node:http';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

function argument(name, fallback = null) {
  const index = process.argv.indexOf(name);
  return index >= 0 && process.argv[index + 1] ? process.argv[index + 1] : fallback;
}

const packageJsonPath = resolve(argument('--package-json'));
const matrixPath = resolve(argument('--matrix'));
const profile = argument('--profile');
const outputPath = resolve(argument('--output'));
if (!['current', 'historical', 'historical_intervened'].includes(profile)) {
  throw new Error(`unsupported --profile ${profile}`);
}

const probeRequire = createRequire(pathToFileURL(packageJsonPath));
const packageVersion = probeRequire('@mastra/mcp/package.json').version;
const load = async name => import(pathToFileURL(probeRequire.resolve(name)).href);
const { MCPClient } = await load('@mastra/mcp');
const { NodeStreamableHTTPServerTransport } = await load('@modelcontextprotocol/node');
const { McpServer } = await load('@modelcontextprotocol/server');
const { z } = await load('zod');
const packageEntry = probeRequire.resolve('@mastra/mcp');
const packageEntrySha256 = createHash('sha256').update(readFileSync(packageEntry)).digest('hex').toUpperCase();
const matrix = JSON.parse(readFileSync(matrixPath, 'utf8'));
const cells = matrix.mastra[profile];

let response = { content: [] };
const server = new McpServer({ name: 'systematic-probe', version: '1.0.0' }, { capabilities: { tools: {} } });
server.registerTool(
  'matrix_probe',
  { description: 'bounded matrix probe', inputSchema: { value: z.string() } },
  async () => response,
);
const httpServer = createServer();
httpServer.on('request', async (req, res) => {
  await server.close().catch(() => {});
  const transport = new NodeStreamableHTTPServerTransport({ sessionIdGenerator: undefined });
  await server.connect(transport);
  await transport.handleRequest(req, res);
});
const baseUrl = await new Promise(done => {
  httpServer.listen(0, '127.0.0.1', () => done(new URL(`http://127.0.0.1:${httpServer.address().port}/mcp`)));
});

const rows = [];
try {
  for (const cell of cells) {
    response = { content: cell.text ? [{ type: 'text', text: cell.text }] : [] };
    if (cell.status_present) response.isError = cell.status_value;
    const client = new MCPClient({
      id: cell.cell_id,
      servers: { probe: { url: baseUrl, onToolError: cell.mode } },
    });
    try {
      const tools = await client.listTools();
      let consumerClass = 'RESOLVED';
      let returnedIsError = null;
      let errorText = null;
      try {
        const value = await tools.probe_matrix_probe.execute({ value: 'x' });
        returnedIsError = value && typeof value === 'object' ? value.isError ?? null : null;
      } catch (error) {
        consumerClass = 'REJECTED';
        errorText = String(error?.message ?? error);
      }
      rows.push({
        cell_id: cell.cell_id,
        expected_consumer_class: cell.expected_consumer_class,
        observed_consumer_class: consumerClass,
        returned_is_error: returnedIsError,
        error_text: errorText,
      });
    } finally {
      await client.disconnect().catch(() => {});
    }
  }
} finally {
  await server.close().catch(() => {});
  httpServer.close();
}

const payload = JSON.stringify({
  project: 'Mastra',
  profile,
  package_version: packageVersion,
  package_entry_sha256: packageEntrySha256,
  native_entry: 'MCPClient.listTools()->tool.execute',
  rows,
  external_api_calls: 0,
}, null, 2) + '\n';
mkdirSync(dirname(outputPath), { recursive: true });
writeFileSync(outputPath, payload, 'utf8');
console.log(outputPath);
