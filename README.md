# Yakubun · 訳文

**Would a developer reading the translation make the same engineering decision as someone reading the original?**

Yakubun helps an editor answer that question. In Japanese, 原文 (*genbun*) is the original text and 訳文 (*yakubun*) is the translation. The reader puts them side by side. English to Russian is our first language pair.

## Read the sample in a minute

Use Python 3.11+ from this checkout. No third-party packages, model account or API keys are needed for the demo.

```sh
mkdir -p work
python3 -m yakubun review examples/tuesday.epub examples/tuesday.ru.json -o work/tuesday.html
open work/tuesday.html  # macOS, or open the HTML file in any browser
```

*Twice on Tuesday* is an original four-chapter story about retries, lost replies and duplicate builds. Select **Перевод** to read in Russian, **Оригинал** for English, or **Рядом** for both. Open the editor's notes to see why a better variable name fails to fix the bug. The example uses a prepared translation. Its 37 blocks include three shared listings and four optional notes.

## Review a book

```sh
python3 -m yakubun prepare original.epub --to ru -o work/brief.json
# Have an editor or your chosen model complete the packet as work/response.json.
python3 -m yakubun review original.epub work/response.json -o work/review.html
# Or compare a separate translation with the same block structure.
python3 -m yakubun review original.epub translated.epub -o work/comparison.html
```

**What happens locally.** The CLI reads the EPUB spine, creates an editorial brief, checks the response and writes a self-contained HTML reader. It never invokes a model, executes book code or sends text over the network. The brief includes the extracted book. Only share content you are authorized to process. Keep private books, packets and reports under the ignored `work/` directory.

**Packet contract.** Keep `source_id` and `target_language`. Fill each ID in `translations` with a string. Optional `notes` use the same IDs. The source fingerprint covers extracted blocks. In packet mode listings always come from the original EPUB. Inline code uses backticks. See [the example response](examples/tuesday.ru.json). For long books, use only a short permitted test excerpt until chapter budgeting is implemented.

**Review scope.** Checks include missing text, verbatim English passages, altered inline code and changed digit groups. In paired EPUB mode, listings are compared literally. A change to a comment is flagged too. Different document counts or block shapes stop the comparison. Paragraphs with identical shapes may still be misaligned. A clean report cannot establish that the translation preserved meaning, irony or voice.

**Input limits.** Single-rendition EPUB with UTF-8 XHTML. Reads headings, paragraphs, lists and preformatted blocks. Skips images, non-linear content and navigation. Presentation, full tables and cross-links are outside this first reader. No PDF, OCR, DRM handling or EPUB export yet. Output paths must be new.

| Exit | Meaning |
| --- | --- |
| 0 | Packet created or review completed with no mechanical warnings |
| 1 | Review written with blocks to inspect |
| 2 | Input, alignment or output error |

## Development

```sh
python3 -m unittest discover -s tests -v
```

Read the [pilot design](docs/pilot.md) before adding a second translation engine. The first decision is whether technical editing improves comprehension over a strong existing translator.
