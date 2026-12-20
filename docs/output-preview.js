// A text-only preview of parse_expect_all and missing_literals in replay.py.
(() => {
  "use strict";
  function preview(stdout, required) {
    if (stdout.length > 262144) return { error: "sample" };
    if (required.length > 16384) return { error: "size" };
    const items = required.replace(/\r\n?/g, "\n").replace(/\n$/, "").split("\n");
    if (items.length < 2 || items.length > 32) return { error: "count" };
    // Match Python str.strip() for blank lines. Preserve significant spaces.
    const blank = /^[\t-\r\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
    if (items.some(item => blank.test(item))) return { error: "blank" };
    if (new Set(items).size !== items.length) return { error: "duplicate" };
    if (/[\ud800-\udfff]/u.test(required) || /[\ud800-\udfff]/u.test(stdout)) {
      return { error: "encoding" };
    }
    const json = JSON.stringify(items);
    if (new TextEncoder().encode(json).length > 16384) return { error: "size" };
    const missing = [];
    items.forEach((item, i) => {
      if (!stdout.includes(item)) missing.push(i + 1);
    });
    return { json, missing, total: items.length };
  }

  if (typeof module === "object" && module.exports) {
    module.exports = preview;
    return;
  }
  const byId = id => document.getElementById(id);
  const zh = document.documentElement.lang === "zh-CN";
  const errors = {
    sample: zh ? "请截取较短的输出片段，预览最多支持 262,144 个 UTF-16 代码单元。" :
      "Shorten the sample to at most 262,144 UTF-16 code units.",
    count: zh ? "请填 2 至 32 行要检查的文字。" : "Enter between 2 and 32 lines of required text.",
    blank: zh ? "请删掉空白行。" : "Remove blank lines from the required text.",
    duplicate: zh ? "要检查的文字有重复，请每项只填一次。" : "Remove duplicate lines of required text.",
    size: zh ? "JSON 参数超过 16 KiB，请缩短要检查的文字。" : "Shorten the required text. The JSON value must fit in 16 KiB.",
    encoding: zh ? "请使用有效的 Unicode 文字。" : "Enter valid Unicode text.",
  };
  const stdout = byId("check-stdout");
  const required = byId("check-items");
  const result = byId("check-result");
  const json = byId("check-json");
  const copy = byId("check-copy");
  const feedback = byId("copy-state");
  const jump = byId("check-jump");
  let pending = [], current = 0;
  function markNext() {
    jump.hidden = !pending.length;
    if (pending.length) jump.textContent = zh
      ? "选中缺失的第 " + pending[current] + " 项"
      : "Select missing item #" + pending[current];
  }
  function update() {
    const check = preview(stdout.value, required.value);
    pending = check.missing || [];
    current = 0;
    markNext();
    feedback.textContent = "";
    json.value = check.json || "";
    copy.disabled = Boolean(check.error);
    if (check.error) {
      result.dataset.state = "invalid";
      result.textContent = errors[check.error];
      return;
    }
    const { total, missing } = check;
    const count = (total - missing.length) + " / " + total;
    const ids = missing.map(i => "#" + i).join(zh ? "、" : ", ");
    result.dataset.state = missing.length ? "missing" : "pass";
    result.textContent = missing.length
      ? (zh ? "已匹配 " + count + "，缺少 " + ids : count + " matched · Missing " + ids)
      : (zh ? "全部匹配 " + count : "All matched · " + count);
  }
  function sample(complete) {
    stdout.value = complete ? "ready\ntotal=3" : "ready";
    required.value = "ready\ntotal=3";
    update();
  }

  stdout.addEventListener("input", update);
  required.addEventListener("input", update);
  jump.addEventListener("click", () => {
    if (!pending.length) return;
    const lines = required.value.split("\n");
    const line = pending[current] - 1;
    const start = lines.slice(0, line).reduce((length, item) => length + item.length + 1, 0);
    required.focus();
    required.setSelectionRange(start, start + lines[line].length);
    current = (current + 1) % pending.length;
    markNext();
  });
  byId("check-fail").addEventListener("click", () => sample(false));
  byId("check-pass").addEventListener("click", () => sample(true));
  copy.addEventListener("click", async () => {
    const value = json.value;
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      if (value === json.value) feedback.textContent = zh ? "已复制 JSON。" : "JSON copied.";
    } catch {
      if (value !== json.value) return;
      json.focus();
      json.select();
      feedback.textContent = zh ? "已选中 JSON，请手动复制。" : "JSON selected. Copy it manually.";
    }
  });
  update();
  byId("try-link").hidden = false;
  byId("try-output").hidden = false;
  if (location.hash === "#try-output") byId("try-output").scrollIntoView();
})();
