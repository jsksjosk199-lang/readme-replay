// Mirror v0.12.0 line selection for a preview. No evaluation or shell parsing.
(() => {
  "use strict";
  const modes = new Map([
    ["bash", "bash"], ["sh", "bash"], ["shell", "bash"],
    ["powershell", "pwsh"], ["pwsh", "pwsh"],
    ["console", "console"], ["shell-session", "console"],
    ["python", "python"], ["py", "python"],
  ]);
  // The Python runner uses str.strip(), not ECMAScript trim().
  const space = /[\t-\r\x1c- \u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]/u;
  function strip(text) {
    let left = 0, right = text.length;
    while (left < right && space.test(text[left])) left++;
    while (right > left && space.test(text[right - 1])) right--;
    return text.slice(left, right);
  }
  const MAX_BYTES = 512 * 1024;
  const MAX_LINES = 30000;
  function check(text) {
    if (text.length > MAX_BYTES || new TextEncoder().encode(text).length > MAX_BYTES) return "size";
    if (text.includes("\0") || /[\ud800-\udfff]/u.test(text)) return "binary";
    if (/\r(?!\n)/.test(text)) return "cr";
    if (text.split("\n").length > MAX_LINES) return "lines";
    return "";
  }

  function classify(label, mode, closed, lines) {
    if (!closed) return "open";
    if (!mode) {
      const token = label.match(/^[a-z0-9-]+/i)?.[0]?.toLowerCase();
      if (modes.has(token)) return "metadata";
      if (/^(?:zsh|bat|ps1|fish|cmd|batch|terminal|shellscript|powershell-session|shellscript-session|python3|pycon|python-console)$/i.test(token)) return "unsupported";
      return "other";
    }
    if (!lines.some(s => strip(s))) return "empty";
    if (mode === "console") {
      const commands = lines.filter(line => line.startsWith("$ "));
      if (!commands.length) return "prompt";
      if (lines.some(line => line === ">" || line.startsWith("> "))) return "continuation";
      if (commands.some(line => !strip(line.slice(2)) || strip(line.slice(2)).endsWith("\\"))) return "incomplete";
    }
    return "ready";
  }

  function startsSession(value) {
    let offset = 0;
    while (offset < value.length && space.test(value[offset])) offset++;
    return value.startsWith(">>> ", offset);
  }

  function scan(text, transcripts = false) {
    const error = check(text);
    if (error) return { error, blocks: [] };
    const lines = text.replace(/^\uFEFF/, "").split("\n");
    const blocks = [];
    let active = null;
    function finish(number, closed) {
      const { label, start, body } = active;
      const transcript = transcripts && /^(?:pycon|python-console)$/i.test(label)
        && startsSession(body.join("\n"));
      const mode = transcript ? "python-transcript" : modes.get(label.toLowerCase()) || null;
      const why = classify(label, mode, closed, body);
      const promptLines = [];
      if (mode === "console" && why === "ready") {
        body.forEach((text, i) => {
          if (text.startsWith("$ ")) promptLines.push(start + 1 + i);
        });
      }
      blocks.push({
        label, mode, start, end: number, closed, why, promptLines,
        line: body.length ? start + 1 : start,
        last: closed ? number - 1 : number,
        body: body.join("\n") + "\n",
      });
      active = null;
    }
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].replace(/\r$/, "");
      if (active) {
        const close = /^ {0,3}([\x60]+|~+)[ \t]*$/.exec(line);
        if (close && close[1][0] === active.symbol && close[1].length >= active.length) {
          finish(i + 1, true);
        } else {
          const offset = Math.min(active.indent, /^ {0,3}/.exec(line)[0].length);
          active.body.push(line.slice(offset));
        }
        continue;
      }
      const open = /^( {0,3})(\x60{3,}|~{3,})([^\n]*)$/.exec(line);
      if (!open || (open[2][0] === "\x60" && open[3].includes("\x60"))) continue;
      active = { label: strip(open[3]), start: i + 1, indent: open[1].length,
        symbol: open[2][0], length: open[2].length, body: [] };
    }
    if (active) finish(lines.length, false);
    return { blocks, error: "" };
  }

  function compare(current, previous = null, transcripts = false) {
    const target = scan(current, transcripts);
    if (target.error || previous === null) return target;
    const base = scan(previous, transcripts);
    if (base.error) return { error: base.error, blocks: [], baseError: true };
    // Kept in memory so comparing individual steps needs no second scan.
    target.earlier = base.blocks;
    const indexed = new Map();
    const key = b => b.mode + "\n" + b.body;
    for (const b of base.blocks) {
      if (b.why !== "ready") continue;
      const k = key(b);
      if (!indexed.has(k)) indexed.set(k, []);
      indexed.get(k).push(b.line);
    }
    for (const b of target.blocks) {
      if (b.why !== "ready") continue;
      const matches = indexed.get(key(b)) || [];
      b.matches = matches.length;
      b.oldLine = b.matches === 1 ? matches[0] : null;
      b.alternatives = matches.slice(0, 6);
    }
    return target;
  }

  // A hint for the reader only. Selection still depends on the full label.
  function transcriptHint(block) {
    if (!block || !block.closed || !startsSession(block.body)) return "";
    if (block.mode === "python-transcript") return "session";
    if (/^(?:pycon|python-console)$/i.test(block.label)) return "display";
    return block.mode === "python" ? "prompts" : "";
  }

  function command(block) {
    if (!block || block.why !== "ready") return "";
    const line = block.mode === "console" ? block.promptLines?.[0] : block.line;
    if (!Number.isSafeInteger(line) || line < 1) return "";
    // Only controlled switches and a parsed positive line number enter the command.
    const cli = block.mode === "python-transcript" ? "readme-replay-preview.pyz" : "readme-replay.pyz";
    return "python " + cli + " inspect --repo . --line " + line +
      (block.mode === "python-transcript" ? " --python-transcript" : "") +
      (block.mode === "python" ? " --python-example" : "") +
      (block.matches === 1 ? " --base HEAD~1" : "");
  }
  function reviewCommand(block) {
    const inspect = command(block);
    return inspect ? inspect + " --save-review replay-review.json" : "";
  }
  // Audit looks at the first, whitespace-separated token. Suggest only known
  // command names. Never put an argument or an unchecked program in a shell.
  function inventory(block) {
    if (!block || block.why !== "metadata" || !/^(?:sh|bash|shell)[ \t]/i.test(block.label)) return "";
    const tools = ["npm", "npx", "pnpm", "yarn", "bun", "deno", "vlt", "gh", "cargo", "pip", "node", "python"];
    for (const line of block.body.split("\n")) {
      const token = strip(line).replace(/^\$ /, "").split(/[ \t]/, 1)[0];
      const name = tools.find(value => value === token);
      if (name) return "python readme-replay.pyz audit --repo . --scan README.md --command " + name + " --inventory-only";
    }
    return "";
  }
  // Many lines in one edit can otherwise make a textarea insert them one by
  // one. Leave ordinary typing and small pastes to the native editor.
  function bulkEdit(value, start, end, text) {
    if (typeof text !== "string" || text.length < 4096 || !text.includes("\n")) return null;
    if (text.length > MAX_BYTES * 2) return { error: "size" };
    const inserted = text.replace(/\r\n/g, "\n");
    if (value.length - (end - start) + inserted.length > MAX_BYTES) return { error: "size" };
    const error = check(value.slice(0,start) + inserted + value.slice(end));
    return error ? { error } : { inserted };
  }

  // The first imported document replaces the practice pair, in either order.
  // Keep the opposite input if the reader has already edited or opened it.
  function replaceVersion(pair, practice, side, text, imported) {
    const other = 1 - side;
    const clearOther = practice[other] && (imported || (!pair[side] && text.length > 0));
    // Some browsers emit many input events for one multiline insertion.
    // Identical text still counts as an edit when it replaces a sample.
    if (!clearOther && !practice[side] && text === pair[side]) return false;
    if (clearOther) {
      pair[other] = "";
      practice[other] = false;
    }
    pair[side] = text;
    practice[side] = false;
    return true;
  }

  // Expose fixed categories only. The shareable note needs neither source
  // strings nor positions, match counts, labels, commands or filenames.
  function outcome(block) {
    if (!block) return ["none", ""];
    if (block.why !== "ready") {
      const reasons = ["metadata", "unsupported", "empty", "open", "prompt", "continuation", "incomplete"];
      return [reasons.includes(block.why) ? block.why : "other", ""];
    }
    const current = block.mode === "python-transcript" ? "transcript" :
      block.mode === "python" ? "python" : "ready";
    if (block.matches === undefined) return [current, ""];
    if (block.matches === 0) return [current, "missing"];
    if (block.matches > 1) return [current, "ambiguous"];
    return [current, block.line === block.oldLine ? "same" : "moved"];
  }
  const api = { MAX_BYTES, MAX_LINES, check, scan, compare, command, reviewCommand, inventory, transcriptHint, bulkEdit, replaceVersion, outcome };
  if (typeof module === "object" && module.exports) module.exports = api;
  else window.ReplayFences = api;
})();
