# Measuring inferred data before relying on it

Status: research for a proposal. Nothing here is a rule yet. If the approach
is accepted it becomes an ADR and a skill; this document is the evidence
behind them.

## The problem

A data mining or knowledge graph project produces three kinds of value:

- **Recorded**: a source states it (a vote, a date).
- **Joined**: a source's value matched to a record in another source.
- **Inferred**: code or a model works it out (a label read from wording, a
  link found by name matching, an extracted entity).

Joined and inferred values can be wrong, and can be missing where they should
exist. Counting how many values are present says nothing about either. The
pilot project, `commons-votes-graph`, has three inferred assets whose accuracy
is recorded as "unmeasured", and one of them showed a symptom only by
accident: 13% of the members identified as moving a motion then voted against
it.

The rule wanted is: measure completeness and accuracy from random samples
checked by hand, widen the asset to the rest of the data only once a test
stated in advance passes, and keep sampling afterwards to catch drift. It
applies before new data is added and retroactively to assets already built.

## Map of this document

1. What is measured: three quantities that need three sampling frames.
2. How to sample.
3. Who checks, and how to correct for the checker's own errors.
4. The gate: a threshold, an interval, and a stopping rule.
5. Rollout in stages and monitoring afterwards.
6. A proposed pipeline, as a sequence of steps.
7. What is not settled.
8. Sources, with what was read and what was not.

## 1. Three quantities, three sampling frames

Write the asset as a set of claimed values. For each unit that should have a
value (a division, a speech, a person), the asset either gives one or does
not.

| Quantity | Definition | Sample from |
| --- | --- | --- |
| Precision | of the values given, the share that are right | the values given |
| Recall (completeness) | of the units that have a true value, the share for which the asset gives the right one | the units, whether or not the asset gave a value |
| Source cleanliness | of the raw records, the share that agree with an independent source | the raw records |

The frame matters more than the estimator. Checking a sample of an asset's
output measures precision and says nothing about recall, because a miss
leaves no trace in the output. Subedi, Shen and Zhao (2026) make this point
formally for entity extraction: no method that looks only at system output
can bound what every system missed, and estimates built from agreement
between several extractors (capture and recapture) were wrong by up to 24% in
their experiments where a sample of 200 fully annotated sentences was within
1% to 5%. Their fix is the one adopted here: sample the *containers* (their
sentences; our divisions or speeches) uniformly and annotate each one
completely, so every true value is reachable.

Consequence for a pipeline: every asset is measured twice, once from its
output (precision) and once from the population of units (recall), and the
second sample is the one that must never be skipped.

## 2. Sampling

**Simple random sampling within strata** is the base design. Strata are
whatever is known to change the process that produced the data: period,
source, document type. A heuristic can hold in one period and fail in the
next when the source changes its conventions, and a pooled estimate hides
that.

**Allocation.** With a fixed budget, strata that are larger or more variable
get more checks (Neyman allocation). Fisch et al. (2024) derive the same
result when automatic labels are also in play: the share of human labels for
stratum $k$ should be proportional to

$$
w_k \, \sigma_k
$$

where $w_k$ is the stratum's share of the population and $\sigma_k$ is the
standard deviation, within the stratum, of the difference between the true
label and the automatic one. Strata where the automatic label is least
trustworthy get the most human attention.

**Clusters.** When several values hang off one unit, checking them together
is cheaper than checking scattered values, because the checker identifies the
unit once. Gao et al. (2019) measured this on a knowledge graph: about 45
seconds to identify an entity and 25 seconds to verify each fact about it.
Their two-stage design samples entities with probability proportional to
their number of facts, then at most $m$ facts within each. The estimate is
the plain mean of the per-entity accuracies and is unbiased. With $m$ around
3 to 5 it cut annotation time by up to 60% against simple random sampling at
the same margin of error, and it gave no advantage when accuracy was near 99%
and only 20 to 30 checks were needed anyway.

**Evolving data.** Gao et al. also treat a graph that grows: keep the old
sample and its labels, treat each new batch as a new stratum, and sample only
the batch. That reuses earlier checks and cut cost by up to 80% against
re-evaluating from scratch. This is the basis for step 5.

**Mechanics.** The sample is drawn by a seeded script from a frozen snapshot
and stored with its seed, so it can be redrawn and audited. Samples are drawn
without replacement.

## 3. The checker

The manual checks in this pipeline are done by the agent that built the
asset. That is cheap and fast and it has one structural weakness: a checker
that shares the builder's blind spots will agree with the builder's errors.
The literature on model judges treats this as a measurement problem with a
known correction.

**The bias.** Let the true accuracy be $\theta$. Let the checker call a right
value right with probability $q_1$ (sensitivity) and a wrong value wrong with
probability $q_0$ (specificity). The share the checker passes, $\hat p$, has
expectation

$$
\mathbb{E}[\hat p] = (q_0 + q_1 - 1)\,\theta + (1 - q_0)
$$

so it overstates $\theta$ when accuracy is low and understates it when
accuracy is high (Lee et al., 2026).

**The correction.** A small calibration sample is labelled by both the
checker and a trusted person. It gives estimates $\hat q_0$ and $\hat q_1$,
and the corrected estimate is

$$
\hat\theta = \frac{\hat p + \hat q_0 - 1}{\hat q_0 + \hat q_1 - 1}
$$

(Rogan and Gladen, 1978, as used by Lee et al.). Its variance has three
terms, one for the checker's sample of size $n$ and one for each half of the
calibration sample, of sizes $m_0$ (items the person found wrong) and $m_1$
(items the person found right):

$$
\operatorname{Var}(\hat\theta) \approx
\frac{\dfrac{\hat p(1-\hat p)}{n}
+ (1-\hat\theta)^2 \dfrac{\hat q_0(1-\hat q_0)}{m_0}
+ \hat\theta^2 \dfrac{\hat q_1(1-\hat q_1)}{m_1}}
{(\hat q_0 + \hat q_1 - 1)^2}
$$

Three practical points follow from that paper:

- The checker's sample $n$ can be made large at little cost, after which the
  interval width is set by the calibration sample alone. In their worked case
  about 200 calibration items gave an interval shorter than 0.1.
- When accuracy is high, most calibration effort should go to items the
  person judges right ($m_1 > m_0$); they give an allocation rule from a
  pilot of about 10 items per class.
- The correction stays valid when the calibration sample has a different mix
  of right and wrong items from the main sample, provided the checker behaves
  the same way on both. A competing family, prediction-powered inference
  (Angelopoulos et al., 2023; Fisch et al., 2024), gives tighter intervals
  but assumes the two samples come from the same distribution.

They also report that with the judges and task they tested, correcting a
judge was *not* yet more efficient than spending the same human labels
directly. So the correction is worth using when human time is the scarce
resource and the checker is good; it does not create information.

**What this means here.** The person's calibration labels are the only anchor
outside the agent. Without them the accuracy figure is the agent's opinion of
its own work. Three safeguards are proposed:

- **Blind labelling.** The checker labels each sampled unit from the source
  alone, without seeing what the asset said. Comparison is done by code.
- **A rubric per asset**, written before labelling, with an "unclear" outcome
  that counts against the asset.
- **A calibration sample labelled by the person**, drawn at random from the
  checker's sample, sized by the variance formula above. A pilot of 20 to 30
  items says whether the checker is good enough for the correction to be
  worth it; if $\hat q_0 + \hat q_1$ is near 1 the checker is no better than
  chance and the person's labels are used alone.

## 4. The gate

For each asset and stratum the spec states, before any checking, a threshold

$$
p_0 = \text{the lowest accuracy at which the asset may be used}
$$

and a confidence level $1-\alpha$. The asset passes when the lower end of the
$1-\alpha$ interval for its accuracy is at least $p_0$, and fails when the
upper end is below $p_0$. In between, more checks are needed.

**Sizes for a fixed sample** (Wilson score interval, 95% two-sided), as a
guide to cost. To show accuracy of at least 90%:

| If the true accuracy is about | Checks needed |
| --- | --- |
| 97% | about 70 |
| 95% | about 140 |
| 93% | about 390 |

and if no error is found in 59 checks the error rate is below 5% at 95%
confidence (29 clean checks for below 10%). An asset close to its threshold
is expensive to certify; one well clear of it is cheap.

**Stopping early.** Checks arrive one at a time, and the natural wish is to
stop as soon as the answer is clear. Looking repeatedly at an ordinary
confidence interval and stopping when it clears the threshold inflates the
error rate. A **confidence sequence** is an interval that is valid at every
sample size at once, so it may be inspected after every check and the
procedure stopped at any time (Waudby-Smith and Ramdas, 2022). Their
"betting" construction has a version for sampling without replacement from a
finite population, which is exactly the case of auditing a fixed dataset; it
adapts to the variance, so a nearly clean asset is settled quickly; and a
one-sided test of "accuracy is at least $p_0$" comes directly from it. There
is a maintained Python implementation (`confseq`).

The older tools, Wald's sequential probability ratio test and industrial
acceptance sampling plans, do the same job with more assumptions. They were
not re-read for this document.

**Many strata.** Gating ten strata at 95% each gives a real chance that one
passes by luck. The simple guard is to split $\alpha$ across the strata of
one asset.

## 5. Rollout and monitoring

**Stages.** The asset is built on one stratum, gated, then widened one
stratum (or one batch) at a time. A stratum that fails stays out and is
recorded as failed, with its counts.

**Continuing audit.** Each new batch, and each rebuild after a code change,
gets a fresh random sample. Following Gao et al., the new batch is a new
stratum and earlier labels are kept. The confidence sequence for the stratum
carries on; an alarm is its lower end falling below $p_0$.

**Cheap signals between audits**, needing no labels: the share of units the
asset covers, the mix of labels it gives, and consistency checks specific to
the asset (in the pilot: a mover voting against their own motion). These do
not replace sampling. They say when to sample sooner.

**Versioning.** A change to the rule or model that produces the asset is a
new method version. Old labels remain valid as ground truth for the same
units, so re-gating a new version costs comparison, not relabelling, as long
as the labels were made blind.

**Recording.** Each asset carries, per stratum: precision and recall with
intervals, the number of checks, the checker's measured sensitivity and
specificity, the date, the data snapshot, and the method version. A
downstream analysis that uses an asset names it, and a guard refuses an asset
that is unmeasured or failed for the strata the analysis covers.

## 6. Proposed pipeline

1. **Declare.** Name the asset, its unit, its strata, the threshold $p_0$ for
   precision and for recall, and the rubric. This goes in the spec, before
   the asset is widened.
2. **Pilot.** Build on one stratum. Draw two seeded samples: from the
   asset's output, and from the units.
3. **Label blind.** The agent labels both samples from the source, without
   the asset's values in view.
4. **Calibrate.** The person labels a random part of the agent's sample.
   Compute the checker's sensitivity and specificity.
5. **Estimate and gate.** Corrected precision and recall per stratum, with
   confidence sequences; stop when each stratum has passed or failed.
6. **Widen.** Next stratum, same steps; earlier labels are kept.
7. **Monitor.** A small sample per batch or rebuild; label-free signals in
   between; alarm when a lower bound crosses the threshold.
8. **Record.** Write the figures where downstream code can read them, and
   have the guard enforce them.

A reusable implementation is small: a sampler (seeded, stratified, optionally
two-stage), a label store keyed by unit and rubric version, an estimator
(Rogan and Gladen correction, confidence sequences), and a report. None of it
is specific to one project's data.

## 7. Not settled

- **Thresholds.** What $p_0$ should be is a judgement about the downstream
  use, not a statistical question. A label used as a model feature tolerates
  more error than one shown to a reader as fact.
- **How much of the person's time.** The variance formula gives the size of
  the calibration sample for a wanted interval width; whether that is 30
  items or 200 per asset depends on how good the checker turns out to be.
- **Correction or direct labels.** Lee et al. found the corrected estimate
  not yet better than direct human labelling in their setting. The pilot
  should compare both on its first asset before the correction is adopted as
  the default.
- **Ambiguous truth.** Some units have no single right answer. The rubric
  needs an outcome for that, and agreement between the person and the checker
  on the calibration sample should be reported (for example Cohen's kappa).
- **Recall of rare values.** Uniform sampling of units finds few instances of
  a rare value. Stratifying by a proxy helps only if every stratum, including
  the one where the proxy says "nothing here", is sampled at a known rate
  (Subedi et al., 2026).
- **Dependence between checks.** Values from the same document or day are not
  independent. Cluster sampling handles this in the estimate; the confidence
  sequence then has to run over clusters, not items.

## 8. Sources

Read for this document (main text; appendices and proofs not checked):

- Gao, Li, Xu, Sisman, Dong, Yang. *Efficient Knowledge Graph Accuracy
  Evaluation.* VLDB 2019. arXiv:1907.09657.
- Lee, Zeng, Jeong, Sohn, Lee. *How to Correctly Report LLM-as-a-Judge
  Evaluations.* ICML 2026. arXiv:2511.21140.
- Fisch, Maynez, Hofer, Dhingra, Globerson, Cohen. *Stratified
  Prediction-Powered Inference for Hybrid Language Model Evaluation.* NeurIPS
  2024. arXiv:2406.04291.
- Waudby-Smith, Ramdas. *Estimating means of bounded random variables by
  betting.* 2022. arXiv:2010.09686. (Introduction, the without-replacement
  section and the summary.)
- Subedi, Shen, Zhao. *Auditing Recall of Named Entity Recognition Systems
  via Representative Sentence Sampling.* 2026. arXiv:2612.25443. A recent
  preprint; its numbers are its own experiments.

Cited through the above or from general knowledge, not re-read:

- Rogan, Gladen. *Estimating prevalence from the results of a screening
  test.* 1978.
- Angelopoulos et al. *Prediction-powered inference.* 2023.
- Wald. *Sequential Analysis.* 1947.
- Wilson score interval; Neyman allocation; Cohen's kappa.

Found in the search and not read, possibly relevant to step 7: work on
auditing labels with confidence sequences, on release decisions under
evaluator drift, and on anytime-valid inference from model annotations with
adaptive human auditing (all 2026 preprints).
