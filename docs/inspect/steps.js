// Compare simple POSIX command lines as data. Nothing here evaluates a shell.
// Follow examples/compare_readmes.py --steps and audit.direct_argv. Only
// positions and counts leave compare(), including on incomplete input.
(() => {
  "use strict";
  const reserved = new Set([
    "if", "then", "elif", "else", "fi", "for", "in", "while", "until",
    "do", "done", "case", "esac", "select", "function", "time", "coproc",
  ]);

  function words(text) {
    if (!/^[A-Za-z0-9][A-Za-z0-9_.-]*(?:[ \t]|$)/.test(text) ||
        /[\x00-\x08\x0a-\x1f]/.test(text)) return null;
    const argv = [];
    let word = "", started = false, quote = "";
    function finish() {
      if (started) argv.push(word);
      started = false;
      word = "";
    }
    for (let i = 0; i < text.length; ++i) {
      const ch = text[i];
      if (quote === "'") {
        if (ch === "'") quote = "";
        else word += ch;
      } else if (quote === '"') {
        if (ch === '"') quote = "";
        else if (ch === "\\") {
          if (++i === text.length) return null;
          if (!/[$\x60"\\]/.test(text[i])) word += "\\";
          word += text[i];
        } else if (ch === "$" || ch === "\x60") return null;
        else word += ch;
      } else if (ch === " " || ch === "\t") {
        finish();
      } else if (ch === "#" && !started) {
        break;
      } else {
        if (/[$\x60*?[\]{}&;|<>()]/.test(ch) || (ch === "~" && !started)) return null;
        started = true;
        if (ch === "'" || ch === '"') quote = ch;
        else if (ch === "\\") {
          if (++i === text.length) return null;
          word += text[i];
        } else word += ch;
      }
    }
    if (quote) return null;
    finish();
    return argv.length && !reserved.has(argv[0]) ? argv : null;
  }

  function parse(block, side) {
    const incomplete = line => ({ kind: "incomplete", side, line });
    if (!block || block.why !== "ready" || block.mode !== "bash") return incomplete(null);
    const calls = [];
    let number = block.line;
    for (const row of block.body.split("\n")) {
      const line = number++;
      const text = row.replace(/^[ \t]+/, "");
      if (!text || text.startsWith("#")) continue;
      if (calls.length === 10000) return incomplete(line);
      const argv = words(text);
      if (!argv) return incomplete(line);
      calls.push({ line, argv });
    }
    return calls.length ? { calls } : incomplete(null);
  }

  function compare(earlier, current) {
    const before = parse(earlier, "earlier");
    if (!before.calls) return before;
    const after = parse(current, "current");
    if (!after.calls) return after;
    // Validate both blocks before reporting any partial comparison.
    const count = Math.max(before.calls.length, after.calls.length);
    for (let i = 0; i < count; ++i) {
      const a = before.calls[i], b = after.calls[i];
      let token = null;
      if (a && b) {
        const size = Math.max(a.argv.length, b.argv.length);
        let k = 0;
        while (k < size && a.argv[k] === b.argv[k]) ++k;
        if (k === size) continue;
        token = k + 1;
      }
      return {
        kind: "different", step: i + 1, token,
        earlierLine: a?.line ?? null, currentLine: b?.line ?? null,
      };
    }
    return { kind: "same", count };
  }
  if (typeof module === "object" && module.exports) module.exports = { compare };
  else window.ReplaySteps = { compare };
})();
