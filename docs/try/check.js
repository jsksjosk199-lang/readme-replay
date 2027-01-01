// Text-only counterpart of run --expect and --expect-line. Never evaluate a sample.
(() => {
  "use strict";
  const encoder = new TextEncoder();
  const blank = /^[\t-\r\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
  const size = 256 * 1024;

  function compare(output, expected, nonzero = false) {
    if (output.length > size || encoder.encode(output).length > size) return { error: "size" };
    if (expected.length > 16384 || encoder.encode(expected).length > 16384) return { error: "length" };
    if (blank.test(expected) || /[\r\n\0]/.test(expected)) return { error: "line" };
    if (/[\ud800-\udfff]/u.test(expected) || /[\ud800-\udfff]/u.test(output)) return { error: "encoding" };
    const contains = output.includes(expected);
    const rows = output.split("\n");
    let line = null;
    for (let i = 0; i < rows.length; i++) {
      const body = i + 1 < rows.length && rows[i].endsWith("\r") ? rows[i].slice(0, -1) : rows[i];
      if (body === expected) {
        line = i + 1;
        break;
      }
    }
    const status = match => nonzero ? "nonzero_exit" : match ? "pass" : "missing_expected_stdout";
    return { contains: status(contains), exact: status(line !== null), line };
  }
  if (typeof module === "object" && module.exports) module.exports = compare;
  else window.compareOutput = compare;
})();
