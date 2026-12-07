import { readFile, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';
import { explainReport, formatReport, sendReport, summarizeReport } from './report.js';

dotenv.config({ path: join(dirname(fileURLToPath(import.meta.url)), '.env'), quiet: true });

const [reportPath, action, recipient] = process.argv.slice(2);
if (!reportPath || !['preview', 'send'].includes(action) || (action === 'send' && !recipient)) {
  console.error('Usage: node service/report-cli.js REPORT.json preview | send RECIPIENT');
  process.exit(2);
}
try {
  const summary = summarizeReport(JSON.parse(await readFile(reportPath, 'utf8')));
  let explanation;
  try { explanation = await explainReport(summary, { apiKey: process.env.OPENROUTER_API_KEY, model: process.env.OPENROUTER_MODEL || undefined }); }
  catch (error) { console.error(`AI explanation unavailable: ${error.message}`); }
  const report = formatReport(summary, explanation);
  if (action === 'preview') {
    await writeFile(`${reportPath}.html`, report.html);
    console.log(report.text);
    console.log(`\nHTML saved to ${reportPath}.html`);
  } else {
    await sendReport({ to: recipient, from: process.env.SMTP_FROM, report });
    console.log('SMTP server accepted the message.');
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
