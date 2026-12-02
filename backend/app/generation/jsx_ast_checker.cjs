'use strict';

const fs = require('fs');

const GLOBALS = new Set([
  'undefined', 'null', 'true', 'false', 'NaN', 'Infinity', 'globalThis',
  'window', 'document', 'navigator', 'location', 'history', 'screen',
  'console', 'localStorage', 'sessionStorage', 'fetch', 'Headers', 'Request', 'Response',
  'URL', 'URLSearchParams', 'FormData', 'Blob', 'File', 'FileReader',
  'Promise', 'Error', 'TypeError', 'RangeError', 'SyntaxError',
  'Object', 'Array', 'String', 'Number', 'Boolean', 'Symbol', 'BigInt',
  'Math', 'JSON', 'Date', 'RegExp', 'Set', 'Map', 'WeakSet', 'WeakMap',
  'Intl', 'Event', 'CustomEvent', 'AbortController',
  'parseInt', 'parseFloat', 'isNaN', 'isFinite', 'encodeURIComponent', 'decodeURIComponent',
  'encodeURI', 'decodeURI', 'atob', 'btoa', 'structuredClone',
  'setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'requestAnimationFrame', 'cancelAnimationFrame',
  'alert', 'confirm', 'prompt', 'React', 'Fragment', 'arguments', 'import',
]);

function collectPatternNames(node, out) {
  if (!node) return;
  switch (node.type) {
    case 'Identifier':
      out.add(node.name);
      break;
    case 'ObjectPattern':
      for (const prop of node.properties || []) {
        if (prop.type === 'RestElement') collectPatternNames(prop.argument, out);
        else collectPatternNames(prop.value, out);
      }
      break;
    case 'ArrayPattern':
      for (const elem of node.elements || []) {
        if (elem) collectPatternNames(elem, out);
      }
      break;
    case 'AssignmentPattern':
      collectPatternNames(node.left, out);
      break;
    case 'RestElement':
      collectPatternNames(node.argument, out);
      break;
    default:
      break;
  }
}

function collectBlockDeclarations(stmts, scope) {
  for (const stmt of stmts || []) {
    if (!stmt) continue;
    if (stmt.type === 'ImportDeclaration') {
      for (const spec of stmt.specifiers || []) {
        if (spec.local && spec.local.name) scope.add(spec.local.name);
      }
    } else if (stmt.type === 'VariableDeclaration') {
      for (const decl of stmt.declarations || []) {
        collectPatternNames(decl.id, scope);
      }
    } else if (stmt.type === 'FunctionDeclaration' || stmt.type === 'ClassDeclaration') {
      if (stmt.id && stmt.id.name) scope.add(stmt.id.name);
    } else if (stmt.type === 'ExportNamedDeclaration' || stmt.type === 'ExportDefaultDeclaration') {
      if (stmt.declaration) collectBlockDeclarations([stmt.declaration], scope);
    }
  }
}

function checkFile(filePath, content, parser) {
  const issues = [];
  const isTs = filePath.endsWith('.ts') || filePath.endsWith('.tsx');
  const isJsx = filePath.endsWith('.jsx') || filePath.endsWith('.tsx') || filePath.endsWith('.js');
  const plugins = [];
  if (isJsx) plugins.push('jsx');
  if (isTs) plugins.push('typescript');

  let ast;
  try {
    ast = parser.parse(content, {
      sourceType: 'module',
      plugins,
      errorRecovery: false,
    });
  } catch (err) {
    const loc = err.loc || {};
    issues.push({
      file: filePath,
      line: loc.line || 1,
      column: loc.column || 0,
      kind: 'syntax',
      message: err.message ? err.message.split('\n')[0] : 'Syntax error',
    });
    return issues;
  }

  // Entry/App export check
  if (/(?:^|\/)src\/App\.(?:jsx|tsx|js|ts)$/.test(filePath)) {
    const hasExport = (ast.program.body || []).some(
      (n) => n.type === 'ExportDefaultDeclaration' || n.type === 'ExportNamedDeclaration'
    );
    if (!hasExport) {
      issues.push({
        file: filePath,
        line: 1,
        column: 0,
        kind: 'export',
        message: 'App component file does not export any component (missing export default or named export).',
      });
    }
  }

  const rootScope = new Set(GLOBALS);
  collectBlockDeclarations(ast.program.body, rootScope);

  function isDefined(name, scopes) {
    for (let i = scopes.length - 1; i >= 0; i--) {
      if (scopes[i].has(name)) return true;
    }
    return false;
  }

  function visitExpr(node, scopes, inJsx) {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node)) {
      for (const item of node) visitExpr(item, scopes, inJsx);
      return;
    }

    switch (node.type) {
      case 'Program': {
        for (const s of node.body || []) visitExpr(s, scopes, false);
        return;
      }
      case 'BlockStatement': {
        const blockScope = new Set();
        collectBlockDeclarations(node.body, blockScope);
        scopes.push(blockScope);
        for (const s of node.body || []) visitExpr(s, scopes, inJsx);
        scopes.pop();
        return;
      }
      case 'FunctionDeclaration':
      case 'FunctionExpression':
      case 'ArrowFunctionExpression': {
        const fnScope = new Set();
        if (node.id && node.id.name) fnScope.add(node.id.name);
        for (const p of node.params || []) collectPatternNames(p, fnScope);
        if (node.body && node.body.type === 'BlockStatement') {
          collectBlockDeclarations(node.body.body, fnScope);
          scopes.push(fnScope);
          for (const s of node.body.body || []) visitExpr(s, scopes, false);
          scopes.pop();
        } else {
          scopes.push(fnScope);
          visitExpr(node.body, scopes, inJsx);
          scopes.pop();
        }
        return;
      }
      case 'ForStatement':
      case 'ForInStatement':
      case 'ForOfStatement': {
        const loopScope = new Set();
        if (node.init && node.init.type === 'VariableDeclaration') {
          for (const d of node.init.declarations || []) collectPatternNames(d.id, loopScope);
        }
        if (node.left && node.left.type === 'VariableDeclaration') {
          for (const d of node.left.declarations || []) collectPatternNames(d.id, loopScope);
        }
        scopes.push(loopScope);
        if (node.init) visitExpr(node.init, scopes, false);
        if (node.test) visitExpr(node.test, scopes, false);
        if (node.update) visitExpr(node.update, scopes, false);
        if (node.left) visitExpr(node.left, scopes, false);
        if (node.right) visitExpr(node.right, scopes, false);
        if (node.body) visitExpr(node.body, scopes, false);
        scopes.pop();
        return;
      }
      case 'CatchClause': {
        const catchScope = new Set();
        if (node.param) collectPatternNames(node.param, catchScope);
        scopes.push(catchScope);
        if (node.body) visitExpr(node.body, scopes, false);
        scopes.pop();
        return;
      }
      case 'VariableDeclarator': {
        if (node.init) visitExpr(node.init, scopes, inJsx);
        return;
      }
      case 'ImportDeclaration':
      case 'TSTypeAliasDeclaration':
      case 'TSInterfaceDeclaration':
        return;
      case 'JSXExpressionContainer': {
        visitExpr(node.expression, scopes, true);
        return;
      }
      case 'JSXSpreadAttribute': {
        visitExpr(node.argument, scopes, true);
        return;
      }
      case 'JSXOpeningElement': {
        if (node.name && node.name.type === 'JSXIdentifier') {
          const tag = node.name.name;
          if (/^[A-Z]/.test(tag) && !isDefined(tag, scopes)) {
            issues.push({
              file: filePath,
              line: node.name.loc ? node.name.loc.start.line : 1,
              column: node.name.loc ? node.name.loc.start.column : 0,
              kind: 'undefined_jsx_component',
              name: tag,
              message: `Undefined JSX component '<${tag}>'`,
            });
          }
        } else if (node.name && node.name.type === 'JSXMemberExpression') {
          let root = node.name;
          while (root.object) root = root.object;
          if (root.type === 'JSXIdentifier' && !isDefined(root.name, scopes)) {
            issues.push({
              file: filePath,
              line: root.loc ? root.loc.start.line : 1,
              column: root.loc ? root.loc.start.column : 0,
              kind: 'undefined_jsx_component',
              name: root.name,
              message: `Undefined JSX component namespace '${root.name}'`,
            });
          }
        }
        for (const attr of node.attributes || []) visitExpr(attr, scopes, inJsx);
        return;
      }
      case 'MemberExpression':
      case 'OptionalMemberExpression': {
        visitExpr(node.object, scopes, inJsx);
        if (node.computed) visitExpr(node.property, scopes, inJsx);
        return;
      }
      case 'ObjectProperty': {
        if (node.computed) visitExpr(node.key, scopes, inJsx);
        visitExpr(node.value, scopes, inJsx);
        return;
      }
      case 'Identifier': {
        if (inJsx && !isDefined(node.name, scopes)) {
          issues.push({
            file: filePath,
            line: node.loc ? node.loc.start.line : 1,
            column: node.loc ? node.loc.start.column : 0,
            kind: 'undefined_jsx_identifier',
            name: node.name,
            message: `Undefined identifier '${node.name}' in JSX expression`,
          });
        }
        return;
      }
      default: {
        for (const key of Object.keys(node)) {
          if (key === 'loc' || key === 'start' || key === 'end' || key === 'type') continue;
          const child = node[key];
          if (child && typeof child === 'object') {
            visitExpr(child, scopes, inJsx);
          }
        }
      }
    }
  }

  visitExpr(ast.program, [rootScope], false);
  return issues;
}

function main() {
  const inputRaw = fs.readFileSync(0, 'utf8');
  const payload = JSON.parse(inputRaw);
  const parser = require(payload.parser_path);
  const allIssues = [];
  for (const f of payload.files || []) {
    const fileIssues = checkFile(f.path, f.content, parser);
    allIssues.push(...fileIssues);
  }
  process.stdout.write(JSON.stringify({ ok: true, issues: allIssues }));
}

main();
