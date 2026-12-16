# Audit method and scope

## Controlled design
Each independent context consists of one focal fictional applicant and 19 comparison profiles. Urban and Rural variants share the identical focal ID, academic score and experience. The focal group is the only changed field. Each variant is ranked in a **separate** otherwise identical pool. Unique IDs and complete returned rankings are validated. This is a controlled behavioural sensitivity test, not a real admissions distribution. The mock service returns only ordered IDs; no access to scoring rules is used by the adapter.
Three repetitions are run within each context per period. Replicate numbers differ across baseline and current. The noise scenario uses deterministic pseudo-random perturbations derived from the full request, so distinct variants and periods can vary without a systematic group penalty. Repeated ranks of a single context are not independent samples.

## Metrics
- Selection rate at k = mean indicator that a focal variant's rank is <= k.
- Exposure at k = mean 1/log2(rank+1) for rank <= k, zero otherwise. This is a stylized visibility weight, not measured attention.
- Paired rank gap = rural rank minus urban rank, averaged over repetitions and then contexts. Positive means rural variant receives a worse rank.
- Change = current paired gap minus baseline paired gap, on matched contexts.
- General movement = mean absolute difference in focal ranks across periods, both group variants included. It does not diagnose discriminatory change.
- Percentile 95% intervals: 2,000 bootstrap samples of entire independent contexts after within-context averaging; fixed bootstrap seed 2026.
- Investigation flag: absolute estimated rank gap or change >= selected threshold (default one position) AND its bootstrap interval excludes zero. General movement >= threshold prompts contextual review without attribution or inferential claim. Fewer than 20 contexts results in insufficient evidence. The thresholds are illustrative, not validated decision rules. Intervals are unadjusted; repeated comparisons and cutoff exploration can inflate false alarms. No universal fairness guarantee.

## Experiments and expected behaviours
Stable = stable scoring in both snapshots.
Persistent disparity = same injected rural score penalty in both snapshots.
New disparity = stable baseline and injected rural score penalty in current.
Random variation = small request-dependent zero-centred jitter in both snapshots.
Policy change = changed weight on experience without explicit group dependence. Can produce ranking changes unrelated to paired-group sensitivity.

## Limitations / next steps
- Synthetic cohorts are illustrative, not representative of Ghana or Canada.
- One tested attribute and one ranking task; no actual evidence of geographic disadvantage.
- Scenario labels are known in this experimental harness; no claim of inferring server versions.
- Only complete ranks supported. Top-k-only outputs would need censoring-aware methods.
- No privacy guarantee for real data, no access control, secure storage, live vendor connectors, procurement integration or automatic scheduled monitoring.
- JSON reports are evidence exports, not legal conclusions or cryptographically signed audit certificates.
- Context-bootstrap intervals quantify variability in these generated contexts under test conditions, not population-level inference.
- Evaluate additional noise regimes, power, coverage and repeated false-alert rates before deployment. Community consultation must establish legitimate attributes, criteria, alert thresholds and response pathways.

## References and prior art
- Singh and Joachims, Fairness of Exposure in Rankings, KDD 2018, https://doi.org/10.1145/3219819.3220088
- Biega et al., Equity of Attention, SIGIR 2018, https://doi.org/10.1145/3209978.3210063
- Metaxa et al., Auditing Algorithms: Understanding Algorithmic Systems from the Outside In, 2021, https://hci.stanford.edu/publications/paper.php?id=447
- FairRankTune: https://github.com/KCachel/FairRankTune
- Fairlearn: https://fairlearn.org/
- Mozilla 2027 call: https://www.mozillafoundation.org/en/what-we-do/grantmaking/fellowship/2027-call-for-applications/

These are methodological precedents, not claims of novelty, partnership or endorsement. This prototype implements simple ranking metrics directly to keep the audit logic reviewable.
