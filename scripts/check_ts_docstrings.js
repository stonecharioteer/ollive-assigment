#!/usr/bin/env node
/**
 * Check that exported functions and classes in TypeScript files have JSDoc/TSDoc comments.
 */

const fs = require('fs');
const path = require('path');

function checkFile(filepath) {
  const errors = [];
  const content = fs.readFileSync(filepath, 'utf-8');
  const lines = content.split('\n');

  // Look for exported functions/classes without preceding JSDoc
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];

    // Check for exported function declarations
    const funcMatch = line.match(/^export\s+(?:async\s+)?function\s+(\w+)/);
    const classMatch = line.match(/^export\s+(?:default\s+)?class\s+(\w+)/);
    const constArrowMatch = line.match(/^export\s+const\s+(\w+)\s*[:=].*=>/);
    const interfaceMatch = line.match(/^export\s+interface\s+(\w+)/);
    const typeMatch = line.match(/^export\s+type\s+(\w+)/);

    if (funcMatch || classMatch || constArrowMatch || interfaceMatch || typeMatch) {
      const name =
        (funcMatch && funcMatch[1]) ||
        (classMatch && classMatch[1]) ||
        (constArrowMatch && constArrowMatch[1]) ||
        (interfaceMatch && interfaceMatch[1]) ||
        (typeMatch && typeMatch[1]);

      // Skip private/internal items
      if (name && name.startsWith('_')) continue;

      // Check preceding lines for JSDoc
      let hasJSDoc = false;
      for (let j = i - 1; j >= 0 && j >= i - 10; j--) {
        const prevLine = lines[j].trim();
        if (prevLine.startsWith('/**')) {
          hasJSDoc = true;
          break;
        }
        // Stop if we hit another declaration or empty line after comments
        if (prevLine === '' && j < i - 1 && !lines[j + 1].trim().startsWith('*')) {
          break;
        }
      }

      if (!hasJSDoc) {
        errors.push(`${filepath}:${i + 1}: ${name ? name : 'item'} missing JSDoc comment`);
      }
    }
  }

  return errors;
}

function main() {
  const allErrors = [];

  for (const filepath of process.argv.slice(2)) {
    if (filepath.endsWith('.ts') || filepath.endsWith('.tsx')) {
      allErrors.push(...checkFile(filepath));
    }
  }

  if (allErrors.length > 0) {
    console.log('Missing JSDoc comments found:');
    for (const error of allErrors) {
      console.log(`  ${error}`);
    }
    process.exit(1);
  } else {
    console.log('All exported items have JSDoc comments.');
    process.exit(0);
  }
}

main();
