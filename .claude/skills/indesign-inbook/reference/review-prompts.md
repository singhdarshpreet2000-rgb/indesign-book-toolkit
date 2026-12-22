# Prompts for review agents (agent type `layout-reviewer`; split large ranges across 2-4 agents in parallel)

## Figure crops (step 5)
Visual QA of figure crops, chapters <list>. Read-only. Each original image has a caption baked into its top (label line,
description lines, maybe a rule or border). The crop must remove all of it and keep all real content. Files:
`<outDir>/figs/chN/` (originals, `list.tsv`, `preview/<key>.png`, `crops.json`). Report only problems, as JSON grouped by
chapter that can be pasted into `overrides.json` ({"fig9_3": {"top": 0.057, "why": "..."}}), fractions of the original.
End with: checked N, problems M.

## Pages (step 9)
Review pages <a>-<b> of <book>. Read-only. Images: `<outDir>/pages/sheetNN.png` (12 pages each) and `pXXX.png`.
Target look: <sample pages>; rules: `.claude/skills/indesign-inbook/reference/layout-quality.md` and the book spec.
Chapter map: <openers, unit pages>. Accepted, do not report: <list>.
Report only real defects as page | problem | concrete fix: large odd blank space, caption not with its figure, remaining
baked-in captions, stranded headings or header bars, letter-spaced lines, running heads on blank pages, tables unreadable.
Finish with: verdict ship or fix.
