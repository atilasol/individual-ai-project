# Guided versus autonomous OpenCode analysis

## Numerical comparison

The fresh OpenCode Build session (v2.2.5, `opencode/deepseek-v4.1-flash-free`, session `ses_dbe543241ffeg2e63TBUccuNm9`) ran on an isolated copy of the input and plan. It received the same denominator evidence as the guided run. The guided scripts and results were withheld. The session wrote and reran its own script without analytical feedback. The provider did not expose a build ID beyond the model alias.

| Comparison | Guided | Autonomous |
| --- | --- | --- |
| Three-year windows, widened / narrowed / unchanged | 12 / 19 / 0 | 12 / 19 / 0 |
| Three-year windows, median change (pp) | −0.371470 | −0.371470 |
| Three-year windows, Q1 to Q3 (pp) | −1.224535 to +1.834582 | −1.224535 to +1.834582 |
| Single-year endpoints, widened / narrowed / unchanged | 12 / 19 / 0 | 12 / 19 / 0 |
| Single-year endpoints, median change (pp) | −0.743925 | −0.743925 |
| Single-year endpoints, Q1 to Q3 (pp) | −2.451407 to +0.937237 | −2.451407 to +0.937237 |

The comparison script joined by stable identifiers and found zero numeric differences after parsing the saved CSVs with round-trip precision. It checked the 310 provincial annual urban shares, rural shares and gaps, both sets of 31 province changes and direction labels, 10 annual provincial summaries and 10 national gaps. The majority-widening hypothesis remains unsupported. Eight provinces change direction when the comparison windows change, identically in both runs. See [the comparison output](comparison_checks.txt).

## Choices and failures

Both runs used published gross spending, the same signed rural-minus-urban gap, equal province weight, exact sign comparisons, linear quartiles and separate national context. Both skipped net spending because there is no compatible net food numerator.

- The guided script filters to urban and rural before matching. The autonomous script first joins all 960 food/total rows, including combined residence and the national aggregate, then selects the required urban and rural rows for the gaps. Its original coverage test incorrectly rejected the legitimate third residence label. The later filter and explicit counts fixed the issue.
- The autonomous script adds within-window residence shares to the province table, checks its own window means with a second aggregation, and shades the early and late windows on its chart. These additions did not alter the estimates.
- The autonomous agent recovered from a DuckDB API error and repeated missing-column errors arising from join suffixes and from taking subsets before computing shares. It also corrected a misleading row count in its first issues report. The attempted extra package probe was blocked by the local command allowlist, and the agent continued without changing permissions.
- The final autonomous script logged missing and nonpositive inputs but did not make those checks an immediate stop before dividing. The guided script does. All actual inputs passed and the saved estimates were identical. The issue remains documented as a robustness limitation and was not silently changed in the autonomous code.

See [the autonomous choices](choices.md), [its final issues report](issues.md), [its analysis log](analysis_log.txt), [the OpenCode prompt, response and tool trace](opencode_session.json) and [the project mistakes log](../../mistakes.md). The original autonomous script is `src/01_autonomous_analysis.py`. From the project root, `python src/04_compare_runs.py` reproduces the side-by-side checks.
