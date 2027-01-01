"""Build or verify the offline browser preview. Python 3.10+, standard library."""
import argparse
import base64
import hashlib
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs" / "inspect"
URL = "https://jsksjosk199-lang.github.io/readme-replay/"
ARCHIVE = SITE / "readme-replay-browser.zip"

GUIDE = """# Readme Replay · Offline exercise / 离线试用

Extract the ZIP and open Readme-Replay.html in a modern browser. Choose English
in the header if necessary. Checking files does not require a network connection.

1. Open samples/current.md. Switch to Earlier and open samples/before.md.
   The same example moved from line 4 to line 8.
2. Replace the earlier file with samples/duplicate.md. The example now has
   two earlier matches, on lines 4 and 10. Review both before choosing one.
3. Clear all. Open samples/annotated.md. The line 4 example has a decorated
   opening label. The selector skips it and can select line 8.
4. Select Package tabs. Inspect the labels for the two package managers.
   Only line 16 can be selected by line. Try downloading the checklist.
5. Open a file in Earlier first. Only that file should remain until you
   add Current. Expand Share the result to copy a note without any source
   text or line numbers. Sharing is optional.
6. Choose Console prompts. Line 5 prints an apparent prompt on line 6.
   Choose Separate output and check the two remaining prompts on lines 5 and 13.
7. Choose Step order. Compare Current L5 with Earlier L7. Swap the two sample
   steps. All three commands now match in order, with different comments.
8. Choose Python prompts and try python on a copy. The label changes.
   Lines 4 and 5 start prompts. Lines 6 and 7 continue the second prompt.

All samples are invented. You do not need to install dependencies or run any
of the examples. The tool reads text locally. It cannot verify command output.
The checklist includes line numbers, modes and selection results. Review it
before sharing. CLI commands assume a separate CLI and a Git checkout.

## 中文说明

解压后打开 Readme-Replay.html 即可离线使用。若显示英文，可在页面顶部切换语言。

1. 打开 samples/current.md，再点“旧版本”并选择 samples/before.md。
   相同命令由第 4 行移至第 8 行。
2. 将旧版换成 samples/duplicate.md。第 4 行和第 10 行都有相同的代码。
3. 清空后打开 samples/annotated.md。第 4 行上方有高亮标记，
   第 8 行才是首条可以直接按行选择的命令。
4. 试试“文档站代码组”。查看两个选项卡的标签和第 16 行的命令，再下载清单。
5. 也可以先在“旧版本”打开文件。此时演示内容会清除，等你加入“当前版本”再比对。
   展开“只分享检查结论”，可复制不含原文和行号的结论。是否分享由你决定。
6. 试试“输出像命令”。第 6 行是第 5 行打印出来的。点“分开命令和输出”，
   确认只剩第 5 行和第 13 行两处命令。
7. 选择“命令顺序”，对照当前第 5 行和旧版第 7 行。点“调换示例步骤”，
   三步命令的顺序就一致了，注释仍有区别。
8. 选择“Python 提示符”。点“在副本中改用 python”，只有标签改变。
   第 4、5 行是两条提示符。第 6、7 行都是第二条的续行。

文件都是合成样例。检查器不执行命令或验证输出，不上传文档。打包内容不含 CLI 或 Git 仓库。
清单只含行号、模式和选取结果。分享前请自行核对。

- [Source / 源码](https://github.com/jsksjosk199-lang/readme-replay)
- [Public feedback / 公开反馈](https://github.com/jsksjosk199-lang/readme-replay/issues/new?template=field-test.yml)
- [Online / 中文在线版](https://jsksjosk199-lang.github.io/readme-replay/inspect/?lang=zh)

For feedback, use an invented label and the expected line number. Leave out private
material. 反馈请使用虚构的代码块标签和行号，不要提交私人资料。See LICENSE.
"""


def digest(text):
    """CSP hashes for the exact inline scripts and style, including whitespace."""
    data = hashlib.sha256(text.encode("utf-8")).digest()
    return "'sha256-" + base64.b64encode(data).decode("ascii") + "'"


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Update the offline builder for {before[:42]!r}")
    return text.replace(before, after, 1)


def offline_html():
    page = (SITE / "index.html").read_text("utf-8")
    css = (SITE / "style.css").read_text("utf-8")
    logic = (SITE / "fences.js").read_text("utf-8")
    logic += "\n" + (SITE / "steps.js").read_text("utf-8")
    view = (SITE / "view.js").read_text("utf-8")
    view = once(view, 'let zh = params.get("lang") === "zh";',
                'let zh = params.get("lang") !== "en";')
    view = view.replace('"../', '"' + URL)
    page = page.replace('href="../', 'href="' + URL)
    if "</script" in (logic + view).lower() or "</style" in css.lower():
        raise ValueError("Unexpected closing tag in the offline source")
    page = once(page, '<link rel="stylesheet" href="style.css?v=8">', '<style>' + css + '</style>')
    for script in ("fences.js?v=10", "steps.js?v=1", "view.js?v=12"):
        page = once(page, f'<script defer src="{script}"></script>', "")
    page = re.sub(r'^[ \t]*<a id="offline" .*?</a>\n', '', page, count=1, flags=re.M)
    if 'id="offline"' in page or 'readme-replay-browser.zip' in page:
        raise ValueError("The offline copy must not link to itself")
    page = once(page, "script-src 'self'; style-src 'self';",
                f"script-src {digest(logic)} {digest(view)}; style-src {digest(css)};")
    page = once(page, "</body>", f"<script>{logic}</script>\n<script>{view}</script>\n</body>")
    page = once(page, "浏览器本地处理，不上传文件，不执行命令。", "离线版 · 文件不上传，命令不执行。外部链接需要网络。")
    return once(page, "Local to your browser. No uploads or command execution.",
                "Offline copy · No uploads or command execution. External links need a connection.")


def payload():
    fence = chr(96) * 3
    block = f"{fence}sh\nnpm test\n{fence}\n"
    old = "# Quick start\n\n" + block
    current = "# Quick start\n\n## Requirements\n\nUse Node 24.\n\n" + block
    annotated = (f"# Quick start\n\n{fence}bash {{1}}\nnpm test\n{fence}\n\n"
                 f"{fence}sh\nnpm run docs\n{fence}\n")
    return {
        "Readme-Replay.html": offline_html(),
        "START-HERE.md": GUIDE,
        "LICENSE": (ROOT / "LICENSE").read_text("utf-8"),
        "samples/current.md": current,
        "samples/before.md": old,
        "samples/duplicate.md": old + "\n## Verify\n\n" + block,
        "samples/annotated.md": annotated,
    }


def archive_bytes(files):
    data = BytesIO()
    with ZipFile(data, "w") as archive:
        for name, text in files.items():
            entry = ZipInfo(name)
            entry.compress_type = ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, text.encode("utf-8"))
    return data.getvalue()


def check_archive(files, path=ARCHIVE):
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(files):
            raise ValueError("Unexpected file list. Rebuild the offline kit.")
        for name, text in files.items():
            if archive.read(name) != text.encode("utf-8"):
                raise ValueError(f"Stale {name}. Rebuild the offline kit.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify without writing")
    args = parser.parse_args()
    files = payload()
    if not args.check:
        ARCHIVE.write_bytes(archive_bytes(files))
    check_archive(files)
    print(f"Verified {len(files)} files in {ARCHIVE.name}.")
