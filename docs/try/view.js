(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  let zh = params.get("lang") === "zh";
  const t = (en, cn) => zh ? cn : en;
  const copy = [...document.querySelectorAll("[data-zh]")].map(el => [el, el.textContent]);
  const presets = {
    word: ["already", "ready", "0"],
    fixed: ["ready", "ready", "0"],
    count: ["count=30", "count=3", "0"],
    exit: ["ready", "ready", "1"]
  };
  const actual = $("actual"), expected = $("expected"), exit = $("exit");
  const buttons = [...document.querySelectorAll("[data-case]")];
  const project = "https://jsksjosk199-lang.github.io/readme-replay/";
  const keep = id => $(id).getAttribute("href");
  const guide = keep("run");
  let sample = "", pasteError = false;
  function language() {
    document.documentElement.lang = zh ? "zh-CN" : "en";
    document.title = t("Does already count as ready?", "退出码是 0，输出正确吗？") + " · Readme Replay";
    copy.forEach(([el, en]) => { el.textContent = t(en, el.dataset.zh); });
    $("language").textContent = t("简体中文", "English");
    $("language").lang = t("zh-CN", "en");
    document.querySelector(".cases").setAttribute("aria-label", t("Examples", "示例"));
    document.querySelector(".result").setAttribute("aria-label", t("Results", "结果"));
    exit.setAttribute("aria-label", t("Exit code", "退出码"));
    const lang = zh ? "?lang=zh&" : "?";
    $("inspect").href = project + "inspect/" + lang + "case=blank";
    $("attempts").href = project + lang + "case=attempts#try-output";
    $("multiple").href = project + (zh ? "?lang=zh" : "") + "#try-output";
    $("node").href = project + "node-test-summary/" + lang + "case=empty";
    $("run").href = guide + (zh ? "#中文" : "");
  }
  function badge(id, state) {
    const el = $(id);
    el.dataset.state = !state ? "idle" : state === "pass" ? "pass" : "fail";
    el.textContent = !state ? t("No result", "待检查") :
      state === "pass" ? t("Pass", "通过") : t("Fail", "未通过");
  }
  function explain(a, b) {
    $("diagnosis").textContent = a;
    $("meaning").textContent = b;
  }
  function draw() {
    const result = pasteError ? { error: "line" } :
      window.compareOutput(actual.value, expected.value, exit.value !== "0");
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.case === sample)));
    $("correct").hidden = sample !== "word" && sample !== "count";
    $("correct").disabled = !sample;
    $("correct").textContent = sample === "count" ? t("Change to count=3", "改成 count=3") :
      t("Change to ready", "换成 ready");
    badge("contains", result.contains);
    badge("exact", result.exact);
    expected.setAttribute("aria-invalid", String(!!result.error && result.error !== "size" && !!expected.value));
    actual.setAttribute("aria-invalid", String(result.error === "size"));
    if (result.error) {
      const reasons = {
        size: t("Use up to 256 KiB of output.", "输出样例最多 256 KiB。"),
        length: t("Use an expected line up to 16 KiB.", "预期行最多 16 KiB。"),
        line: t("Enter a single nonblank expected line.", "请填写一行非空的预期文字。"),
        encoding: t("Use valid Unicode text.", "请填入有效的 Unicode 文字。")
      };
      return explain(t("Waiting for your sample", "等待有效输入"), reasons[result.error]);
    }
    if (result.exact === "nonzero_exit") {
      return explain(t("The program failed.", "程序执行失败。"),
        t("A matching line cannot override a nonzero exit. Check the command first.",
          "即使输出完全正确，非零退出码仍会让检查失败。请先检查程序。"));
    }
    if (result.exact === "pass") {
      return explain(t("Exact match on line " + result.line, "第 " + result.line + " 行完全匹配"),
        t("The output has a matching line and the exit code is 0. Try a nonzero exit to see what changes.",
          "输出中有一整行符合预期，退出码也是 0。可以把退出码改为非 0，看看结果。"));
    }
    if (result.contains === "pass") {
      const reason = sample === "word" ? t("“already” contains “ready”. A full line check catches the extra letters.",
        "already 里面有 ready，但多了两个字母。整行检查能发现这个差别。") :
        sample === "count" ? t("“count=3” is also the start of “count=30”. Use an exact line when a number must match.",
          "count=30 也以 count=3 开头。需要精确核对数字时，可以检查整行。") :
          t("The text is present, but every matching line has extra characters. Check spaces, prefixes and suffixes.",
            "输出包含这段文字，但每次命中的行都有额外字符。请检查空格、前缀和后缀。");
      return explain(t("A partial match can pass by mistake.", "局部命中也会通过。"), reason);
    }
    explain(t("The expected text is missing.", "输出缺少预期文字。"),
      t("Both checks are case-sensitive. Compare the spelling and spacing.",
        "两种检查都区分大小写。请核对拼写和空格。"));
  }
  function preset(key) {
    if (!Object.hasOwn(presets, key)) return;
    if (!sample && (actual.value || expected.value) &&
        !window.confirm(t("Replace your inputs with the example?", "用内置示例替换当前输入？"))) return;
    sample = key;
    pasteError = false;
    [actual.value, expected.value, exit.value] = presets[key];
    draw();
  }
  buttons.forEach(b => b.addEventListener("click", () => preset(b.dataset.case)));
  for (const input of [actual, expected, exit]) {
    input.addEventListener("input", () => {
      if (input === expected) pasteError = false;
      sample = "";
      draw();
    });
  }
  expected.addEventListener("paste", event => {
    const value = event.clipboardData?.getData("text/plain");
    if (value !== undefined && /[\r\n\0]/.test(value)) {
      event.preventDefault();
      sample = "";
      pasteError = true;
      draw();
    }
  });
  $("correct").addEventListener("click", () => {
    if (sample !== "count" && sample !== "word") return;
    actual.value = expected.value;
    sample = sample === "word" ? "fixed" : "corrected-count";
    draw();
    if (sample === "fixed") buttons[1].focus({ preventScroll: true });
    else actual.focus({ preventScroll: true });
  });
  $("clear").addEventListener("click", () => {
    actual.value = expected.value = "";
    exit.value = "0";
    sample = "";
    pasteError = false;
    draw();
    actual.focus();
  });
  $("language").addEventListener("click", () => { zh = !zh; language(); draw(); });
  language();
  sample = "word";
  const key = params.get("case");
  preset(Object.hasOwn(presets, key) ? key : "word");
})();
