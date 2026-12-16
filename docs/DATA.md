# Dataset interface and provenance

The code repository intentionally contains no TED subtitle lines or corpus files. Store authorized local data in the ignored `data/` directory.

## Source archive layout

- `PC-Corpus-v3/manifest.csv`: IDs, slugs, dates, eligibility flags and folder names.
- `PC-Corpus-v3/talks/<folder>/fa.srt` and `zh-cn.srt`: timestamped subtitle tracks.
- Original per-talk metadata and checksum records should remain with the source archive.

## Generated data

- `pairs_exact_timestamp.tsv`: talk ID, slug, recording/publication dates, timing, bilingual cue text and method.
- `sentence_candidates.tsv`: adds cue count, grouped text, review status and diagnostic flags.
- `pairs_gale_church.tsv`: experimental DP cue alignments, source/target timestamps and transition type.
- Per-talk statistics and JSON reports support auditability.
