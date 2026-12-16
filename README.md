# PC-Corpus
**Persian–Chinese parallel corpus construction and subtitle alignment**

PC-Corpus is a research project for low-resource multilingual NLP, bilingual sentence alignment, and machine translation. Its associated publication investigates the construction of a Persian–Chinese parallel corpus from timestamped TED subtitles using a duration–length alignment method.

| Attribute | Description |
| --- | --- |
| Corpus | PC-Corpus |
| Languages | Persian and Chinese |
| Source | TED Talk subtitles |
| Number of bilingual talks collected | 1,950 |
| Number of aligned sentence pairs | 100,500 |
| Subtitle format | SRT |
| Alignment method | Duration–length-based modification of the Gale–Church algorithm |
| Domains | Technology, entertainment, design, science, culture, and academic talks |
| Publication year | 2019 |

## Research publication

Mohammad Hadi Mohammadi, Qiao Pan, Dehua Chen, and Marjan Kamyab. **PC-Corpus: A Persian-Chinese Parallel Corpora.** *Journal of Physics: Conference Series*, 1176(2), 022002, 2019. [DOI: 10.1088/1742-6596/1176/2/022002](https://doi.org/10.1088/1742-6596/1176/2/022002).

## Corpus pipeline

```mermaid
flowchart LR
  A[Persian and Chinese subtitles] --> B[Historical date filter]
  B --> C[Exact timestamp matching]
  C --> D[Sentence grouping]
  D --> E[Quality diagnostics]
  B --> F[Duration-length alignment experiment]
```

The timestamp baseline pairs cues with matching start and end times, then groups them using Persian and Chinese sentence-ending punctuation. A separate experimental aligner uses monotonic dynamic programming with 1:1, 1:0, 0:1, 2:1 and 1:2 transitions.

## Corpus statistics

| Language | Characters | Words (as reported) | Sentences |
| --- | ---: | ---: | ---: |
| Persian | 13,189,048 | 2,680,891 | 100,500 |
| Chinese | 4,288,174 | 4,288,174 | 100,500 |

## Getting started

Python 3.10+; no third-party runtime packages required.

```bash
python -m unittest discover -s tests -v
```

For researchers who independently hold the necessary authorization and possess the compatible local subtitle archive, place it in `data/`:

```bash
python scripts/match_timestamps.py data/PC-Corpus.zip outputs/exact
python -m zipfile -c outputs/exact.zip outputs/exact/pairs_exact_timestamp.tsv
python scripts/group_sentences.py outputs/exact.zip outputs/sentences
```

Alternatively, supply the existing exact-timestamp ZIP directly to `group_sentences.py`.

To run the experimental dynamic-programming method on a small batch:

```bash
python scripts/align_duration_length.py data/PC-Corpus.zip outputs/dp --limit 100
```

Remove `--limit` to attempt all eligible talks.

## Data access and rights

Due to copyright and redistribution restrictions on TED Talk content, this repository does not contain TED subtitle text, bilingual sentence pairs, or original source archives.  

For further information, see [data formats and provenance](docs/DATA.md) and [rights notice](NOTICE.md). Researchers must independently obtain any necessary authorization before collecting or processing TED content. No license or redistribution rights for third-party content are granted through this repository.  

## Citation

Use [CITATION.cff](CITATION.cff) or the publication DOI above when citing this research.
