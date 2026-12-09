#!/usr/bin/env python3
"""Build the static status page from the JUnit results of a CI run.

Only counts, Python versions, the run date and links are written to the page.
Test names, failure messages and file paths are never copied into it.

Usage:
    python tools/status_page/build_status.py --results results \
        --versions 3.11 3.13 --job-result success \
        --repo-url URL --run-url URL --out site
"""

import argparse
import html
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

TAIPEI = timezone(timedelta(hours=8))


def read_counts(path):
    """Return the counts of one JUnit file, or None when there is no usable result."""
    try:
        root = ET.parse(path).getroot()
        suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
        total, failures, errors, skipped = (
            sum(int(suite.get(key, 0)) for suite in suites)
            for key in ("tests", "failures", "errors", "skipped")
        )
    except (OSError, ET.ParseError, ValueError):
        return None
    if total == 0:
        return None
    return {
        "total": total,
        "passed": total - failures - errors - skipped,
        "failed": failures + errors,
        "skipped": skipped,
    }


def overall(results, job_result):
    """Return (passed, note). The page is green only when nothing is missing or failed."""
    if any(counts is None for counts in results.values()):
        return False, "部分 Python 版本沒有測試結果，請查看執行紀錄。"
    if any(counts["failed"] for counts in results.values()):
        return False, "有測試案例未通過，請查看執行紀錄。"
    if any(counts["skipped"] for counts in results.values()):
        return False, "有測試案例被略過，未全部執行。"
    if job_result != "success":
        return False, "測試案例以外的步驟未通過，請查看執行紀錄。"
    return True, ""


def describe(counts):
    if counts is None:
        return "沒有結果"
    text = "通過 {passed} / {total}".format(**counts)
    if counts["failed"]:
        text += "，未通過 {failed}".format(**counts)
    if counts["skipped"]:
        text += "，略過 {skipped}".format(**counts)
    return text


STYLE = """
:root { --ok: #1a7f37; --bad: #b42318; --ink: #1f2328; --soft: #59636e; --line: #d8dee4; }
* { box-sizing: border-box; }
body { margin: 0; background: #f6f8fa; color: var(--ink);
       font-family: system-ui, -apple-system, "Segoe UI", "Microsoft JhengHei", sans-serif; }
main { max-width: 720px; margin: 0 auto; padding: 40px 24px; }
h1 { font-size: 1.4rem; margin: 0 0 4px; overflow-wrap: anywhere; }
.soft { color: var(--soft); font-size: .9rem; margin: 4px 0; }
.state { background: #fff; border: 1px solid var(--line); border-left: 6px solid var(--ok);
         border-radius: 8px; padding: 16px 20px; margin: 20px 0; }
.state.bad { border-left-color: var(--bad); }
.state strong { font-size: 1.5rem; color: var(--ok); }
.state.bad strong { color: var(--bad); }
table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid var(--line); }
th, td { text-align: left; padding: 12px 16px; border-bottom: 1px solid var(--line); }
a { color: #0969da; }
.links a { margin-right: 20px; }
.cards, .bar { display: none; }

/* Phone layout: one card per version and a fixed bar at the bottom. */
@media (max-width: 600px) {
  main { padding: 20px 16px 96px; }
  table, .links { display: none; }
  .cards { display: block; }
  .card { background: #fff; border: 1px solid var(--line); border-radius: 8px;
          padding: 14px 16px; margin-bottom: 12px; }
  .card b { display: block; margin-bottom: 4px; }
  .bar { display: flex; position: fixed; left: 0; right: 0; bottom: 0; background: #fff;
         border-top: 1px solid var(--line); padding-bottom: env(safe-area-inset-bottom); }
  .bar a { flex: 1; text-align: center; padding: 18px 8px; text-decoration: none; }
}
"""

PAGE = """<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>api-test-portfolio 測試狀態</title>
<style>{style}</style>
</head>
<body>
<main>
<h1>api-test-portfolio 測試狀態</h1>
<p class="soft">最近執行：{when}（臺灣時間）</p>
<section class="state{state_class}">
<strong>● {state}</strong>
{note}
</section>
<table>
<tr><th>執行環境</th><th>結果</th></tr>
{rows}
</table>
<div class="cards">
{cards}
</div>
<p class="links"><a href="{run_url}">本次執行紀錄</a><a href="{repo_url}">專案原始碼</a></p>
<p class="soft">本頁顯示最近一次自動測試的結果，不代表任何服務目前是否在線上。</p>
</main>
<nav class="bar"><a href="{run_url}">執行紀錄</a><a href="{repo_url}">原始碼</a></nav>
</body>
</html>
"""


def render(results, job_result, run_url, repo_url, now):
    passed, note = overall(results, job_result)
    rows = "\n".join(
        "<tr><td>Python {}</td><td>{}</td></tr>".format(html.escape(v), describe(c))
        for v, c in results.items()
    )
    cards = "\n".join(
        '<div class="card"><b>Python {}</b>{}</div>'.format(html.escape(v), describe(c))
        for v, c in results.items()
    )
    return PAGE.format(
        style=STYLE,
        when=now.astimezone(TAIPEI).strftime("%Y-%m-%d %H:%M"),
        state="全部通過" if passed else "未通過",
        state_class="" if passed else " bad",
        note='<p class="soft">{}</p>'.format(note) if note else "",
        rows=rows,
        cards=cards,
        run_url=html.escape(run_url),
        repo_url=html.escape(repo_url),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the test status page.")
    parser.add_argument("--results", required=True, help="folder with junit-<version>.xml files")
    parser.add_argument("--versions", required=True, nargs="+", help="expected Python versions")
    parser.add_argument("--job-result", required=True, help="result of the CI test job")
    parser.add_argument("--run-url", required=True)
    parser.add_argument("--repo-url", required=True)
    parser.add_argument("--out", required=True, help="output folder")
    args = parser.parse_args(argv)

    results = {
        version: read_counts(Path(args.results) / "junit-{}.xml".format(version))
        for version in args.versions
    }
    page = render(results, args.job_result, args.run_url, args.repo_url,
                  datetime.now(timezone.utc))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    print("Wrote {}".format(out / "index.html"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
