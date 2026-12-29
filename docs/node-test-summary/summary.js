// A local preview of node_test_summary and the exit/count decision in replay.py.
// No command is run here. The caller supplies the outer process result.
(() => {
  "use strict";
  const fields = ["tests", "suites", "pass", "fail", "cancelled", "skipped", "todo"];
  const utf8 = new TextEncoder();
  const maxBytes = 262144;

  function parse(text) {
    let marker = "", index = 0, complete = false;
    const counts = {};
    const rows = text.split("\n");
    for (let i = 0; i < rows.length; i++) {
      let line = rows[i];
      const bad = reason => ({ reason, line: i + 1 });
      // Python's readline(65536) ignores a long preamble line as a unit.
      if (line.length >= 16384 && utf8.encode(line).length >= 65536) {
        if (marker) return bad("long");
        continue;
      }
      if (line.endsWith("\r")) line = line.slice(0, -1);
      if (line === "") continue;
      if (!marker) {
        if (line.startsWith("ℹ tests ")) marker = "ℹ ";
        else if (line.startsWith("# tests ")) marker = "# ";
        else continue;
      }
      if (complete) return bad("extra");
      const field = fields[index] || "duration_ms";
      const prefix = marker + field + " ";
      if (!line.startsWith(prefix)) return { ...bad("field"), field };
      const digits = line.slice(prefix.length);
      if (index === fields.length) {
        if (!/^[0-9]+(?:\.[0-9]+)?$/u.test(digits)) return bad("duration");
        complete = true;
      } else {
        if (!/^(?:0|[1-9][0-9]{0,8})$/u.test(digits)) return bad("count");
        counts[field] = Number(digits);
        index++;
      }
    }
    if (!marker) return { reason: text.includes("\x1b[") ? "color" : "missing" };
    if (!complete) return { reason: "short", field: fields[index] || "duration_ms" };
    const total = fields.slice(2).reduce((sum, key) => sum + counts[key], 0);
    if (counts.tests !== total) return { reason: "total" };
    return { counts, format: marker === "# " ? "TAP" : "spec" };
  }

  function check(text, minimum, nonzero) {
    if (typeof minimum !== "string" || !/^[1-9][0-9]{0,8}$/u.test(minimum)) {
      return { error: "minimum" };
    }
    if (text.length > maxBytes || utf8.encode(text).length > maxBytes) return { error: "size" };
    if (/[\ud800-\udfff]/u.test(text)) return { error: "unicode" };
    const result = parse(text);
    const c = result.counts;
    let status;
    if (nonzero) status = "nonzero_exit";
    else if (!c) status = "invalid_node_summary";
    else if (c.fail || c.cancelled || c.pass < Number(minimum)) status = "node_check_failed";
    else status = "pass";
    // A passing total cannot tell us whether a required test was skipped.
    const reviewOmissions = status === "pass" && (c.skipped > 0 || c.todo > 0);
    return { ...result, minimum: Number(minimum), nonzero, status, reviewOmissions };
  }
  if (typeof module === "object" && module.exports) module.exports = check;
  else window.checkNodeSummary = check;
})();
