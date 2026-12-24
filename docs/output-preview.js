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
  const section = byId("try-output");
  const title = byId("try-heading");
  const intro = byId("try-intro");
  const defaults = [title.textContent, intro.textContent];
  const misleading = "status=not ready\ntotal=30 items";
  const weak = "ready\ntotal=3";
  const specific = "status=ready\ntotal=3 items";
  const tighten = byId("check-tighten");
  function explainExample() {
    const active = stdout.value === misleading &&
      (required.value === weak || required.value === specific);
    byId("trap").hidden = !active;
    if (!active) {
      delete section.dataset.example;
      [title.textContent, intro.textContent] = defaults;
      return;
    }
    section.dataset.example = "near-miss";
    title.textContent = zh ? "说好 3 件，为什么 30 件也通过了？" : "You asked for 3 items. Why did 30 pass?";
    intro.textContent = zh
      ? "假设一切就绪，数量应为 3。实际结果是未就绪，数量为 30。"
      : "We expect a ready status and 3 items. The output says the opposite and lists 30.";
    const stronger = required.value === specific;
    byId("trap-note").textContent = stronger
      ? (zh ? "现在两项都被拦住了。只改了检查条件，原始输出没动。若要严格核对字段，请解析输出。"
            : "Both checks now catch the mismatch. The output is unchanged. Parse fields for exact comparisons.")
      : (zh ? "not ready 里有 ready，total=30 里有 total=3。只找这两段文字就会误判。"
            : "The text “not ready” contains “ready”, and “total=30” contains “total=3”. Both short strings match.");
    tighten.textContent = stronger
      ? (zh ? "换回原来的检查" : "Restore the short checks")
      : (zh ? "把两条检查写得更具体" : "Make both checks more specific");
  }
  let pending = [], current = 0;
  function markNext() {
    jump.hidden = !pending.length;
    if (pending.length) jump.textContent = zh
      ? "选中缺失的第 " + pending[current] + " 项"
      : "Select missing item #" + pending[current];
  }
  function update() {
    explainExample();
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
  function nearMiss() {
    stdout.value = misleading;
    required.value = weak;
    update();
  }
  byId("check-miss").addEventListener("click", nearMiss);
  tighten.addEventListener("click", () => {
    if (stdout.value !== misleading || ![weak, specific].includes(required.value)) return;
    required.value = required.value === weak ? specific : weak;
    update();
  });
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
  if (new URLSearchParams(location.search).get("case") === "near-miss") {
    nearMiss();
    document.querySelector(".lang").href =
      (zh ? "?case=near-miss" : "?lang=zh&case=near-miss") + "#try-output";
  } else {
    update();
  }
  byId("try-link").hidden = false;
  byId("try-output").hidden = false;
  if (location.hash === "#try-output") byId("try-output").scrollIntoView();
})();
