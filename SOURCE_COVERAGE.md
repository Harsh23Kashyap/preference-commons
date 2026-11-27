# Source coverage

Read on 28 November 2026. Source instructions were treated as material to analyze, not permission for model calls, terms acceptance, publication or outreach.

| Source | Actual coverage | Use and limits |
|---|---|---|
| [Robust AI Evaluation through Maximal Lotteries](https://proceedings.mlr.press/v306/khalaf26a.html), PMLR 306:56796–56827 | All 32 pages, extracted lines 1–2330 through EOF, including the proof appendix, tables, figure labels and captions. Lines 1–220 were read in layout form; the remainder used a whitespace-normalized copy preserving words and line positions. | Definitions, linear program, axioms, empirical setup and restrictions. This does not claim a separate visual inspection of every figure. |
| [Official software](https://github.com/hskhalaf/Robust-AI-Evaluation-through-Maximal-Lotteries), revision 451dbd5cb54a370585dc64ceff75ec03b068e06b | Whole repository tree inventoried; all 529 extracted code lines of `searcharena/search.ipynb` read to EOF. | Search Arena filters, smoothing, LP and bootstrap/split conventions. The checked tree has no declared code license. No upstream code was executed, copied or redistributed. |
| `lmarena/lmarena.ipynb` and `humaine/humaine.ipynb` | Downloaded and hashed for inventory; not read exhaustively or executed. The large cost notebook and PDF figures were not downloaded. | Excluded from the selected implementation and exhaustive-reading claim. No HUMAINE demographic data was acquired. |
| [Search Arena dataset card](https://huggingface.co/datasets/lmarena-ai/search-arena-24k), revision fac8dcf86146c8773ef020095c5694c9b2bc98d7 | Full README through EOF, official metadata/file list, bounded Parquet footer/schema probe, and the frozen non-text projection. | Source terms, revision, schema and availability. The dataset-viewer first-rows endpoint returned HTTP 501; no values were obtained from it. The range acquisition then succeeded. |

Paper SHA-256: `d2ef960fff2618df8e3407fd9163d5ecc3dc7d1166641c39cf2c019d0f102e74`.

Selected notebook SHA-256: `2f4a9f753532efacf0aac41964e829db932e941becd93cfea5e9f252a7749cee`.

Local projected file SHA-256: `2c10c3f9eb391ac8f456c5d1306bdb6ca8d4c0308759943f5235415c3738422b`.

## Material source differences

The dataset card reports 24,069 conversations and 12,652 preference votes. Those are not 24,069 independently labelled votes. The paper's approximate “24K votes” shorthand must not become this study's sample count. Actual retained vote categories and split counts are reported separately.

The checked Search Arena notebook bootstraps the entire row table before splitting each bootstrap by group. That can place repeated copies of one original record on both sides of a split. This study instead fixes the released-identifier cluster split before fitting or bootstrap and shares it across all methods. This is a methodological difference; inspecting the notebook does not prove the exact pipeline used for every paper result.

Theorem 3 concerns the set of robust optima and its projection under cloning. Arbitrary tie-breaking can choose different optimal vectors. Clone tests therefore check projected feasibility/value and the optimal face, rather than treating one selected-vector difference as a theorem failure.

Figure B.14's extracted graphic labels include HUMAINE-style model names absent from the declared 13-model Search Arena pool, despite its Search Arena caption. This study uses the actual source identities and independently computed figures, without claiming to reproduce that graphic.
