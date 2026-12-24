# Pilot · Does the example still teach the same lesson?

## Reader problem

A translated programming book can read smoothly while reversing a dependency, hiding a qualification or silently fixing code that is deliberately wrong. Preserve the technical argument, the author's timing and the difference between author and editor. Start with English → Russian EPUB. Other languages and genres come after evidence from readers.

## Compare two editions

A. A pinned [BookTrans](https://github.com/sukamenev/booktrans) translation, Russian output with listings left unchanged. Record the version, settings, model and cost. No comparison has been run yet.

B. The same translation after a separate technical edit. Supply source paragraphs and relevant listings, prior terminology decisions and the author's voice notes. Identify the smallest necessary correction, keep the original intent and mark uncertain claims for human review. Keep explanations in the margin. Use the same model and record incremental cost and time.

Also inspect [BiTranslator](https://github.com/eveshi/bitranslator) for sample-chapter review and [Immersive Translate](https://immersivetranslate.com/en/webpage/oreilly-learning-website-translator/) for in-page reading. A glossary and parallel text are already common features.

## Answer key · keep separate from the translation prompt

The sample in this repository is one connected story. Assign the whole story to a single condition per reader.

| Ask after reading | Expected understanding |
| --- | --- |
| What does the timeout tell Pat? | No timely reply. The server may or may not have accepted the request. |
| Why does moving the ID generator into the request function matter? | Each retry would look like a new request. |
| Which log line follows a lost reply after commit? | Only `found job 42`. The two lines are alternatives. |
| Can job 42 run twice? | Yes. Deduplicating creation says nothing about a worker retry. |
| Three clicks on one commit, two deliveries per click. All are accepted. How many jobs? | Three with a key per click, six per attempt, one per commit hash. |
| Why are two green ticks unwelcome on Friday? | Pat actually needed two builds, but neither reproduced the intermittent failure. |

## Decision

Use four independent excerpts including the complete story. Recruit twelve developers, balance topics and order, and hide which tool made each edition. Each reader sees two excerpts per condition, never a repeated excerpt. Test transfer to a new example before asking about style. Have two bilingual editors independently assess voice against the original. Record reading time, factual errors, edits, omissions and cost per chapter.

A proposed threshold for a larger trial is a 15 percentage point lift in correct answers, no new code errors and no loss of voice. A small pilot is directional. If the editor adds no measurable value, keep a configured translator. If readers primarily benefit from easier comparison, focus on the reader. Confirm willingness to pay separately.

## Boundaries

Use original or permitted excerpts. Keep participant details and manuscripts outside Git. Treat all input as untrusted text. Never execute embedded examples. Require an explicit action before using an external model, with the destination, excerpt and estimated usage visible first.
