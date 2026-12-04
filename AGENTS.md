# OpenCode instructions

- Read `plan.md` and `data/README.md` before proposing an analysis. Follow the plan and ask before changing it. List analysis choices you make.
- Never modify `data/raw/`. Write generated data to `data/derived/`, numbered scripts to `src/`, and tables and figures to `results/`.
- After every filter, merge or drop, report row counts before and after and explain why the operation was needed. Check join keys for duplicates and unmatched rows.
- Check the observed residence labels and joined column names before validating coverage. Count urban, rural and combined rows separately. Reject missing or non-finite numerators and missing, non-finite or nonpositive denominators before dividing.
- Compare the observed keys with the complete expected province × survey year × residence grid before any summaries. Counting provinces within each observed year cannot detect a year that is absent entirely.
- Select raw fields by name and validate province codes as canonical zero-padded text. In a review copy, distinguish files outside the review scope from files missing in the project.
- Every reported number must come from a file in `results/`. Name the script that produced it.
- Fix seeds wherever randomness is used. Log the prompt, output, model name and version for each model call. Keep credentials and personal information out of logs and hosted model inputs.
- Make causal claims only when the design supports them. State uncertainty about column definitions and flag any analysis choices that need review.
- Keep the guided run, autonomous run and independent audit in separate result subfolders. Log observed issues and evidence in `mistakes.md`.
