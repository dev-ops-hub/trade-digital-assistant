#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

const repoRoot = process.cwd();
const scanRoots = ['.claude/skills', '.claude/agents', '.agents/skills', 'agent-docs'];
const markdownFiles = [];

function walk(targetPath) {
  if (!fs.existsSync(targetPath)) return;
  const stat = fs.statSync(targetPath);
  if (stat.isDirectory()) {
    for (const child of fs.readdirSync(targetPath)) {
      walk(path.join(targetPath, child));
    }
    return;
  }
  if (stat.isFile() && targetPath.endsWith('.md')) {
    markdownFiles.push(targetPath);
  }
}

function isTemplateFile(filePath) {
  const base = path.basename(filePath);
  if (base.startsWith('TEMPLATE')) return true;
  if (base === 'EXAMPLE.md') return false;
  return false;
}

for (const root of scanRoots) {
  walk(path.join(repoRoot, root));
}

const linkRegex = /\[[^\]]*\]\(([^)]+)\)/g;
const broken = [];

for (const filePath of markdownFiles) {
  if (isTemplateFile(filePath)) continue;

  const content = fs.readFileSync(filePath, 'utf8');
  const lines = content.split(/\r?\n/);

  for (let lineIndex = 0; lineIndex < lines.length; lineIndex += 1) {
    const line = lines[lineIndex];
    linkRegex.lastIndex = 0;

    let match;
    while ((match = linkRegex.exec(line)) !== null) {
      const rawTarget = match[1].trim();
      if (!rawTarget) continue;

      if (/^(https?:|mailto:|#|vscode-userdata:|file:)/i.test(rawTarget)) {
        continue;
      }

      const targetWithoutHash = rawTarget.split('#')[0];
      if (!targetWithoutHash) continue;

      const relativeTarget = path.normalize(path.join(path.dirname(filePath), targetWithoutHash));
      const repoRelativeTarget = path.normalize(path.join(repoRoot, targetWithoutHash));

      if (!fs.existsSync(relativeTarget) && !fs.existsSync(repoRelativeTarget)) {
        broken.push({
          filePath: path.relative(repoRoot, filePath),
          line: lineIndex + 1,
          target: rawTarget,
        });
      }
    }
  }
}

if (broken.length === 0) {
  console.log('OK: No actionable broken markdown links found.');
  process.exit(0);
}

for (const item of broken) {
  console.log(`BROKEN_LINK ${item.filePath}:${item.line} -> ${item.target}`);
}
console.log(`SUMMARY_BROKEN_LINKS count=${broken.length}`);
process.exit(1);
