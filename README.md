# Preference Commons

An independent study of [Robust AI Evaluation through Maximal Lotteries](https://proceedings.mlr.press/v306/khalaf26a.html), with a public-vote experiment and a browser application for exploring model selection under disagreement.

The count-aware extension **missed its frozen target**. Against the paper's TV-robust lottery at the same development-selected radius, it gained **0.763 percentage points** on the weakest eligible test group and **0.192 points** pooled. A 1-point weakest-group gain was required. Both paired 95% bootstrap intervals include zero.

[Interactive application](https://harsh23kashyap.github.io/preference-commons/) · [Full findings](FINDINGS.md) · [Frozen protocol](PROTOCOL.md) · [Validation](VALIDATION.md)

The application has two parts. The evidence bench replays every saved candidate and exposes training-pair counts, missing comparisons, model allocations and negative group changes. The audience-shift game solves a separate authored three-model example in the browser, including an exact-clone experiment and the full coordinate range of equally optimal allocations. It makes no model calls and does not represent new human results.

## Actual scope

The paper's total-variation optimization is implemented independently with SciPy. It is checked against separate adversary optimizations, known games and clone/permutation properties. The public-data study uses 13 fixed Search Arena models and four search intents, with a fixed split by released judge identifier before fitting or bootstrap. The source notebook's full experiment pipeline, every figure and all theoretical results are outside the reproduction claim.

Search Arena has 24,069 released rows. Fixed filters retain 7,694 recorded preferences across 4,235 identifier clusters; 5,280 preferences are decisive, including 202 self-comparisons with zero off-diagonal information. Only non-text columns were acquired. Public artifacts contain aggregate counts and hash-only split witnesses, with no raw vote records, prompts, responses, locations or released identifiers.

The extension replaces each off-diagonal margin with a pessimistic lower payoff using a count allowance γ/√(n + 1). These allowances are **not calibrated confidence bands**. The empirical result does not establish a population or deployment guarantee.

## Run the checks

Python 3.11 and Node are sufficient; no GPU, API credentials or paid service is needed.


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python src/validate_results.py
.venv/bin/python scripts/check_browser_game.py
.venv/bin/python scripts/check_site.py
.venv/bin/python scripts/build_site.py
python3 -m http.server 8810 --directory website
```

The native metric validator recounts 44 development candidates, 44 test curves and six policies directly from public aggregate counts. It deliberately does not import the study's scoring routine. The authored browser LP is compared against independent SciPy solutions on 60 games, including every optimal-face coordinate range.

The complete fitting/bootstrap run needs the locally held row projection. To reacquire it from the pinned public source, read [ACQUISITION_PLAN.md](ACQUISITION_PLAN.md), then use the bounded acquisition and materialization scripts. They refuse to overwrite their outputs. The already recorded input hashes remain the reference: do not silently regenerate a different source or split. Public CI validates saved results without fetching raw source data or rerunning the research.

## Evidence and boundaries

- [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md) records which paper and source files were actually read.
- [FINDINGS.md](FINDINGS.md) separates the primary test, descriptive sensitivities and next hypothesis.
- [AMENDMENTS.md](AMENDMENTS.md), the three hash ledgers and the saved development selection preserve decisions made before scoring.
- [THIRD_PARTY.md](THIRD_PARTY.md) records source terms and font/editor provenance.
- [UI-REVIEW.md](UI-REVIEW.md) and [DELIVERY.md](DELIVERY.md) report browser and publication evidence with explicit manual gaps.

The page tools support enlarged text and local content/source editing. Their HTML download is a content-and-styles snapshot; the repository is the complete interactive application. The download does not package model evidence, external fonts or JavaScript modules.

Own code is MIT licensed. Source data and fonts retain their respective terms. This study is independent of the paper's authors and their institutions; no endorsement is implied.
