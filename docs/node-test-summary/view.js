(() => {
  "use strict";
  const id = key => document.getElementById(key);
  const editor = id("stdout");
  const floor = id("minimum");
  const exit = id("exit");
  const flag = id("flag");
  let activeSample = "";
  const samples = [...document.querySelectorAll("[data-case]")];
  const labels = [...document.querySelectorAll("[data-zh]")];
  const original = labels.map(el => el.textContent);
  const heading = document.querySelector("h1");
  const lead = document.querySelector(".lead");
  const defaultIntro = [heading.textContent, lead.textContent];
  const title = document.title;
  let zh = new URLSearchParams(location.search).get("lang") === "zh" ||
    (!location.search && document.documentElement.lang === "zh-CN");
  const t = (en, cn) => zh ? cn : en;
  // Node 24.24.0 footers, with test names and other stdout omitted.
  // Columns: reporter, test count, passes, failures, skips, todo, ms, minimum.
  const cases = {
    spec: ["ℹ", 3, 3, 0, 0, 0, "159.8322", 3],
    tap: ["#", 3, 3, 0, 0, 0, "187.2598", 3],
    empty: ["ℹ", 0, 0, 0, 0, 0, "43.927", 1],
    pilot: ["#", 4, 3, 0, 1, 0, "132.0997", 3],
    named: ["#", 3, 3, 0, 0, 0, "150.704", 3],
    filter: ["ℹ", 1, 1, 0, 0, 0, "295.5686", 1],
    hit: ["ℹ", 1, 1, 0, 0, 0, "294.4544", 1],
    pnpm: ["ℹ", 1, 1, 0, 0, 0, "116.201612", 1],
    seats: ["ℹ", 1, 1, 0, 0, 0, "201.559662", 1],
    skips: ["ℹ", 3, 1, 0, 1, 1, "358.1106", 3],
    failed: ["#", 2, 1, 1, 0, 0, "382.4869", 1],
  };

  function sample(name, keepMinimum = false) {
    const [mark, tests, pass, fail, skip, todo, ms, need] = cases[name];
    editor.value = [
      "tests " + tests, "suites 0", "pass " + pass, "fail " + fail,
      "cancelled 0", "skipped " + skip, "todo " + todo, "duration_ms " + ms,
    ].map(s => mark + " " + s + "\n").join("");
    editor.scrollTop = 0;
    editor.scrollLeft = 0;
    if (!keepMinimum) floor.value = String(need);
    exit.value = fail ? "nonzero" : "zero";
    markSample(name);
    update();
  }

  function markSample(name) {
    activeSample = name;
    const button = {hit: "filter", named: "pilot", seats: "pnpm"}[name] || name;
    samples.forEach(el => el.setAttribute("aria-pressed", String(el.dataset.case === button)));
  }

  function showPackage() {
    const seats = activeSample === "seats";
    const visible = seats || activeSample === "pnpm";
    const panel = id("workspace-tools");
    panel.hidden = !visible;
    if (!visible) return;
    heading.textContent = t("One pass. Which package ran?", "通过了 1 项，跑的是哪个包？");
    lead.textContent = t("The guide promises a seat reservation test. Both filters find a package and both commands exit 0. Change the filter and watch the output.",
      "指南要测的是座位预订。两个筛选条件都能找到包，退出码也都是 0。切换包名，看看输出变了什么。");
    panel.dataset.verdict = seats ? "pass" : "hold";
    id("package-verdict").textContent = seats ? t("Expected package", "目标包") : t("Wrong package", "选错包");
    const command = id("package-command");
    const tokens = ["pnpm", "--filter", seats ? "@demo/seats" : "@demo/clock", "--fail-if-no-match", "test"];
    command.replaceChildren();
    for (const word of tokens) {
      if (command.childElementCount) command.append(" ");
      const part = document.createElement("span");
      part.textContent = word;
      command.append(part);
    }
    id("package-detail").textContent = seats
      ? t("The reservation check printed “reservation total confirmed”. The pass count is still 1.",
          "座位预订测试打印了 reservation total confirmed。通过数仍然是 1。")
      : t("The clock test printed “time format confirmed”. The reservation check never ran.",
          "时间格式测试打印了 time format confirmed。座位预订测试没有执行。");
    id("switch-package").textContent = seats ? t("Switch to clock", "切换到 clock") : t("Switch to seats", "切换到 seats");
    id("package-guide").href = "https://github.com/jsksjosk199-lang/readme-replay/blob/main/docs/pnpm-filters.md" +
      (zh ? "#本地复验" : "");
  }

  function showPilot() {
    const restored = activeSample === "named";
    const visible = restored || activeSample === "pilot";
    const panel = id("pilot-tools");
    panel.hidden = !visible;
    if (!visible) return;
    heading.textContent = t("Did the right three tests pass?", "通过 3 项，测对了吗？");
    lead.textContent = t("Both runs reported three passes. Switch between them to see why the NEXUS verifier accepted only one.",
      "两次都通过了 3 项。切换两份报告，看看 NEXUS 的验证器为什么只放行了其中一次。");
    panel.dataset.verdict = restored ? "pass" : "hold";
    id("pilot-decision").textContent = restored
      ? t("SDK · Pass", "SDK · 放行") : t("SDK · Hold", "SDK · 暂停");
    id("pilot-detail").textContent = restored
      ? t("All three required tests ran. Flagging the missing product for review was the expected outcome, so the test passed.",
          "三个必测项都执行了。程序发现商品缺失，按预期要求复核，这项测试就算通过。")
      : t("Only two required tests ran. The check for a missing product was skipped. An unrelated test supplied the third pass.",
          "只跑了两个必测项。检查商品缺失的用例被跳过，第三个通过的是一项无关测试。");
    id("switch-pilot").textContent = restored
      ? t("Swap in an unrelated test", "换成无关测试")
      : t("Restore the missing test", "恢复漏测的用例");
  }

  function showFilter() {
    const hit = activeSample === "hit";
    const visible = hit || activeSample === "filter";
    const result = id("filter-result");
    result.hidden = id("filter-tools").hidden = !visible;
    if (!visible) {
      heading.textContent = t(defaultIntro[0], heading.dataset.zh);
      lead.textContent = t(defaultIntro[1], lead.dataset.zh);
      return;
    }
    heading.textContent = t("One pass. Did the test run?", "通过 1 项，测试跑了吗？");
    lead.textContent = t("Compare the filters “missing” and “ready”. Both runs reported one pass. Only one ran the assertion.",
      "分别用 missing 和 ready 筛选。两次都显示通过 1 项，只有一次执行了断言。");
    result.textContent = hit
      ? t("Filtering for “ready” ran the test. It printed ready-body-ok. The pass count stayed at 1.",
          "筛选 ready 时，测试打印了 ready-body-ok。通过数仍为 1。")
      : t("Filtering for “missing” matched no test. Node 24.24.0 counted app.test.cjs as a pass. The ready test never ran.",
          "筛选 missing 时没有命中测试。Node 24.24.0 将文件 app.test.cjs 计为通过，里面的 ready 测试没执行。");
    id("switch-filter").textContent = hit
      ? t("Filter by missing", "改用 missing 筛选")
      : t("Filter by ready", "改用 ready 筛选");
  }

  function invalid(r) {
    const place = r.line ? t("Line " + r.line + ". ", "第 " + r.line + " 行。") : "";
    const reasons = {
      missing: t("Paste all eight footer lines starting with ℹ tests or # tests.",
        "请粘贴从 ℹ tests 或 # tests 开始的完整八行汇总。"),
      color: t("Use uncolored output with a complete spec or TAP summary.",
        "请使用无颜色代码、包含完整 spec 或 TAP 汇总的输出。"),
      extra: t("Keep one summary and remove any text after it.",
        "只保留一次执行的输出，汇总结束后不应有其他文字。"),
      long: t("A line in the summary is too long.", "汇总里有一行过长。"),
      short: t("The summary ends before " + r.field + ".", "汇总不完整，下一项应为 " + r.field + "。"),
      field: t("Expected " + r.field + " with the same marker.", "下一项应为 " + r.field + "，请使用相同的行首标记。"),
      duration: t("Use a nonnegative duration in milliseconds.", "毫秒时长须为非负数字。"),
      count: t("Use 0 or up to nine digits without leading zeros.", "计数应为 0 或不带前导零的正整数，最多九位。"),
      total: t("The five outcome counts must add up to the test count.", "五种结果的数量相加须等于测试总数。"),
    };
    return place + reasons[r.reason];
  }

  function explain(r) {
    if (r.error === "minimum") return t("Use 1–999999999, with no leading zeros.", "请输入 1 至 999999999 的整数，不要在前面补零。");
    if (r.error === "size") return t("Use at most 256 KiB of UTF-8 text.", "请把 UTF-8 样例缩短到 256 KiB 以内。");
    if (r.error === "unicode") return t("Use valid Unicode text.", "请使用有效的 Unicode 文本。");
    if (r.nonzero) return t("The outer command failed. A pass count cannot override its exit.",
      "外层命令未成功退出。即使通过数足够，这次检查也会失败。");
    if (!r.counts) return invalid(r);
    const c = r.counts;
    if (c.fail || c.cancelled) return t("Both failures and cancellations must be zero.",
      "失败和取消都必须是 0。");
    if (!c.tests) return t("Node reported zero tests. A minimum of 1 catches this result.",
      "Node 汇总显示 0 项测试。要求至少通过 1 项就能拦住这次结果。");
    const have = t(c.pass + " passed. Minimum " + r.minimum + ". ", "通过 " + c.pass + " 项，最低 " + r.minimum + " 项。");
    if (c.pass < r.minimum) return have + (c.skipped || c.todo ?
      t("Skipped and todo tests do not count as passes.", "跳过和待办不计入通过数。") :
      t("The command exited 0 but fell short.", "命令退出码是 0，通过数仍然不够。"));
    if (r.reviewOmissions) return have + t(
      c.skipped + " skipped, " + c.todo + " todo. Check that each required test ran.",
      "跳过 " + c.skipped + " 项，待办 " + c.todo + " 项。请核对必测项是否都跑了。");
    return have + t("No failures or cancellations.", "无失败或取消。");
  }

  function update() {
    const r = window.checkNodeSummary(editor.value, floor.value, exit.value === "nonzero");
    const bad = r.error || r.status === "invalid_node_summary";
    const state = bad ? "invalid" : r.status === "pass" ? "pass" : "fail";
    id("decision").dataset.state = state;
    id("status").textContent = r.status || "";
    id("verdict").textContent = bad ? t("Check input", "核对输入") :
      state === "pass" ? t("Would pass", "预计通过") : t("Would fail", "预计不通过");
    id("explanation").textContent = explain(r);
    showFilter();
    showPilot();
    showPackage();
    if ((!id("pilot-tools").hidden || !id("workspace-tools").hidden) && !bad) {
      id("verdict").textContent = state === "pass"
        ? t("Count meets minimum", "通过数达标") : t("Count below minimum", "通过数不足");
    }
    for (const field of ["tests", "pass", "fail", "cancelled", "skipped", "todo"]) {
      id(field).textContent = r.counts ? r.counts[field] : "—";
    }
    floor.setAttribute("aria-invalid", String(r.error === "minimum"));
    const number = id("filter-tools").hidden && id("workspace-tools").hidden
      ? (floor.value === "4" ? "3" : "4")
      : (floor.value === "2" ? "1" : "2");
    const toggle = id("switch-minimum");
    toggle.dataset.to = number;
    toggle.textContent = t("Try " + number, "改为 " + number);
    flag.value = r.counts ? "--min-node-passes " + r.minimum : "";
    id("copy").disabled = !flag.value;
    id("notice").textContent = "";
  }

  function translate() {
    document.documentElement.lang = zh ? "zh-CN" : "en";
    document.title = t(title, "Node 测试通过数检查 · Readme Replay");
    labels.forEach((el, i) => { el.textContent = t(original[i], el.dataset.zh); });
    const home = "https://jsksjosk199-lang.github.io/readme-replay/" + (zh ? "?lang=zh" : "");
    id("home").href = home;
    id("literals").href = home + "#try-output";
    id("language").textContent = t("简体中文", "English");
    id("language").lang = zh ? "en" : "zh-CN";
  }

  samples.forEach(el => el.addEventListener("click", () => sample(el.dataset.case)));
  id("switch-package").addEventListener("click", () => {
    if (activeSample === "pnpm" || activeSample === "seats") {
      sample(activeSample === "pnpm" ? "seats" : "pnpm", true);
    }
  });
  id("switch-pilot").addEventListener("click", () => {
    if (activeSample === "pilot" || activeSample === "named") {
      sample(activeSample === "pilot" ? "named" : "pilot", true);
    }
  });
  id("switch-filter").addEventListener("click", () => {
    if (activeSample === "filter" || activeSample === "hit") {
      sample(activeSample === "filter" ? "hit" : "filter", true);
    }
  });
  editor.addEventListener("input", () => { markSample(""); update(); });
  floor.addEventListener("input", update);
  exit.addEventListener("change", () => { markSample(""); update(); });
  id("language").addEventListener("click", () => { zh = !zh; translate(); update(); });
  id("switch-minimum").addEventListener("click", event => {
    floor.value = event.currentTarget.dataset.to;
    update();
  });
  id("clear").addEventListener("click", () => {
    editor.value = "";
    markSample("");
    update();
    editor.focus();
  });
  id("copy").addEventListener("click", async () => {
    const value = flag.value;
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      if (flag.value === value) id("notice").textContent = t("Option copied.", "选项已复制。");
    } catch {
      if (flag.value !== value) return;
      flag.focus();
      flag.select();
      id("notice").textContent = t("Option selected. Copy it manually.", "已选中选项，请手动复制。");
    }
  });

  translate();
  // Only accept built-in sample names. No log text or counts come from the URL.
  const requested = new URLSearchParams(location.search).get("case");
  sample(samples.some(el => el.dataset.case === requested) ? requested : "spec");
  document.querySelector(".workspace").hidden = false;
})();
