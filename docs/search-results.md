# Which field was true?

[中文说明](#中文说明) · [Offline check](#offline-check) · [Original workflow](https://github.com/jsksjosk199-lang/runfilm/blob/b98dfca7ad244e32f318e48872e02892f3bd6bb3/.github/workflows/readme-workspace.yml#L39)

Can a code search find a workflow we know uses Readme Replay? We used Runfilm, another project under the same account, as a control. On December 28, 2026, a Codex-assisted check with GitHub CLI 2.101.0 on Windows gave these results. All three commands exited 0.

| Question | Observation |
| --- | --- |
| Did `gh search code` return the workflow path? | `false` |
| Did a separate REST search return it on this page? | `total_count=0`, `incomplete_results=true`, `page_hit=false` |
| Did the file at the pinned commit contain the Action reference? | `true`, on line 39 |

The [workflow run](https://github.com/jsksjosk199-lang/runfilm/actions/runs/51595479585) is separate evidence that GitHub ran the job. A line in a file alone cannot tell you that.

## Offline check

Here are the three fields from the second observation. The example prints the JSON and a marker for one field. It uses Python's standard library and makes no requests.

```python
import json

page = {"total_count": 0, "incomplete_results": True, "page_hit": False}
print(json.dumps(page))
print("page-hit=yes" if page["page_hit"] is True else "page-hit=no")
```

In a trusted Git checkout containing this guide, use Python 3.10+ and Git 2.31+. Pick an unused review filename.

```text
python skills/readme-replay/scripts/replay.py inspect --repo . --doc docs/search-results.md --python-example --heading "Offline check" --save-review search-review.json
```

Read the selected example and check the project first. The runner can access your machine and network. If you approve, run these separately.

```text
python skills/readme-replay/scripts/replay.py run --repo . --review search-review.json --expect true
python skills/readme-replay/scripts/replay.py run --repo . --review search-review.json --expect page-hit=yes
python skills/readme-replay/scripts/replay.py run --repo . --review search-review.json --expect page-hit=no
```

Expect Replay exits **0, 1, 0**. The first check passes because the incomplete flag is true. The second catches the missing path on this page. The last confirms the observation. The Python example exits 0 each time. For your own data, derive a unique marker from the exact field you care about, or assert the condition in your own test.

## How to check a known file

These optional commands use an authenticated GitHub CLI and make read-only requests. Run them directly in Bash, separately from Replay. Search results can change. Keep credentials out of saved examples and reviews.

```text
gh search code readme-replay --repo jsksjosk199-lang/runfilm --extension yml --json path --jq 'any(.[]; .path == ".github/workflows/readme-workspace.yml")'
```

The [CLI search](https://cli.github.com/manual/gh_search_code) uses GitHub's legacy code search. To see the [incomplete flag](https://docs.github.com/en/rest/search/search#timeouts-and-incomplete-results), ask for a search page explicitly. Here `page_hit` is a field we compute from `items`.

```text
gh api -X GET search/code -f 'q=readme-replay repo:jsksjosk199-lang/runfilm extension:yml' --jq '{total_count, incomplete_results, page_hit: any(.items[]; .path == ".github/workflows/readme-workspace.yml")}'
```

An empty page leaves the repository question open. For a known path, use the [Contents API](https://docs.github.com/en/rest/repos/contents#get-repository-content) at a fixed commit. The following looks for a literal marker. Check the surrounding YAML too, since a comment could contain the same text.

```text
gh api repos/jsksjosk199-lang/runfilm/contents/.github/workflows/readme-workspace.yml -X GET -f ref=b98dfca7ad244e32f318e48872e02892f3bd6bb3 --jq '.content | @base64d | contains("uses: jsksjosk199-lang/readme-replay@7f14c41b935c367214a11dfcf3aeaae3a51633a9")'
```

## 中文说明

这次用同一账号维护的 Runfilm 做对照，已知某个提交的工作流第 39 行引用了 Readme Replay。Codex 协助核验时，GitHub CLI 搜索没有返回这条路径，单独请求的搜索结果又标明 `incomplete_results=true`。按提交号直接读取文件能找到这行。工作流是否运行成功，另看上方的运行记录。

只做[离线实验](#offline-check)不需要 GitHub 账号。先检查选中的 Python 代码，再分别运行三条复跑命令。只找 `true` 会误把“检索不完整”当成命中。改查 `page-hit=yes` 后能拦住这次误判。最后一条确认本页没有返回该路径，其他页面和检索范围之外的情况仍然未知。
