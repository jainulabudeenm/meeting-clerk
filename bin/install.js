#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const os = require('os');

const SKILLS = ['meeting-clerk', 'class-recap'];
const PKG = path.join(__dirname, '..');
// Both skills name this profile path. It tells our copy apart from someone else's skill
// that happens to have the same name.
const OURS = 'meeting-clerk/profile.md';

const args = process.argv.slice(2);
const isProject = args.includes('--project') || args.includes('-p');
const force = args.includes('--force');

console.log(`\nmeeting-clerk installer\n`);

// Claude Code loads a skill only as a folder with a SKILL.md inside, so this copies the
// folders. A zipped .skill file in the skills folder is ignored. Nothing at the target is deleted.
function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const from = path.join(src, entry.name);
    const to = path.join(dest, entry.name);
    if (entry.isDirectory()) copyDir(from, to);
    else fs.copyFileSync(from, to);
  }
}

// Claude Code reads ~/.claude/skills/. Other agents read ~/.agents/skills/.
const base = isProject ? process.cwd() : os.homedir();
const targets = [
  path.join(base, '.agents', 'skills'),
  path.join(base, '.claude', 'skills'),
];

let anySuccess = false;

for (const name of SKILLS) {
  const src = path.join(PKG, 'skills', name);
  if (!fs.existsSync(path.join(src, 'SKILL.md'))) {
    console.error(`Skill folder ${name} not found in package. Try reinstalling.`);
    process.exit(1);
  }
  for (const targetDir of targets) {
    const dest = path.join(targetDir, name);
    const existing = path.join(dest, 'SKILL.md');
    try {
      if (!force && fs.existsSync(existing) && !fs.readFileSync(existing, 'utf8').includes(OURS)) {
        console.warn(`skipped: ${dest} holds a different skill called "${name}". Left it alone.`);
        console.warn(`         Run again with --force to replace it.`);
        continue;
      }
      copyDir(src, dest);
      console.log(`installed: ${dest}`);
      anySuccess = true;
    } catch (err) {
      console.warn(`could not install to ${targetDir}: ${err.message}`);
    }
  }
}

if (!anySuccess) {
  console.error('Installation failed. Check folder permissions.');
  process.exit(1);
}

if (isProject) {
  console.log(`\nTip: commit .agents/skills/ and .claude/skills/ to share with your team.`);
}

console.log(`\nHow to use:`);
console.log(`   "wrap the meeting" saves the Gemini notes and transcript, reads every line,`);
console.log(`   and files notes only after you say yes`);
console.log(`   "wrap today's class" does the same for a class or workshop session and drafts`);
console.log(`   the recap for your group, without posting it`);
console.log(`   First run asks where your meeting records go and what stays out of the notes`);

console.log(`\nNeeds Google Calendar and Google Drive access, and Gemini notes turned on in Google Meet.`);
console.log(`These skills never commit and never push.`);

console.log(`\nAlso installable as a Claude Code plugin, which adds the /meeting-clerk-init command:`);
console.log(`  /plugin marketplace add jainulabudeenm/meeting-clerk`);
console.log(`  /plugin install meeting-clerk`);

console.log(`\nTo update later: npx meeting-clerk@latest\n`);
