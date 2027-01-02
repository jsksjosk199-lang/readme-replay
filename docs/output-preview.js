// A text-only preview of parse_expect_all and missing_literals in replay.py.
(() => {
  "use strict";
  // Like tail -n 1 on LF/CRLF output. A blank last line must stay blank.
  function lastLine(text) {
    const lines = text.replace(/\r\n?/g, "\n").split("\n");
    if (lines[lines.length - 1] === "") lines.pop();
    return lines.pop() || "";
  }
  function preview(stdout, required, lastOnly = false) {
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
    if (lastOnly) stdout = lastLine(stdout);
    const missing = [];
    items.forEach((item, i) => {
      if (!stdout.includes(item)) missing.push(i + 1);
    });
    return { json, missing, total: items.length };
  }

  // Compare known, synthetic terminal records only. Never infer IDs from pasted text.
  const attempts = [
    { key: "split", rows: [["A", "ready", 30], ["B", "failed", 3]] },
    { key: "first", rows: [["A", "ready", 3], ["B", "failed", 30]] },
    { key: "last",  rows: [["A", "ready", 30], ["B", "ready", 3]] },
    { key: "runs", target: "R2/B", rows: [["R1/B", "ready", 3], ["R2/B", "failed", 3]] },
  ].map(({key, rows, target = "B"}) => ({
    key, target,
    log: rows.map(([id, status, total]) => id + " status=" + status + " total=" + total + " items").join("\n"),
    hits: rows.filter(([, status, total]) => status === "ready" && total === 3).map(([id]) => id)
  }));
  // Starter at 483fcc1 (issue #2). The fifth report includes its diagnostics.
  const expectedLinks = "New problems: 0.\nPossible retargets: 1.";
  const linkCases = [
    ["original", 0, 1], ["restored", 0, 0], ["broken", 1, 1], ["both", 1, 0],
  ].map(([key, problems, moves]) => ({
    key, required: expectedLinks,
    stdout: "New problems: " + problems + ". No longer reported: 0. Possible retargets: " + moves + ".",
  }));
  linkCases.push({
    key: "filename", required: expectedLinks,
    stdout: "index.md:5: missing docs/New problems: 0.md\nindex.md:3: check guide.md#setup (review #setup-1) [guide.md before line 1, now lands on line 1, same section body on line 5]\nNew problems: 1. No longer reported: 0. Possible retargets: 1.",
  });
  if (typeof module === "object" && module.exports) {
    module.exports = preview;
    module.exports.attempts = attempts;
    module.exports.linkCases = linkCases;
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
  const choices = byId("attempt-options").querySelectorAll("button");
  const linkChoices = byId("link-options").querySelectorAll("button");
  if (zh) byId("link-options").setAttribute("aria-label", "链接报告示例");
  let linkExample = null;
  const scope = byId("check-scope");
  const all = byId("scope-all");
  const last = byId("scope-last");
  if (zh) scope.querySelector('[role="group"]').setAttribute("aria-label", "选择检查范围");
  let lastOnly = false;
  if (zh) byId("attempt-options").setAttribute("aria-label", "尝试示例");
  function explainExample() {
    if (linkExample && (stdout.value !== linkExample.stdout || required.value !== linkExample.required)) {
      linkExample = null;
      document.querySelector(".lang").href = (zh ? "./" : "?lang=zh") + "#try-output";
    }
    byId("link-demo").hidden = !linkExample;
    if (linkExample) {
      section.dataset.example = "links";
      byId("trap").hidden = byId("attempt-demo").hidden = true;
      linkChoices.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.linkCase === linkExample.key)));
      title.textContent = zh ? "五次都返回 0，哪份结果对？" : "All five exited 0. Which report matches?";
      intro.textContent = zh
        ? "我们希望看到 1 处跳转变化，且没有新增问题。试试第五个示例，比较整段输出和末行。"
        : "The example should flag one possible section move and zero new problems. Try the filename example and compare both scopes.";
      const messages = {
        filename: ["The filename supplies “New problems: 0.” The last line reports one new problem.",
          "文件名里出现了 New problems: 0.，末行却显示新增了 1 个问题。"],
        original: ["Both checks pass. The move appears and there are no new problems.", "两项都满足。发现一处跳转变化，没有新增问题。"],
        restored: ["The original guide is back. Check #2 catches the missing move.", "指南已还原。第 2 项发现预期中的跳转变化消失了。"],
        both: ["Both checks fail. There’s a new broken link (#1) and the expected move is gone (#2).",
          "两项都没通过。第 1 项发现了新增断链，第 2 项发现预期中的跳转变化消失了。"],
        broken: ["The move is still there. Only check #1 catches the added broken link.", "仍能看到一处跳转变化。只有第 1 项发现了新增的断链。"],
      };
      byId("link-verdict").textContent = messages[linkExample.key][zh ? 1 : 0];
      return;
    }
    const active = stdout.value === misleading &&
      (required.value === weak || required.value === specific);
    byId("trap").hidden = !active;
    const trial = attempts.find(item => item.log === stdout.value && required.value === specific);
    byId("attempt-demo").hidden = !trial;
    if (trial) {
      section.dataset.example = "attempts";
      choices.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.run === trial.key)));
      const matched = trial.hits.includes(trial.target);
      if (trial.key === "runs") {
        title.textContent = zh ? "两轮都有 B，哪一轮成功了？" : "Both runs have a retry B. Which one passed?";
        intro.textContent = zh
          ? "同一条命令打印了两轮日志。只检查第二轮的 B（R2/B）是否为 ready 且数量为 3。"
          : "One command prints two runs. We need retry B in the second run (R2/B) to be ready with 3 items.";
        byId("attempt-verdict").textContent = zh
          ? (matched ? "R2/B 通过。" : "只有 R1/B 成功。R2/B 的状态为 failed，不能沿用第一轮的结果。")
          : (matched ? "R2/B passes." : "Only R1/B passes. R2/B failed. Select the run before checking B.");
        return;
      }
      title.textContent = zh ? "两项都匹配，来自同一次尝试吗？" : "Two matches. Did they come from the same attempt?";
      intro.textContent = zh
        ? "A 先运行，B 是重试。每次尝试只保留一条最终记录。要求状态为 ready，数量为 3。"
        : "A ran first. B is the retry. Each has one final record. We want ready and 3 items together.";
      const any = trial.hits.join(", ");
      byId("attempt-verdict").textContent = zh
        ? (any ? "只有 " + any + " 同时满足两项。" : "两次都未同时满足。") + (matched ? "指定 B 时通过。" : "指定 B 时不通过。")
        : (any ? "Only " + any + " qualifies. " : "Neither attempt qualifies. ") + (matched ? "Requiring B passes." : "Requiring B fails.");
      return;
    }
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
    const whole = preview(stdout.value, required.value);
    const canFilter = !whole.error && !["attempts", "near-miss"].includes(section.dataset.example)
      && stdout.value.replace(/\n$/, "").includes("\n");
    scope.hidden = !canFilter;
    if (!canFilter) lastOnly = false;
    let check = whole;
    if (canFilter) {
      const ending = preview(stdout.value, required.value, true);
      const count = item => (item.total - item.missing.length) + " / " + item.total;
      all.querySelector("span").textContent = count(whole);
      last.querySelector("span").textContent = count(ending);
      all.setAttribute("aria-pressed", String(!lastOnly));
      last.setAttribute("aria-pressed", String(lastOnly));
      if (lastOnly) check = ending;
    }
    // Language links only carry the selected, known example. Never copy editor contents.
    if (linkExample) {
      const target = zh ? "?case=links" : "?lang=zh&case=links";
      document.querySelector(".lang").href = target + "&report=" + linkExample.key
        + (lastOnly ? "&scope=last" : "") + "#try-output";
    }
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
    if (linkExample?.key === "filename" && !lastOnly) {
      result.dataset.state = "misleading";
      result.textContent = zh ? "整段输出匹配 2 / 2，但第 1 项来自文件名。请试试“只看末行”。"
        : "Whole output matched 2 / 2, but #1 came from a filename. Try Last line.";
      return;
    }
    if (section.dataset.example === "attempts") {
      result.textContent = (zh ? "整段输出 · --expect-all 匹配 " : "Whole output · --expect-all matched ") + count;
      return;
    }
    result.textContent = missing.length
      ? (zh ? "已匹配 " + count + "，缺少 " + ids : count + " matched · Missing " + ids)
      : (zh ? "全部匹配 " + count : "All matched · " + count);
    if (canFilter) {
      const label = lastOnly ? (zh ? "末行" : "Last line") : (zh ? "整段输出" : "Whole output");
      result.textContent = label + " · " + result.textContent;
    }
  }
  all.addEventListener("click", () => { lastOnly = false; update(); });
  last.addEventListener("click", () => { lastOnly = true; update(); });
  function sample(complete) {
    lastOnly = false;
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
  function showLinks(key, useLast = false) {
    const entry = linkCases.find(item => item.key === key);
    if (!entry) return;
    linkExample = entry;
    lastOnly = useLast;
    stdout.value = entry.stdout;
    required.value = entry.required;
    update();
  }
  byId("check-links").addEventListener("click", () => showLinks("broken"));
  linkChoices.forEach(b => b.addEventListener("click", () => showLinks(b.dataset.linkCase)));
  function showAttempts(key) {
    const selected = attempts.find(item => item.key === key);
    if (!selected) return;
    stdout.value = selected.log;
    required.value = specific;
    update();
  }
  byId("check-attempts").addEventListener("click", () => showAttempts("split"));
  choices.forEach(button => button.addEventListener("click", () => showAttempts(button.dataset.run)));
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
  const preset = new URLSearchParams(location.search).get("case");
  if (["links","near-miss","attempts","runs"].includes(preset)) {
    if (preset === "links") {
      const report = new URLSearchParams(location.search).get("report");
      showLinks(linkCases.some(item => item.key === report) ? report : "broken",
        new URLSearchParams(location.search).get("scope") === "last");
    }
    else if (preset === "near-miss") nearMiss();
    else showAttempts(preset === "runs" ? "runs" : "split");
    if (preset !== "links") {
      document.querySelector(".lang").href =
        (zh ? "?case=" : "?lang=zh&case=") + preset + "#try-output";
    }
  } else {
    update();
  }
  byId("try-link").hidden = false;
  byId("try-output").hidden = false;
  if (location.hash === "#try-output") byId("try-output").scrollIntoView();
})();
