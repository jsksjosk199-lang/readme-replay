// Compare two command lists locally with the inspector's parser.
(() => {
  "use strict";
  if (!window.ReplaySteps) return;
  const $ = id => document.getElementById(id);
  const zh = document.documentElement.lang === "zh-CN";
  const t = (en, cn) => zh ? cn : en;
  const fields = [$("pair-source"), $("pair-translation")];
  const links = [$("pair-source-link"), $("pair-translation-link")];
  const jumps = [$("pair-first"), $("pair-second")];
  const buttons = [...document.querySelectorAll("[data-pair]")];
  const original = fields.map((field, i) => ({ text: field.defaultValue, url: links[i].href }));
  const released = [...$("pair-released").content.querySelectorAll("a")].map(a => ({ text: a.textContent, url: a.href }));
  const intro = $("pair-intro").textContent;
  const draft = ["", ""];
  let mode = "before";

  function status(kind, title, detail) {
    $("pair-result").dataset.state = kind;
    $("pair-verdict").textContent = title;
    $("pair-detail").textContent = detail;
  }

  function jumpButton(side, line) {
    if (!line) return;
    const button = jumps[side];
    button.hidden = false;
    button.dataset.line = String(line);
    const at = line + Number(links[side].dataset.offset || 0);
    button.textContent = side
      ? t("Translation L" + at, "译文第 " + at + " 行")
      : t("Original L" + at, "原文第 " + at + " 行");
    $("pair-actions").hidden = false;
  }

  function compare() {
    $("pair-actions").hidden = true;
    jumps.forEach(button => { button.hidden = true; delete button.dataset.line; });
    const text = fields.map(field => field.value);
    if (text.some(value => value.length > 65536)) {
      return status("incomplete", t("List too long", "命令列表太长"),
        t("Compare smaller sections. Nothing was truncated.", "请分段检查，原文已保留。"));
    }
    if (text.some(value => !value.trim())) {
      return status("empty", t("Add both lists", "请填入两组命令"),
        t("Paste one command per line, without the Markdown fences.", "每行一条命令，无需粘贴 Markdown 围栏。"));
    }
    const [a, b] = text.map(body => ({ body, mode: "bash", line: 1, why: "ready" }));
    const result = window.ReplaySteps.compare(a, b);
    if (result.kind === "incomplete") {
      jumpButton(result.side === "current" ? 1 : 0, result.line);
      return status(result.kind, t("Cannot compare this list", "无法完整比较"),
        t("Use simple commands. Omit shell prompts, pipes, expansions and multiline commands.",
          "请用简单命令，去除终端提示符、管道、变量展开和跨行命令。"));
    }
    if (result.kind === "same") {
      return status(result.kind,
        t(result.count === 1 ? "One matching step" : result.count + " matching steps",
          result.count + " 步一致"),
        t("The command order and arguments match. Comments can differ.", "命令顺序和参数相同，允许注释不同。"));
    }
    jumpButton(0, result.earlierLine);
    jumpButton(1, result.currentLine);
    const title = t("First difference at step " + result.step, "第 " + result.step + " 步开始不同");
    let detail;
    if (!result.earlierLine) detail = t("The original ends earlier.", "原文在这一步前就结束了。");
    else if (!result.currentLine) detail = t("The translation ends earlier.", "译文在这一步前就结束了。");
    else if (mode === "before" && result.step === 2) detail = t("connect previews a change. setup prints the configuration.",
      "原文用 connect 预览改动，译文用 setup 打印配置。");
    else detail = t("Word " + result.token + " differs, counting the command as word 1.",
      "第 " + result.token + " 项不同，命令名算第 1 项。");
    status(result.kind, title, detail);
  }

  function load(next) {
    mode = next;
    const mine = mode === "mine";
    const example = mode === "before" ? original : released;
    buttons.forEach(button => button.setAttribute("aria-pressed", String(mode === button.dataset.pair)));
    fields.forEach((field, i) => {
      field.readOnly = !mine;
      field.value = mine ? draft[i] : example[i].text;
      field.scrollLeft = field.scrollTop = 0;
      field.rows = mine ? 5 : 3;
      links[i].hidden = mine;
      field.placeholder = i ? t("Paste the translation", "粘贴译文中的命令") : t("Paste the original", "粘贴原文中的命令");
      delete links[i].dataset.offset;
      if (!mine) {
        const link = links[i];
        link.href = example[i].url;
        const range = /^#L(\d+)-L(\d+)$/.exec(link.hash);
        link.dataset.offset = String(Number(range[1]) - 1);
        link.textContent = "L" + range[1] + "–" + range[2] + " ↗";
        link.setAttribute("aria-label", (i ? "README.zh-CN.md " : "README.md ") + link.textContent);
      }
    });
    $("pair-intro").textContent = mine
      ? t("Use one simple shell command per line. Leave out the Markdown fences.",
          "每行一条简单的 Shell 命令，无需粘贴 Markdown 围栏。")
      : intro;
    $("pair-clear").hidden = !mine;
    $("source-label").textContent = mine ? t("Original", "原文") : t("English guide", "英文原文");
    $("translation-label").textContent = mine ? t("Translation", "译文") : t("Chinese guide", "中文译文");
    $("pair-tip").textContent = mine
      ? t("Paste redacted commands. Text stays in this tab. Nothing runs or uploads.",
          "请先隐去敏感内容。文本只留在当前页面，不执行命令，也不上传。")
      : t("Comments omitted. Nothing runs here. In a terminal, stashpad connect --yes changes settings.",
          "已略去注释。页面不执行命令。在终端运行 stashpad connect --yes 会修改配置。");
    compare();
  }

  fields.forEach((field, i) => {
    field.addEventListener("input", () => {
      if (mode !== "mine") return;
      draft[i] = field.value;
      compare();
    });
    jumps[i].addEventListener("click", () => {
      if (jumps[i].hidden || !jumps[i].dataset.line) return;
      const index = Number(jumps[i].dataset.line) - 1;
      const lines = field.value.split("\n");
      const start = lines.slice(0, index).reduce((sum, line) => sum + line.length + 1, 0);
      field.focus();
      field.setSelectionRange(start, start + lines[index].length);
      field.scrollTop = Math.max(0, (index - 1) * parseFloat(getComputedStyle(field).lineHeight));
    });
  });
  buttons.forEach(button => button.addEventListener("click", () => load(button.dataset.pair)));
  $("pair-clear").addEventListener("click", () => {
    if (mode !== "mine") return;
    draft.fill("");
    load("mine");
    fields[0].focus();
  });
  if (zh) $("pair-inspect").href = "inspect/?lang=zh&case=steps";
  load("before");
  $("pair-tool").hidden = false;
  if (location.hash === "#translations") {
    document.querySelector(".lang").href = (zh ? "./" : "?lang=zh") + "#translations";
    $("translations").scrollIntoView();
  }
})();
