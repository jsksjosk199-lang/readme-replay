(() => {
  "use strict";
  const engine = window.ReplayFences;
  const $ = id => document.getElementById(id);
  const input = $("input");
  const labels = [...document.querySelectorAll("[data-zh]")].map(el => [el,el.textContent]);
  const examples = [...document.querySelectorAll("[data-example]")];
  const picker = $("sample-picker");
  const optIn = $("allow-session");
  const params = new URLSearchParams(location.search);
  let zh = params.get("lang") === "zh";
  const t = (en,cn) => zh ? cn : en;
  const fence = "\x60\x60\x60";
  const inlineHeading = "## Run locally\n\n";
  const heading = document.querySelector("#intro h1");
  const lead = document.querySelector("#intro p");
  const defaultHeading = heading.textContent, defaultLead = lead.textContent;
  const sampleIntro = "## 快速入门\n\n" + fence + "sh\ndemo-tool check\n";
  const demoPreview = "demo-tool preview  # 预览\n", demoConfirm = "demo-tool confirm  # 确认\n";
  const demo = {
    pycon: ["# Repeated query keys\n\n\x60\x60\x60pycon\n>>> q = \"x=1&x=2&k=\"\n>>> q.split(\n...     \"&\"\n... )\n['x=1', 'x=2', 'k=']\n\x60\x60\x60", ""],
    inline: [inlineHeading + $("inline-before").textContent, ""],
    labels: ["# Quick start\n\n"+fence+"bash {1}\nnpm test\n"+fence+"\n\n"+fence+"sh\nnpm run docs\n"+fence, ""],
    group: ["# Check the demo\n\n::: code-group\n\n"+fence+"sh [npm]\n$ npm test\n"+fence+
            "\n\n"+fence+"sh [pnpm]\n$ pnpm test\n"+fence+"\n\n:::\n\n"+fence+"sh\nnpm run docs\n"+fence, ""],
    steps: [sampleIntro + demoConfirm + demoPreview + fence,
            "# Guide\n\n## Quick start\n\n" + fence + "sh\ndemo-tool check\n" +
            "demo-tool preview  # preview\ndemo-tool confirm  # confirm\n" + fence],
    moved: ["# Quick start\n\n## Requirements\n\nUse Node 24.\n\n"+fence+"sh\nnpm test\n"+fence,
            "# Quick start\n\n"+fence+"bash\nnpm test\n"+fence],
    duplicates: ["# Check\n\n"+fence+"sh\nnpm test\n"+fence,
                 "# Test\n\n"+fence+"sh\nnpm test\n"+fence+"\n\n## CI\n\n"+fence+"bash\nnpm test\n"+fence],
    console: ["# Terminal log\n\n"+fence+"console\nSession ready\n$ echo '$ echo blue'\n$ echo blue\n$ echo done\ndone\n"+fence, ""],
  };
  const source = ["",""];
  const practice = [false, false];
  let pasteHistory = null;
  let sample = "", fixed = false, side = 0, chosen = 0, limit = 60, revision = 0;
  let result = {blocks:[]};
  let promptIndex = 0;
  const messages = {
    size: ["This input exceeds 512 KiB. Try a smaller document.", "内容超过 512 KiB，请换一份较小的文档。"],
    binary: ["Use a UTF-8 text file without null characters.", "请打开不含空字符的 UTF-8 文本文件。"],
    lines: ["Limit each document to 30,000 lines.", "每份文档最多 30,000 行。"],
    cr: ["Save the file with LF or CRLF line endings.", "请将文件另存为 LF 或 CRLF 换行。"],
    file: ["Open one UTF-8 Markdown file at a time.", "每次请打开一份 UTF-8 Markdown 文件。"],
  };
  const lang = () => {
    document.documentElement.lang = zh ? "zh-CN" : "en";
    document.title = t("Find README code blocks by line · Readme Replay", "按行定位 README 示例 · Readme Replay");
    labels.forEach(([el,en]) => { el.textContent = t(en, el.dataset.zh); });
    $("home").href = t("../","../?lang=zh");
    $("other").href = t("../?case=runs#try-output","../?lang=zh&case=runs#try-output");
    $("language").textContent = t("简体中文","English");
    $("language").lang = t("zh-CN","en");
    picker.setAttribute("aria-label",t("Choose an example","选择内置示例"));
    picker.replaceChildren(new Option(t("Choose an example","选择内置示例"),""),
      ...examples.map(btn => new Option(btn.textContent, btn.dataset.example)));
    picker.value = sample;
  };

  function message(key) {
    $("problem").textContent = messages[key] ? t(...messages[key]) : "";
    $("problem").hidden = !key;
  }
  function gutter() {
    const n = input.value.split("\n").length;
    $("length").textContent = t(n + (n === 1 ? " line" : " lines"),n+" 行");
    $("gutter").textContent = Array.from({length:Math.min(n,engine.MAX_LINES)},(_,i)=>i+1).join("\n");
    $("gutter").scrollTop = input.scrollTop;
  }
  function refreshTabs() {
    refreshUndo();
    $("current").setAttribute("aria-pressed",String(side === 0));
    $("previous").setAttribute("aria-pressed",String(side === 1));
    $("plus").hidden = !!source[1];
    input.setAttribute("aria-label",side ? t("Earlier Markdown","旧版 Markdown") : t("Current Markdown","当前 Markdown"));
    input.placeholder = side ? t("Paste an earlier version of this file…","粘贴该文件的旧版本…") : t("Paste your README here…","在这里粘贴 README…");
    examples.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.example === sample)));
    picker.value = sample;
    gutter();
  }
  function changeSide(next) {
    revision++;
    side = next;
    input.value = source[side];
    input.scrollTop = input.scrollLeft = 0;
    refreshTabs();
    showGuide();
  }
  function jump(old, specificLine) {
    const b = result.blocks[chosen];
    if (!b || (old && b.matches !== 1)) return;
    const first = specificLine ?? (old ? b.oldLine - 1 : b.start);
    const last = specificLine ?? (old ? b.oldLine - 1 + b.end - b.start : b.end);
    selectLines(old, first, last);
  }
  function selectLines(old, first, last) {
    changeSide(old ? 1 : 0);
    const lines = input.value.split("\n");
    const start = first === 1 ? 0 : lines.slice(0,first-1).join("\n").length+1;
    input.focus({preventScroll:true});
    input.setSelectionRange(start,lines.slice(0,last).join("\n").length);
    const height = parseFloat(getComputedStyle(input).lineHeight);
    input.scrollTop = Math.max(0,Math.round((first-2)*height));
    input.scrollLeft = 0;
    $("gutter").scrollTop = input.scrollTop;
    input.scrollIntoView({block:"nearest"});
  }
  function showGuide() {
    let text = "";
    // Keep the quick comparison understandable when it opens from the guide.
    if (sample === "steps") {
      heading.textContent = fixed
        ? t("Preview comes first.", "现在先预览，再确认。")
        : t("Preview or confirm first?", "先预览，还是先确认？");
      lead.textContent = fixed
        ? t("All three steps agree. Try pasting a translation into Current and the source into Earlier.",
            "三步命令都已对齐。也可以把译文放入“当前版本”，把原文放入“旧版本”试试。")
        : t("Both samples have the same three commands. Find where the order changed and try swapping two steps.",
            "两份示例各有三条相同的命令。找出顺序变化的位置，试试调换其中两步。");
    } else if (sample === "pycon") {
      heading.textContent = fixed || optIn.checked
        ? t("One block, two prompts.", "一个代码块，两条提示符。")
        : t("Why is Python skipped?", "为什么跳过了 Python 示例？");
      lead.textContent = optIn.checked && !fixed
        ? t("The preview found both prompts with the original label. The browser did not run Python.",
            "预览版用原标签选中了两条提示符。浏览器没有执行 Python。")
        : fixed
        ? t("Only the label changed. The two prompts and their expected output stayed the same. Nothing ran.",
            "只换了标签。两条提示符和预期输出都保留了，网页未执行代码。")
        : t("Try a different label on this sample. The browser only checks selection.",
            "试着换一下示例的语言标签。浏览器只检查能否选中，不运行代码。");
    } else {
      heading.textContent = t(defaultHeading, heading.dataset.zh);
      lead.textContent = t(defaultLead, lead.dataset.zh);
    }
    // This is fixed guidance. Never infer a command from pasted prose.
    const empty = !side && !result.error && !result.blocks.length && !!source[0].trim();
    $("inline-tip").hidden = !empty;
    const canTry = empty && sample === "inline" && !fixed && practice[0] && source[0] === demo.inline[0];
    $("wrap-sample").hidden = !canTry;
    $("inline-note").hidden = canTry;
    if (sample === "inline" && fixed) text = t(
      "The sample command on line 4 is now selectable. Nothing ran.",
      "示例第 4 行已可选中。没有执行任何命令。");
    if (sample === "labels") text = fixed
      ? t("With a plain label both commands are selectable. This only changes the sample.", "换成纯语言标签后，两条命令都能选中。这里仅修改了示例文本。")
      : t("The first selectable command is on line 8. Remove {1} in the example to bring line 4 into view.", "现在第一条能选中的命令在第 8 行。试着去掉示例中的 {1}，看看第 4 行会怎样。");
    if (sample === "steps") text = fixed
      ? t("The sample now previews before it confirms. The translated comments still differ.",
          "调整后，示例先预览再确认。两个版本的注释仍是不同语言。")
      : t("Both samples have three commands. Check the order of preview and confirm. The demo commands are fictional.",
          "两边都写了三条命令。看看预览和确认的顺序。示例命令为虚构内容。");
    if (sample === "moved") text = t("The command moved from line 4 to line 8. Both sh and bash select the Bash runner.", "同一条命令从第 4 行移到第 8 行。sh 和 bash 都对应 Bash。");
    if (sample === "group") text = t(
      "These package tabs are valid VitePress markup. Both are skipped by this selector. Only line 16 is selectable. Keep the tab labels, and use inventory mode to locate the other commands.",
      "前两个代码块用了 VitePress 的选项卡写法。选择器会跳过这两处，只有第 16 行能直接选中。可以保留标签，用命令清单核对前两处的位置。");
    if (sample === "duplicates") text = t("The earlier file contains the same command twice. Choose a baseline line after reviewing both.", "旧文件里有两处相同命令。请先查看两处内容，再决定要比对哪一处。");
    if (sample === "pycon") text = fixed
      ? t("Count the two >>> prompts on lines 4 and 5. The ... lines continue the second one. A reviewed CLI run can check both with --min-doctests 2.",
          "第 4、5 行各有一个 >>>，两个 ... 都是第二条的续行。审核后可在本机用 --min-doctests 2 核对两条。")
      : t("The sample uses pycon for highlighting. Try python on this copy and see which line becomes selectable.",
          "示例用 pycon 设置高亮。试着把副本的标签换成 python，看看能选中哪一行。");
    if (sample === "console") text = fixed
      ? t("Line 9 is now in a text block. Only the two console prompts on lines 5 and 13 remain selectable.",
          "输出已单独放到第 9 行的 text 代码块里。两个终端代码块只剩第 5 行和第 13 行的命令。")
      : t("Line 5 prints line 6. Its output also starts with “$ ”, so Replay counts it as a third command. Try separating the output.",
          "第 5 行会打印出第 6 行。输出也以美元符号和空格开头，Replay 就多算了一条命令。试试把输出分开。");
    if (sample === "pycon" && optIn.checked && !fixed) text = t(
      "Source preview. Both prompts stay under the original pycon label. The v0.12.0 download needs a separate python copy.",
      "源码预览保留原来的 pycon 标签。下载的 v0.12.0 需要另存 python 副本。");
    if (side) text = t("Editing the earlier version. Results describe the current file, matched against this one.", "正在编辑旧版本。结果仍列出当前版本的代码块，并与这里的内容比对。");
    if (!source[0] && source[1]) text = t(
      "Earlier version loaded. Open Current and add the other document to compare them.",
      "已保留旧版。请切到“当前版本”，加入另一份文档后再比对。");
    $("guide").textContent = text;
  }
  const why = {
    metadata: ["Decorated label", "标签带附加信息",
      "The CLI reads the entire label. Keep the formatting if you need it, but select a plain shell or Python block for Replay. Changing a label can change how a docs site looks.",
      "CLI 按完整标签匹配。保留展示效果时，可以另选一个只写语言的示例。删掉标记可能影响文档站的显示。"],
    unsupported: ["Unsupported label", "暂不支持此标签",
      "This label has no runner here. Do not relabel it unless the example actually works in the target shell.",
      "当前没有对应的运行环境。确认命令能在目标环境中工作后，再考虑调整标签。"],
    empty: ["Empty example", "空白示例", "There is no code in this block.", "这个代码块没有内容。"],
    open: ["Missing closing fence", "代码块未闭合",
      "Close it using the same character at least as many times as the opener. Later blocks can be swallowed by an open fence.",
      "请用相同符号闭合，数量至少和起始行一样。未闭合的围栏可能让后续代码块被当成正文。"],
    prompt: ["Missing prompt", "缺少提示符",
      "A console transcript needs at least one line starting with a dollar sign and a space. Use a plain sh block for commands without prompts.",
      "console 示例至少有一行要以美元符号和一个空格开头。无提示符的命令可单独放进 sh 代码块。"],
    continuation: ["Continuation prompt", "续行提示符",
      "Console transcripts with > prompts cannot be selected. Put multiline shell commands in a plain Bash block.",
      "不支持带 > 续行提示符的 console 示例。可将多行命令放进普通 Bash 代码块。"],
    incomplete: ["Incomplete command", "命令不完整",
      "Each console prompt needs one complete command on that line. Check for an empty prompt or a trailing backslash.",
      "每个命令提示符后面需要一条完整命令。检查空提示符和行尾反斜杠。"],
    other: ["Other code block", "其他代码块",
      "No supported runner was identified. Output, configuration and other languages are often intentionally left as examples.",
      "没有匹配到支持的语言。输出、配置和其他语言通常只用来展示，可以原样保留。"],
  };
  function badge(b) {
    if (b.mode === "python-transcript" && b.why === "ready") return ["green",t("Transcript","交互记录")];
    if (b.why === "other") return ["neutral",t("Other","其他")];
    if (b.why !== "ready") return ["amber",t("Skipped","跳过")];
    return ["green", b.mode === "python" ? t("Python opt-in","Python 选项") : t("Selectable","可选中")];
  }
  function showNote(block) {
    const panel = $("feedback"), project = $("project");
    panel.hidden = !!result.error || !source[0].trim();
    $("note-status").textContent = "";
    $("note").textContent = "";
    if (panel.hidden) {
      panel.open = false;
      return;
    }
    const hasExample = practice.some(Boolean);
    $("project-label").hidden = hasExample;
    project.disabled = hasExample;
    const origin = hasExample ? t("Includes a built-in example.", "含内置示例。")
      : project.checked ? t("I checked a document I help maintain.", "我检查了自己参与维护的项目文档。")
      : t("Document source unspecified.", "未说明文档来源。");
    const [status, match] = engine.outcome(block);
    const resultText = {
      none: t("No fenced blocks found.", "未找到围栏代码块。"),
      ready: t("Replay can locate this block by line.", "选定的代码块可按行定位。"),
      python: t("The selected block needs the Python option.", "选定的代码块需启用 Python 选项。"),
      transcript: t("The selected block requires a transcript review.", "选定的交互记录需要单独审阅。"),
    }[status] || t("Skipped", "已跳过") + " · " + t(...why[status].slice(0,2));
    const earlier = {
      missing: t("No earlier match.", "旧版未匹配。"),
      ambiguous: t("Multiple earlier matches.", "旧版有多处匹配。"),
      same: t("Same position in both versions.", "两版位置相同。"),
      moved: t("The example moved.", "示例移动过。"),
    }[match];
    $("note").textContent = [
      optIn.checked ? t("Readme Replay source preview. No commands ran.", "Readme Replay 源码预览，未执行命令。") :
        t("Readme Replay v0.12.0 browser preview. No commands ran.", "Readme Replay v0.12.0 浏览器预览，未执行命令。"),
      origin, resultText, earlier
    ].filter(Boolean).join(" ");
  }
  function promptButton(block) {
    const line = block?.promptLines[promptIndex];
    $("next-prompt").hidden = !line;
    $("next-prompt").textContent = line ? t("Show prompt L"+line, "定位提示符 L"+line) : "";
  }
  // Step comparison uses a reader-selected pair. It never changes the
  // exact matches used for line selection, CLI suggestions or the checklist.
  function showSteps(b) {
    const area = $("step-check"), picker = $("step-picker"), ref = $("step-ref");
    const title = $("step-title"), detail = $("step-detail");
    const now = $("step-now"), then = $("step-then"), swap = $("step-fix");
    area.hidden = true;
    $("step-shortcut").hidden = true;
    title.textContent = detail.textContent = "";
    ref.removeAttribute("aria-invalid");
    for (const button of [now, then, swap]) {
      button.hidden = true;
      delete button.dataset.line;
    }
    if (!window.ReplaySteps || b?.mode !== "bash" || b.why !== "ready" || b.matches !== 0) return;
    const candidates = (result.earlier || []).filter(row => row.mode === "bash" && row.why === "ready");
    if (!candidates.length) return;
    area.hidden = false;
    $("step-shortcut").hidden = false;
    $("step-shortcut").textContent = t("Compare command steps", "查看命令顺序对照");
    $("step-actions").hidden = true;
    area.dataset.result = "choose";
    picker.hidden = candidates.length === 1;
    let earlier = candidates[0];
    if (!picker.hidden) {
      const n = /^[0-9]+$/.test(ref.value) ? Number(ref.value) : 0;
      earlier = candidates.find(row => row.start <= n && n <= row.end);
      if (!earlier) {
        const options = candidates.slice(0, 4).map(row => row.line).join(zh ? "、" : ", ");
        const more = candidates.length > 4 ? "…" : "";
        if (ref.value) ref.setAttribute("aria-invalid", "true");
        title.textContent = t("Choose an earlier block", "选择要对照的旧版代码块");
        detail.textContent = t("Enter a line inside an earlier shell block. Try " + options + more + ".",
          "填写旧版 Shell 代码块中的行号，例如 " + options + more + "。");
        return;
      }
    }
    const answer = window.ReplaySteps.compare(earlier, b);
    const location = t("Current L" + b.line + " / Earlier L" + earlier.line + ". ",
      "当前从第 " + b.line + " 行开始，旧版从第 " + earlier.line + " 行开始。");
    area.dataset.result = answer.kind;
    function lineButton(button, line, current) {
      if (!line) return;
      button.textContent = current
        ? t("Current L" + line, "当前第 " + line + " 行")
        : t("Earlier L" + line, "旧版第 " + line + " 行");
      button.dataset.line = String(line);
      button.hidden = false;
    }
    if (answer.kind === "same") {
      title.textContent = t(answer.count === 1 ? "One matching step" : answer.count + " steps in the same order",
        answer.count + " 步的顺序和参数一致");
      detail.textContent = location + t("Comments, quoting or spacing can still differ. Nothing ran.",
        "注释、引号或空格仍可能不同。没有运行命令。");
    } else if (answer.kind === "incomplete") {
      title.textContent = t("Step comparison incomplete", "无法完整比较步骤");
      detail.textContent = location + (answer.line
        ? t("Select the line below. Use one literal command per line, without a pipe or expansion.",
            "请查看下方行号。每行只写一条简单命令，不使用管道或变量展开。")
        : t("Each block needs at least one command.", "每个代码块都需要至少一条命令。"));
      const current = answer.side === "current";
      lineButton(current ? now : then, answer.line, current);
    } else {
      title.textContent = t("First difference at step " + answer.step, "从第 " + answer.step + " 步开始不同");
      if (answer.token === null) {
        detail.textContent = answer.earlierLine
          ? t("Current ends before this step.", "当前版本在这一步之前就结束了。")
          : t("Earlier ends before this step.", "旧版本在这一步之前就结束了。");
      } else {
        detail.textContent = answer.token === 1
          ? t("The command names differ.", "命令名不同。")
          : t("Word " + answer.token + " differs, counting the command name as word 1.",
              "首个差异在第 " + answer.token + " 项，命令名算第 1 项。");
      }
      lineButton(now, answer.currentLine, true);
      lineButton(then, answer.earlierLine, false);
      swap.hidden = !(sample === "steps" && !fixed && practice.every(Boolean) &&
        source[0] === demo.steps[0] && source[1] === demo.steps[1]);
      if (!swap.hidden) {
        title.textContent = t("Step 2 is out of order", "第 2 步顺序反了");
        detail.textContent = t("Current confirms first. Earlier previews first. Use the line buttons to compare.",
          "当前版本先确认，旧版先预览。点击行号查看两处原文。");
      }
      $("step-shortcut").textContent = t("See step " + answer.step, "查看第 " + answer.step + " 步的差异");
    }
    $("step-actions").hidden = now.hidden && then.hidden && swap.hidden;
  }

  function showBlock() {
    const b = result.blocks[chosen];
    const seq = $("blocks").querySelectorAll(".block");
    for (const row of seq) row.setAttribute("aria-pressed",String(Number(row.dataset.index)===chosen));
    $("copied").textContent = "";
    $("command").textContent = "";
    $("next-review").open = false;
    $("explain").hidden = !b;
    $("session-option").hidden = true;
    $("next-review").hidden = true;
    $("run-example").textContent = "";
    $("preview-source").hidden = true;
    $("get-stable").hidden = false;
    $("compare").textContent = "";
    promptIndex = 0;
    promptButton(b);
    showNote(b);
    showSteps(b);
    if (!b) return;
    $("location").textContent = "L" + b.start + "–" + b.end;
    const ready = b.why === "ready";
    if (ready) {
      const shell = {bash:"Bash",pwsh:"PowerShell",console:"Console → Bash",python:"Python","python-transcript":"Python"}[b.mode];
      const prompts = b.promptLines;
      const locations = prompts.slice(0,6).map(n=>"L"+n).join(zh?"、":", ")+(prompts.length>6?"…":"");
      $("selected").textContent = shell+" · "+(prompts.length
        ? t(prompts.length+(prompts.length===1?" prompt":" prompts"), prompts.length+" 个提示符")
        : t("line ","第 ")+b.line+t(""," 行"));
      $("reason").textContent = b.mode === "console"
        ? locations+t(". Replay treats every line starting with “$ ” as a command, even printed output. Inspect selects the whole block.",
          "。行首是美元符号加空格时，即使是输出也会被当成命令。inspect 会选中整块，请逐行核对。")
        : b.mode === "python" ? t("Standalone Python blocks need --python-example. The CLI must inspect them separately from shell examples.","独立 Python 代码块需加 --python-example，与命令行示例分开检查。")
        : t("The CLI can select this block by line. This preview cannot tell whether its commands work.","CLI 可以按行号选中这个代码块。预览无法判断命令是否能运行。");
    } else {
      const [a,bzh,c,d] = why[b.why];
      $("selected").textContent = t(a,bzh);
      $("reason").textContent = t(c,d);
    }
    const hint = engine.transcriptHint(b);
    $("session-option").hidden = !optIn.checked && hint !== "display";
    if (hint === "session") {
      $("reason").textContent = t(
        "Source preview only. Save and review both the prompts and their expected responses. Run with --min-doctests.",
        "仅限源码预览版。请保存并核对提示符和预期响应，确认后用 --min-doctests 验证。");
    } else if (hint === "display") {
      $("reason").textContent = t(
        "Keep this highlighting label in your guide. To inspect the prompts, use python or py on a separate copy. Save and review that copy before running it.",
        "原文可保留高亮标签。想检查提示符时，另存一份副本，标签写 python 或 py。运行前请先保存并审核检查记录。");
    } else if (hint === "prompts") {
      $("reason").textContent = t(
        "This looks like a Python session. Inspect with --python-example and --save-review. For trusted prompts, use --min-doctests N with the reviewed file. Count >>> lines, excluding ... continuations.",
        "这像是 Python 交互记录。先用 --python-example 和 --save-review 保存检查记录。确认内容可信后，用 --min-doctests N 检查。只数 >>> 提示符，... 续行不另计。");
    }
    $("fix").hidden = !["labels","console","pycon"].includes(sample) || fixed || chosen !== 0 ||
      (sample === "pycon" && optIn.checked);
    $("fix").textContent = sample==="pycon" ? t("Try python on a copy","在副本中改用 python")
      : sample==="console" ? t("Separate output", "分开命令和输出") : t("Try removing {1}","试试去掉 {1}");
    $("old").hidden = b.matches !== 1;
    $("compare").hidden = !ready || b.matches === undefined;
    if (!$("compare").hidden) {
      const pos = b.alternatives.map(n=>"L"+n).join(", ")+(b.matches>6 ? "…" : "");
      $("compare").textContent = b.matches===0
        ? t("No exact match in the earlier file. Check for an edit, a new block or a different runner.","旧版没有完全匹配。可能是命令被改动、新增了示例或运行环境不同。")
        : b.matches===1 ? (b.oldLine===b.line
          ? t("Same block at the same line.","代码块相同，行号未变。")
          : t("Same block moved from line "+b.oldLine+" to "+b.line+".","相同代码块从第 "+b.oldLine+" 行移到第 "+b.line+" 行。"))
        : t(b.matches+" earlier matches ("+pos+"). Review them before setting --base-line.", "旧版有 "+b.matches+" 处相同内容（"+pos+"）。先查原文，再设定 --base-line。");
    }
    if (!$("step-check").hidden) {
      $("compare").textContent = t("No exact block match. Compare the steps separately below.",
        "代码块原文不同。下方单独比较命令步骤。");
    }
    const audit = engine.inventory(b);
    $("command-wrap").hidden = !ready && !audit;
    $("action-title").textContent = audit ? t("Inventory only","仅列出命令") : t("Inspect locally","在本机核对");
    if (audit) {
      $("command").textContent = audit;
      $("assumes").textContent = t(
        "This lists direct calls in a committed file without running them. Replace README.md after --scan if needed. Check the reported lines. A listing alone does not make a block replayable.",
        "仅列出已提交文件中的直接调用，不执行命令。若文件在别处，请替换 --scan 后的 README.md。核对清单中的行号，列入清单也不代表可以复跑。");
    }
    if (ready) {
      $("command").textContent = engine.reviewCommand(b);
      const preview = b.mode === "python-transcript";
      const session = preview || hint === "prompts";
      $("next-review").hidden = false;
      $("preview-source").hidden = !preview;
      $("get-stable").hidden = preview;
      $("check-advice").textContent = session
        ? t("Replace N with the minimum number of >>> prompts, counting imports. A ... continuation is part of the previous prompt.",
            "请把 N 换成最低提示符数量，包括导入语句。以 ... 开头的续行属于上一条提示符。")
        : t("Replace EXPECTED_TEXT with a stable piece of stdout. This example uses a substring check.",
            "请把 EXPECTED_TEXT 换成稳定的输出片段。这里使用包含匹配。");
      // Only controlled templates are shown. Never copy a pasted command or its arguments.
      $("run-example").textContent = "python " + (preview ? "readme-replay-preview.pyz" : "readme-replay.pyz") +
        " run --repo . --review replay-review.json " + (session ? "--min-doctests N" : '--expect "EXPECTED_TEXT"');
      $("assumes").textContent = (preview
        ? t("Use readme-replay-preview.pyz from the preview kit for a committed README.md. The v0.12.0 download lacks this mode. ",
            "需要预览包中的 readme-replay-preview.pyz 和已提交的 README.md。正式版 v0.12.0 暂不支持此模式。")
        : t("For README.md committed at HEAD with the CLI in the repo root. ", "假设 README.md 已提交到 HEAD，且 CLI 位于仓库根目录。"))+
        (b.matches===1 ? t("Assumes the earlier file is from HEAD~1.","这里假设旧版对应 HEAD~1。") : t("Checks only the current revision.","仅核对当前版本。"))+
        t(" Edit --doc or refs as needed. Inspect saves a new file and runs no examples.",
          "需要时调整 --doc 或版本。inspect 只新建审阅记录，不执行示例。");
    }
    const cmd = $("command");
    const value = cmd.textContent;
    if (value) {
      cmd.replaceChildren();
      for (const word of value.split(" ")) {
        const span = document.createElement("span");
        span.textContent = word;
        if (cmd.childNodes.length) cmd.append(" ");
        cmd.append(span);
      }
    }
  }
  function list() {
    const el = $("blocks");
    el.replaceChildren();
    const items = result.blocks, pass = items.filter(b=>b.why==="ready").length;
    $("report").hidden = !items.length;
    $("count").textContent = result.error ? "—" : t(pass+" of "+items.length+" selectable", "可选中 "+pass+" / "+items.length);
    if (!items.length) {
      const hint = document.createElement("p");
      hint.textContent = result.error ? t("Resolve the input error to see the results.","修正输入后可查看结果。") :
        !source[0] ? t("Open a current file or paste its Markdown to start.","先打开当前版本，或粘贴 Markdown。")
        : t("No fenced blocks found. Give a command its own block to select it.","未找到围栏代码块。把一条命令单独放进代码块，就能选中它。");
      el.append(hint);
    }
    for (const [index,b] of items.slice(0,limit).entries()) {
      const row=document.createElement("button"), position=document.createElement("span"),
        label=document.createElement("code"), tag=document.createElement("span"),
        cell=document.createElement("span"), preview=document.createElement("code");
      row.type="button";
      row.className="block";
      row.dataset.index=String(index);
      const [tone,status] = badge(b);
      row.dataset.tone=tone;
      position.className="position";
      position.textContent="L"+b.start+"–"+b.end;
      label.textContent=(b.label || t("No label","无标签")).slice(0,90);
      label.dir="auto";
      tag.className="badge";
      tag.textContent=status;
      cell.className="excerpt";
      const excerpt = b.promptLines.length
        ? b.body.split("\n", b.promptLines[0] - b.line + 1).at(-1)
        : b.body.slice(0,240).trim().split("\n",1)[0];
      preview.textContent=excerpt.slice(0,90);
      preview.dir="auto";
      cell.append(label,preview);
      row.append(position,cell,tag);
      row.addEventListener("click",()=>{
        if (chosen !== index) $("step-ref").value = "";
        chosen=index;
        showBlock();
        if ($("explain").getBoundingClientRect().top>innerHeight-110) $("explain").scrollIntoView({block:"nearest"});
      });
      el.append(row);
    }
    if (items.length>limit) {
      const next=document.createElement("button");next.id="more";next.type="button";
      next.textContent=t("More blocks","更多代码块");
      next.addEventListener("click",()=>{
        const prev=limit;limit+=60;list();el.querySelectorAll(".block")[prev].focus();
      });
      el.append(next);
    }
    showBlock();
  }
  function analyze() {
    revision++;
    $("project").checked = false;
    $("step-ref").value = "";
    result=engine.compare(source[0],source[1]||null,optIn.checked);
    message(result.error);
    chosen=Math.max(0,result.blocks.findIndex(b=>b.why!=="other"));
    limit=60;
    refreshTabs();list();showGuide();
  }
  function useSample(name) {
    if (!Object.hasOwn(demo,name)) return;
    if (!sample && (source[0]||source[1]) &&
        !window.confirm(t("Replace both inputs with example text?","将两份输入都替换为示例？"))) return;
    pasteHistory=null;
    optIn.checked=false;
    sample=name;fixed=false;
    [source[0],source[1]]=demo[name];
    practice[0]=true;practice[1]=!!source[1];
    changeSide(0);analyze();$("blocks").scrollTop=0;
  }
  function replace(value, wholeFile = false) {
    if (!side && (!value || (wholeFile && value !== source[0]))) optIn.checked=false;
    const changed = engine.replaceVersion(source,practice,side,value,wholeFile);
    if (!changed && !sample && !$("project").checked) {
      revision++; // Discard any pending file read even if the input is identical.
      if (!$("problem").hidden) message(result.error);
      return;
    }
    pasteHistory=null;
    sample="";fixed=false;
    analyze();
  }
  function refreshUndo() {
    const button = $("undo-paste");
    const active = pasteHistory?.side === side;
    $("limit").hidden = active;
    button.hidden = !active;
    button.textContent = active && pasteHistory.redo
      ? t("Redo paste","重做粘贴") : t("Undo paste","撤销粘贴");
  }
  // Keep one in-memory undo/redo step for a bulk edit. The next edit, file
  // import, sample or clear discards it, including the opposite practice tab.
  function snapshot(redo) {
    return {side, source:source.slice(), practice:practice.slice(), sample, fixed, redo,
      start:input.selectionStart, end:input.selectionEnd, direction:input.selectionDirection,
      top:input.scrollTop, left:input.scrollLeft};
  }
  function undoPaste() {
    const prior = pasteHistory;
    if (!prior || prior.side !== side) return;
    pasteHistory = snapshot(!prior.redo);
    [source[0],source[1]]=prior.source;
    [practice[0],practice[1]]=prior.practice;
    sample=prior.sample; fixed=prior.fixed;
    input.value=source[side];
    analyze();
    input.focus({preventScroll:true});
    input.setSelectionRange(prior.start,prior.end,prior.direction);
    input.scrollTop=prior.top; input.scrollLeft=prior.left;
    $("gutter").scrollTop=input.scrollTop;
  }
  function insertMultiline(event, text) {
    if (!event.cancelable || event.defaultPrevented || event.isComposing) return;
    const start=input.selectionStart, end=input.selectionEnd;
    const edit=engine.bulkEdit(input.value,start,end,text);
    if (!edit) return;
    event.preventDefault();
    if (edit.error) {
      revision++;
      message(edit.error);
      $("problem").textContent+=t(" Your previous text is unchanged."," 已保留原文。");
      return;
    }
    const prior=snapshot(false);
    const whole = start===0 && end===input.value.length;
    input.setRangeText(edit.inserted,start,end,"end");
    replace(input.value,whole);
    if (whole) input.scrollTop=input.scrollLeft=0;
    pasteHistory=prior;
    refreshUndo();
  }
  $("undo-paste").addEventListener("click",undoPaste);
  input.addEventListener("paste",event=>{
    if (!event.clipboardData?.files.length) insertMultiline(event,event.clipboardData?.getData("text/plain"));
  });
  input.addEventListener("beforeinput",event=>{
    if (event.inputType==="insertText" || event.inputType==="insertFromPaste") {
      insertMultiline(event,event.data);
    }
  });
  input.addEventListener("keydown",event=>{
    if (pasteHistory?.side!==side || event.isComposing || event.altKey || !(event.ctrlKey || event.metaKey)) return;
    const key=event.key.toLowerCase();
    if (key!=="z" && key!=="y") return;
    if (pasteHistory.redo!==(key==="y" || event.shiftKey)) return;
    event.preventDefault();
    undoPaste();
  });
  picker.addEventListener("change",()=>{
    if (picker.value) useSample(picker.value);
    picker.value=sample;
  });
  optIn.addEventListener("change",()=>{
    const current=chosen;
    analyze();
    if (result.blocks[current]) {
      chosen = current;
      limit = Math.max(limit,current+1);
      list();
    }
    showGuide();
  });
  examples.forEach(btn=>btn.addEventListener("click",()=>useSample(btn.dataset.example)));
  function revealSteps() {
    if ($("step-check").hidden) return;
    $("step-check").focus({ preventScroll: true });
    $("step-check").scrollIntoView({ block: "center" });
  }
  $("step-shortcut").addEventListener("click", revealSteps);
  $("step-ref").addEventListener("input", () => showSteps(result.blocks[chosen]));
  for (const id of ["step-now", "step-then"]) {
    $(id).addEventListener("click", () => {
      const n = Number($(id).dataset.line);
      if ($("step-check").hidden || $(id).hidden || !Number.isInteger(n) || n < 1) return;
      selectLines(id === "step-then", n, n);
    });
  }
  $("step-fix").addEventListener("click", () => {
    if (sample !== "steps" || fixed || !practice.every(Boolean) ||
        source[0] !== demo.steps[0] || source[1] !== demo.steps[1]) return;
    fixed = true;
    pasteHistory = null;
    source[0] = sampleIntro + demoPreview + demoConfirm + fence;
    changeSide(0);
    analyze();
    revealSteps();
  });
  $("wrap-sample").addEventListener("click",()=>{
    if (side || fixed || sample !== "inline" || !practice[0] || source[0] !== demo.inline[0]) return;
    pasteHistory=null;
    fixed=true;
    source[0]=inlineHeading + $("inline-after").textContent;
    changeSide(0);analyze();jump(false);
  });
  $("fix").addEventListener("click",()=>{
    if (fixed || chosen!==0 || !["labels","console","pycon"].includes(sample)) return;
    if (!practice[0] || source[0] !== demo[sample][0]) return;
    pasteHistory=null;
    fixed=true;
    source[0]=sample==="pycon"
      ? demo.pycon[0].replace(fence+"pycon",fence+"python")
      : sample==="console"
      ? demo.console[0].replace("\n$ echo blue\n", "\n"+fence+"\n\n"+fence+"text\n$ echo blue\n"+fence+"\n\n"+fence+"console\n")
      : demo.labels[0].replace("bash {1}","bash");
    changeSide(0);analyze();jump(false);
  });
  $("next-prompt").addEventListener("click",()=>{
    const b = result.blocks[chosen];
    if (!b?.promptLines.length) return;
    jump(false,b.promptLines[promptIndex]);
    promptIndex = (promptIndex+1) % b.promptLines.length;
    promptButton(b);
  });
  $("jump").addEventListener("click",()=>jump(false));
  $("old").addEventListener("click",()=>jump(true));
  $("current").addEventListener("click",()=>changeSide(0));
  $("previous").addEventListener("click",()=>changeSide(1));
  $("reset").addEventListener("click",()=>{
    pasteHistory=null;
    practice.fill(false);
    optIn.checked=false;
    sample="";fixed=false;source[0]=source[1]="";changeSide(0);analyze();input.focus();
  });
  $("clear").addEventListener("click",()=>{
    pasteHistory=null;refreshUndo();input.value="";replace("");input.focus();
  });
  $("language").addEventListener("click",()=>{zh=!zh;lang();refreshTabs();list();showGuide();message(result.error);});
  $("download").addEventListener("click",()=>{
    if (result.error || !result.blocks.length) return;
    const rows = [
      t("# Readme Replay selection checklist","# Readme Replay 选取清单"), "",
      optIn.checked ? t("Source preview with transcripts. No commands ran. Lines include both fences.",
        "交互记录源码预览，未执行命令。范围包含起止标记。") :
        t("v0.12.0 line selection preview. No commands were run. Lines include the opening and closing fences.",
        "按 v0.12.0 的行号规则预览。没有执行命令。范围包含代码块的起止标记。"), "",
      t("| Lines | Mode | Selection | Earlier body line |", "| 行号 | 模式 | 选取结果 | 旧版正文行 |"),
      "| --- | --- | --- | --- |"
    ];
    for (const b of result.blocks) {
      const status = b.why === "ready" ? t("Selectable","可选中") : t(...why[b.why].slice(0,2));
      const earlier = b.matches === undefined ? "—" : b.matches === 1 ? String(b.oldLine) :
          b.matches === 0 ? t("No match","无匹配") : b.matches+t(" matches"," 处匹配");
      rows.push("| "+b.start+"–"+b.end+" | "+(b.mode || "—")+" | "+status+" | "+earlier+" |");
    }
    const link = document.createElement("a");
    const url = URL.createObjectURL(new Blob([rows.join("\n")+"\n"], {type:"text/markdown;charset=utf-8"}));
    link.href=url;link.download="readme-replay-checklist.md";
    document.body.append(link); link.click(); link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  input.addEventListener("input",e=>replace(input.value,e.inputType==="insertFromPaste" || e.inputType==="insertFromDrop"));
  input.addEventListener("scroll",()=>{$("gutter").scrollTop=input.scrollTop;});
  $("project").addEventListener("change",()=>showNote(result.blocks[chosen]));
  async function copyText(element, notice, copied) {
    const text = element.textContent;
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      if (text===element.textContent) notice.textContent=copied;
    } catch {
      if (text!==element.textContent || !element.getClientRects().length) return;
      getSelection().selectAllChildren(element);
      notice.textContent=t("Selected. Copy manually.","已选中，请手动复制。");
    }
  }
  $("copy").addEventListener("click",()=>copyText($("command"),$("copied"),t("Copied.","命令已复制。")));
  $("copy-note").addEventListener("click",()=>copyText($("note"),$("note-status"),t("Result copied.","结论已复制。")));

  $("open").addEventListener("click",()=>$("pick").click());
  async function read(files) {
    const stamp=++revision;
    if (files.length!==1) return message("file");
    const f=files[0];
    if (f.size>engine.MAX_BYTES) return message("size");
    try {
      const value=new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer());
      if (stamp!==revision) return;
      const err=engine.check(value);
      if (err) return message(err);
      if (!sample && source[side] &&
          !window.confirm(t("Replace the selected version with this file?","用文件替换当前选中的版本？"))) return;
      pasteHistory=null;refreshUndo();
      input.value=value.replace(/\r\n/g,"\n");
      replace(input.value,true);
      input.scrollTop=input.scrollLeft=0;
    } catch { if (stamp===revision) message("binary"); }
  }
  $("pick").addEventListener("change",()=>{read($("pick").files);$("pick").value="";});
  const drop=$("drop");
  // Never let dropping a file elsewhere navigate away from the current page.
  for (const event of ["dragover","drop"]) window.addEventListener(event,e=>{
    if (e.dataTransfer.types.includes("Files")) e.preventDefault();
  });
  drop.addEventListener("dragover",e=>{
    if (e.dataTransfer.types.includes("Files")) {e.preventDefault();drop.classList.add("dragging");}
  });
  drop.addEventListener("dragleave",()=>drop.classList.remove("dragging"));
  drop.addEventListener("drop",e=>{
    drop.classList.remove("dragging");
    if (e.dataTransfer.files.length) {e.preventDefault();read(e.dataTransfer.files);}
  });
  lang();
  const start = params.get("case");
  if (start==="blank") analyze();
  else useSample(Object.hasOwn(demo,start)?start:"labels");
  $("app").hidden=false;
})();
