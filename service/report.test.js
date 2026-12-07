import test from 'node:test';
import assert from 'node:assert/strict';
import { summarizeReport, formatReport, explainReport, sendReport } from './report.js';

const raw = { preset: 'gost', input: '<synthetic>', inputFlows: 200, acceptedOuterFlows: 195, cumulative: [1, 2.5], delta: [1, 1.5], caveat: 'Synthetic inputs.' };

test('report clearly distinguishes accepted flows and escapes HTML', () => {
  const report = formatReport(summarizeReport(raw), '<untrusted>');
  assert.match(report.text, /195/);
  assert.match(report.text, /2\.500 through position 2/);
  assert.match(report.html, /&lt;synthetic&gt;/);
  assert.doesNotMatch(report.html, /<untrusted>/);
  assert.match(report.text, /packet count/);
});

test('AI request uses only summary data and errors on service failure', async () => {
  let request;
  await assert.rejects(explainReport(summarizeReport(raw), { apiKey: 'test', fetchImpl: async (_url, options) => { request = options; return { ok: false, status: 503 }; } }), /503/);
  assert.ok(!request.body.includes('test'));
});

test('SMTP sends only to the explicit recipient', async () => {
  let sent;
  await sendReport({ from: 'sender@example.com', to: 'dev@example.com', report: formatReport(summarizeReport(raw)), transport: { sendMail: async message => { sent = message; } } });
  assert.equal(sent.to, 'dev@example.com');
  await assert.rejects(sendReport({ from: 'sender@example.com', to: 'bad\nBcc:x@example.com', report: {}, transport: {} }), /valid sender/);
});
