// Parses every Mermaid diagram in the topic pages with the same major version of
// Mermaid the website loads (MkDocs Material uses mermaid@11), and fails if any
// diagram has a syntax error, which would show as an error box instead of a diagram.
// It also flags flowchart `style` lines for nodes that the diagram never defines:
// Mermaid draws those as stray empty boxes instead of reporting them.
//
// Run from the repository root:
//   npm install --no-save --no-package-lock --prefix website/checks mermaid@11 jsdom
//   node website/checks/mermaid.mjs
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { JSDOM } from "jsdom";

const FOLDERS = ["CN", "DBMS", "OOPS", "OS_COA", "REST_API", "System_Design"];
const FILES = ["README.md", "CONTRIBUTING.md"];

const { window } = new JSDOM("<!doctype html><html><body></body></html>", { pretendToBeVisual: true });
// Mermaid expects a browser; parsing needs only a DOM, which jsdom provides.
for (const key of ["window", "document", "Element", "HTMLElement", "SVGElement", "DOMParser", "MutationObserver"]) {
  const value = key === "window" ? window : window[key];
  Object.defineProperty(globalThis, key, { value, configurable: true, writable: true });
}
const { default: mermaid } = await import("mermaid");
mermaid.initialize({ startOnLoad: false });

function* markdownFiles() {
  for (const folder of FOLDERS) {
    for (const name of readdirSync(folder).sort()) {
      if (name.endsWith(".md")) yield join(folder, name);
    }
  }
  yield* FILES;
}

function diagrams(path) {
  const found = [];
  let fence = null, isMermaid = false, start = 0, body = [];
  readFileSync(path, "utf8").split("\n").forEach((line, i) => {
    const m = line.match(/^\s*(`{3,}|~{3,})\s*(\S*)/);
    if (fence) {
      if (m && m[1][0] === fence[0] && m[1].length >= fence.length && !m[2]) {
        if (isMermaid) found.push({ line: start, code: body.join("\n") });
        fence = null;
      } else {
        body.push(line);
      }
    } else if (m) {
      fence = m[1];
      isMermaid = m[2] === "mermaid";
      start = i + 1;
      body = [];
    }
  });
  return found;
}

// Flowchart `style X ...` lines whose node X appears nowhere else in the diagram.
function undefinedStyledNodes(code) {
  if (!/^\s*(graph|flowchart)\b/m.test(code)) return [];
  const other = code.split("\n").filter((l) => !/^\s*(style|class|classDef|linkStyle)\s/.test(l)).join("\n");
  return [...code.matchAll(/^\s*style\s+([\w-]+)\s/gm)]
    .map((m) => m[1])
    .filter((id) => !new RegExp(`(^|[^\\w-])${id}([^\\w-]|$)`, "m").test(other));
}

let count = 0, failed = 0;
for (const path of markdownFiles()) {
  for (const { line, code } of diagrams(path)) {
    count++;
    const stray = undefinedStyledNodes(code);
    if (stray.length) {
      failed++;
      console.log(`::error file=${path},line=${line}::Mermaid style for undefined node`);
      console.log(`${path}:${line}\n    style for a node the diagram never defines: ${stray.join(", ")}\n`);
      continue;
    }
    try {
      await mermaid.parse(code);
    } catch (err) {
      failed++;
      const message = String(err?.message ?? err).split("\n").slice(0, 4).join("\n    ");
      console.log(`::error file=${path},line=${line}::Mermaid syntax error`);
      console.log(`${path}:${line}\n    ${message}\n`);
    }
  }
}
console.log(`Checked ${count} Mermaid diagrams: ${failed} with errors.`);
process.exit(failed ? 1 : 0);
