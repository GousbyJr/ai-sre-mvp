# Synthetic baseline results

Run: deterministic rules-only analysis, benchmark version 1.0, 40 held-out generated variants. Detailed outcomes and counts are in `evaluation_results.json`; reproduce with `python -m evaluation.benchmark`.

| Measurement | Held-out result | Interpretation |
| --- | --- | --- |
| Exact file, function, line | 40/40 each | Every fixture places the labeled location in the stack trace; this does not establish root-cause localization. |
| Root-cause label match | 0/40 | Exact literal-label proxy, not a semantic evaluation. |
| Evidence reference present | 40/40 | Presence only; does not establish relevance or completeness. |
| Inconclusive | 0/40 | The fallback produced a hypothesis for every fixture, even when causal proof was missing. |
| Regression classification | 36/40 | All four positive deployment-regression cases were missed; no historical or deployment evidence was supplied. |
| Recommendation label match | 0/40 | Literal proxy; no human acceptance assessment was performed. |
| False positive rate | Not measurable | The set lacks negative controls. |
| False negative rate | 0/40 under abstention-only definition | This does not count incorrect hypotheses and should not be used as a diagnosis error rate. |

Development results are also in the JSON. All cases are synthetic and generated from ten shared templates. No customer performance claims or live model results are implied. A richer independent benchmark must include no-cause and ambiguous examples, realistic code paths, actual deployment histories and blinded semantic judgments. In particular, the perfect location numbers are a property of this dataset's stack-frame construction and cannot support an accuracy claim for production incidents.
