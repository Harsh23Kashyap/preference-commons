# SearchArena numeric acquisition plan

Frozen 28 November 2026 before reading any comparison values or scoring any method. A footer-only probe has read schema/column sizes, not row values.

Source: `lmarena-ai/search-arena-24k`, pinned revision `fac8dcf86146c8773ef020095c5694c9b2bc98d7`, file `data/search-arena-chat-24k.parquet`, 400,678,009 bytes, source LFS SHA-256 `e2277c5adf9eec39f86fac99927a2902d4ccb5406c6bc01678afc10b22382262`. Public/non-gated. The file has 24,069 rows in one row group.

Only select these logical columns:

- model_a, model_b, winner
- judge, turn, timestamp
- system_a_metadata.conv_id, system_b_metadata.conv_id
- primary_intent, languages

These identity, outcome and category columns are needed to validate vote availability and keep related records in one split. Do not select prompts, responses, search traces, model traces, location/country metadata or other system fields. No model is called. The selected columns total about 2.8 MB compressed. Use strict HTTP206 ranges of at most512KiB; count each response body and stop before8MiB total source acquisition, including the65,536-byte footer probe. Never fall back to downloading the400.7MB raw file. Retain a hash/byte ledger. CLI arguments must parse before acquisition and a process lock prevents duplicate runs.

The first acquisition phase may check only schema, missing/valid vote values, unique identifiers, duplicate/turn relationships, and category/model availability. It must not calculate model win rates, fit a lottery/BT model, or compare methods. Identity fields must be profiled without printing raw values. Their semantics and enough independent groups must be established before freezing the final split. If no reliable repeated-conversation grouping is available, stop and report that limitation rather than silently treating rows as independent prompts.

Privacy/licence boundary: the dataset README licenses user prompts under CC BY4.0 and says model outputs retain their provider terms; no blanket Apache licence is claimed. No prompt/output columns are acquired. Anonymous identity columns and row-level votes remain local, ignored working data. Proposed publication contains independently written code, source URLs/hashes, frozen salted-hash split witnesses and aggregate counts/matrices/results only; the exact public boundary will be reviewed before publication. This is research analysis of released comparisons, not a redistribution of model outputs or a new human-subject data collection.
