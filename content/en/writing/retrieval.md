---
title: Debugging an answer from a document assistant
description: A small test that separates retrieval errors from generation errors.
---
Ask an assistant for the return period in a policy document. It says 30 days. The current policy says 14. Before changing the model, save the question, the retrieved passages and their document versions.

### Replay with the right passage

Run the same prompt with only the paragraph containing the 14-day rule. If the answer improves, check whether the original search retrieved an obsolete policy, split the rule across chunks or ranked an exception above the rule.

If the answer still fails, ask the model to quote the sentence supporting its answer. Compare the quote with the supplied text. A fluent explanation can hide a missing condition.

### Test the absence of an answer

Remove the policy altogether. The assistant should acknowledge the gap. Keep all three cases as regression tests when changing the index or model in a [self-hosted system](/work/colette/).
