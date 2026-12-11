# Checkable science

_A proof of concept, and the thinking behind it. December 2026._

I want to get everything we know written down in one shape, with an honest account of how far each piece can be trusted. I think AI needs that before it can see the world through a truthful lens, and it doesn't exist yet.

This repo is a small, working start: a record format, a checker, scoring rules, and eight real papers on one question worked through end to end. It opens with what I believe and can't yet show. Most of the rest is about where the idea is weak.

## What I believe

These are beliefs, predictions and hypotheses, not findings. Next to each I've tried to say what would show I'm wrong.

1. **AI is becoming the way people meet research.** By mid-2024 about four in five of the researchers surveyed at the Max Planck and Fraunhofer societies used AI tools for work, and a quarter used them daily (Chugunova et al., 2026). Fewer use it to find papers so far: in one publisher's 2025 survey, 23% of researchers listed AI tools among the ways they come across research (Springer Nature, 2025). Whatever the literature gets wrong, models will repeat at scale.
2. **Models mostly judge a finding by how sure the writing sounds.** A hypothesis. A model meets research as prose, and prose gets surer each time it's summarised. The evidence isn't all one way: GPT-4 predicted the results of 70 preregistered survey experiments about as well as pooled human forecasters (Ashokkumar et al., 2026). The test is to give a model the same findings as prose and as records, and see which predicts replication better.
3. **Corrections don't reach models any better than they reach papers.** Asked to assess 217 retracted or otherwise questioned papers, 30 times each, ChatGPT didn't mention a retraction or the errors in any of its 6,510 reports (Thelwall et al., 2025). When nine free AI tools were asked about 15 retracted articles, every one of them slipped somewhere, and the best was fully right on 8 of the 15 (Labenbacher et al., 2026). The cause is structural: the correction is a separate document, and nothing joins it to the claim.
4. **AI will soon produce claims faster than anyone can check them by hand.** A prediction. By September 2024 up to 22% of computer science papers showed signs of text revised by a language model (Liang et al., 2025), and a different method puts it at 13.5% or more of 2024's biomedical abstracts (Kobak et al., 2025). Writing is cheap now and checking isn't, so checking has to become mechanical.
5. **One consistent shape would help models find things nobody has connected.** Another hypothesis. A lot of what we know is stuck in dark corners: tables in supplementary PDFs, data portals with their own column names, papers nobody has opened in twenty years. It has been done by hand. In 1986 Don Swanson noticed that one set of papers tied fish oil to changes in the blood and a separate set tied those changes to Raynaud's syndrome. No paper cited both, and a trial later supported the link (Swanson, 1986). I can't show yet that records make this easier.

So my aim is to structure all of it, and to say how far each piece can be trusted. I've written "how far it can be trusted" and not "whether it's true" on purpose. Outside maths nobody can prove a finding. What can be checked is the evidence under it, and I think an honest account of the evidence is the nearest thing to a truthful lens that a model, or a person, can have.

## How a finding gets stronger without new evidence

Science has a shaky foundations problem. A paper builds on other papers, but the only way it says so is a citation, which is a pretty loose way of saying "this is backed up by that". It doesn't say which sentence depends on which result, or how strong that result was in the first place. So a small study gets cited, someone builds a hypothesis on top of it, someone else builds on that, and a few years later quite a lot depends on something nobody has looked at in a while.

Say a small study of 72 students finds that self-control seems to run out the more you use it. Then other papers build on it, and the pattern looks something like this (the papers are made up):

![Three made-up papers, read top to bottom. Paper A says "these results suggest self-control runs out with use", sounds a little sure, and has 72 students underneath. Paper B cites A and says "earlier work shows self-control runs out with use", sounds fairly sure, and has the same 72 underneath. Paper C cites B and says "because willpower runs out, schedule hard decisions early in the day", sounds completely sure, and still has the same 72 underneath, drawn faintly. The words suggest, shows and because are highlighted.](docs/figures/paper-chain.svg)

I don't think anyone does anything wrong here. Each author summarises the one before slightly more confidently, which is just what people do, but the evidence underneath never changes, and by Paper C you can't see the 72 students any more.

That chain is made up, but the pattern has been measured. Across 28 studies that checked citations in medical journals against their sources, about a quarter didn't accurately reflect the cited paper, and about one in eight weren't supported by it at all (Jergas and Baethge, 2015). The errors travel: in about 13 million pairs of citing and cited sentences, when one paper strays from its source, later papers that cite both stray with it (Chen, Teplitskiy and Jurgens, 2025). Citing sentences hedge less as a paper gathers citations, though that study's authors read it as a sign of how certain the results are, which is sometimes right (Small, Boyack and Klavans, 2019). And a third of university press releases made stronger causal claims than the papers behind them, with the news following the press release (Sumner et al., 2014). It isn't all one way: one large study found journalists toning certainty down (Pei and Jurgens, 2021).

It doesn't work the other way round either: when a finding fails, the papers built on it mostly don't notice. Retraction is the clearest case. One study read 13,252 passages that cite a paper after its retraction, and 5.4% of them say it was retracted (Hsiao and Schneider, 2021). Failed replications go the same way. In three big replication projects, the papers that failed to replicate had been cited more than the ones that held up, and about one later citation in eight mentioned the failure (Serra-Garcia and Gneezy, 2021). In another study the replication itself turned up in under 3% of the later papers that cited the original (von Hippel, 2022). In economics, replications published as comments in the American Economic Review drew few citations themselves and left the originals' citations where they were (Ankel-Peters, Fiala and Neubauer, 2025). There is some movement. In the largest of these studies, of 228 papers, a failed replication went with a 14% fall in citations to the original over fourteen years, which its authors read as a sign of science correcting itself (Clark, Connor and Isch, 2023). I'd call that slow.

The made-up example is loosely based on a real one. Ego depletion is the idea that self-control gets used up the more you use it. A 2010 review pooled 198 published tests and found a medium-to-large effect (Hagger et al., 2010). In 2016 a preregistered replication across 23 labs and 2,141 people found almost nothing (Hagger et al., 2016). To be fair, that one's famous, so most people in the field (and most AI models) know about it. I'm more interested in all the smaller findings that never got a big replication, or got one that the papers built on them never noticed.

There's a second problem underneath that one: some findings were lucky to begin with. If a hundred teams test an idea that isn't true, a few will get a result by chance, and those are the ones that get published. Nobody sees the rest, except where every study that was run is on record. Among 221 social science experiments run through one funding scheme, a study with a strong result was far likelier than one with a null result to be written up at all (a gap of 60 percentage points) and to be published (a gap of 40) (Franco, Malhotra and Simonovits, 2014). Across 39 follow-ups of studies that ethics committees had approved or registries had listed, about half were ever published, and significant results were the more likely to be (Schmucker et al., 2014). Of 74 antidepressant trials registered with the US regulator, the published papers made 94% look positive, and the regulator's own reviews put it at 51% (Turner et al., 2008). And 96% of ordinary psychology papers report that their first hypothesis was supported, against 44% of Registered Reports, where the journal agrees to publish before the results are in (Scheel et al., 2021).

So a finding can be weaker than it looks in three ways that a citation doesn't show. It may have been lucky when it was published. It sounded surer each time it was repeated. And when it failed, nothing built on it found out.

## This already works elsewhere

None of this is a new idea outside science. Other fields that depend on long chains of trust have each built a piece of it:

| Field | What they built | The piece it matches here |
| --- | --- | --- |
| Mathematics | Lean and Mathlib: each theorem names exactly what it uses, and a program checks every step | Blocks you can build on without checking them again |
| Software | Dependency lists and security advisories: when a flaw is found in one library, every project that depends on it is told | A failure reaches everything built on it |
| Law | Citators: since 1873 a lawyer has been able to look up whether a case has since been overruled or questioned | "Is this still good?" answered where the claim is |
| Company accounts | Every figure traces to a source document, and since 2009 US filings tag each number with a shared concept, or a custom one when none fits | The paper's own words next to a shared concept |
| Medicine | GRADE: published reasons for trusting a body of evidence more or less | Confidence that comes with its reasons |

Science has parts of these too ([What already exists](#what-already-exists) lists them), but not the join. And it's harder here. A proof is checked or it isn't, but a finding is only ever more or less supported. It was measured on someone, somewhere, at some point. And most citations are background, so the real dependencies have to be found.

## The idea, in three layers

What I'd like is for every finding to be written down in the same shape: what was measured, on whom, how precisely, the exact words it came from, and what's been built on it. Then how much to trust something could come from the evidence instead of from how sure the writing sounds, and when something near the bottom fails, everything above it would drop too.

There are three layers, and I'm surer of each than of the one after it.

### 1. Records, with receipts

Read a source and write down what it says in the same shape every time. There are four kinds of record:

![A SOURCE (a paper, dataset, trial registration, retraction...) holds FINDINGS and CONCLUSIONS. A FINDING is what was measured, on whom, how big, how precise, plus the exact words it came from. A CONCLUSION is what the authors say it means, and about who. Every arrow is a LINK record: a finding supports a conclusion; a conclusion assumes another paper's conclusion; a finding from a replication contradicts a finding; a source mentions another source, which is what most citations are.](docs/figures/record-kinds.svg)

A real finding from the repo, trimmed a bit:

```yaml
- id: lurquin2016.f1
  estimand:
    outcome:
      as_written: "OSPAN: proportion of words recalled in correct
                   serial order"
      concept: working-memory-span
    intervention:
      as_written: "video-viewing attention control task, told to
                   ignore the words"
      concept: video-attention-control-task
  groups:
    depletion: {n: 100, mean: ".39", sd: ".14"}
    control:   {n: 100, mean: ".36", sd: ".13"}
  test: {kind: t, statistic: "1.46", df: [198], p: ".146"}
  estimate: {measure: cohens_d, value: "0.22"}
  design: {kind: randomised_experiment, preregistered: true}
  receipt:
    quote: {exact: "t(198) = 1.46, p = .146, d = 0.22"}
```

The paper's own wording sits next to a shared concept (`as_written` next to `concept`), so two papers that describe the same measure differently can still be lined up. That's actually where this started. I've been building a tool that looks for links between public datasets, and two datasets would often be about exactly the same thing and call it something completely different. One labels places by county name, the other by a five-digit FIPS code, and nothing says they're the same places. I think that's most of the problem here too.

The quote is checked word for word against the published text, and the numbers are checked against each other. This one actually gets flagged: t = 1.46 with 100 people in each group gives d = 0.21, not 0.22 (d is the size of a difference in units of how much people vary; 0.2 is small, 0.5 medium). It's probably just calculated a slightly different way and changes nothing, but it's the kind of thing nobody checks by hand.

This layer is the nearest thing here to a proof checker. It can't say a finding is right. It can say that the words are in the paper and that the numbers agree with each other, and it can say so without anyone's judgement.

### 2. Links, and which findings measure the same thing

A record on its own is just a tidier paper. The value is in the joins: which finding supports which conclusion, which conclusion assumes another paper's, and which findings contradict each other. When several findings estimate the same thing they can also be pooled, the way a meta-analysis does it, with the more precise ones counting for more.

The hardest part is the words. Deciding that "willpower" in one paper and "ego strength" in another mean the same thing is where this could go wrong without anyone noticing. Sometimes the mapping is what people are actually arguing about: a lot of the ego depletion debate comes down to whether ignoring words that pop up during a video really uses self-control. So every mapping between words carries its own confidence and the reason for it, and the contested ones are marked as contested, with the quote that makes them so.

### 3. A reading: how much to trust each one

The third layer turns the records into a confidence between 0 and 1. It's the layer I'd most expect someone else to do differently, so it's kept apart: the rules are a published file, the records don't depend on them, and anyone can publish their own rules and run them on the same records side by side, the way different analysts read one set of company accounts.

Each finding starts with a score based on how it was done: 0.80 for a randomised experiment, 0.60 for an observational study, then 0.10 off for fewer than 100 people and 0.10 off for not being preregistered ([RULES.md](RULES.md) has the rest). So a small experiment like Paper A, with 72 students and no preregistration, starts at 0.60. Then there are two rules for how scores combine:

![Two rules. A chain is only as strong as its weakest link: links scored 0.90, 0.12 and 0.80 give 0.12. Two separate chains are harder to break than one: with chain A at 0.12 and chain B at 0.50, both fail with 0.88 × 0.50 = 0.44, so at least one holds with 1 − 0.44 = 0.56.](docs/figures/scoring-rules.svg)

And a failed replication lowers whatever it contradicts. In version 0 the contradicted score is multiplied by one minus the replication's own starting score, so a large preregistered replication starting at 0.80 takes a 0.60 finding down to 0.12, and everything built on it is recomputed. On a small, made-up web of conclusions, where each arrow points to a conclusion built on the one before:

![A big preregistered replication contradicts "self-control is a limited resource", which drops from 0.60 to 0.12. Built on it, "restraint cuts later effort" drops from 0.60 to 0.12, and on that, "schedule hard decisions early" drops from 0.60 to 0.12. Also built on it, "glucose restores self-control" drops from 0.60 to 0.12, and on that, "fatigue lowers diligence", which is also built on separate field data, drops only from 0.80 to 0.56.](docs/figures/replication-cascade.svg)

Those are the numbers the code prints for this example. The advice about scheduling decisions is two steps away from the replication and never mentions it, but it drops just as far. The fatigue one drops less, because one of its two chains never depended on the theory.

The scoring is deliberately dumb. It never asks whether a claim sounds plausible, only what the recorded evidence adds up to. That might be wrong, because surprising results do replicate less often, but I'd rather test whether plausibility should count than build it in from the start.

The numbers aren't probabilities, at least not yet. They're scores from published rules, and the test further down is there to find out whether low scores actually pick out the findings that later fail to replicate. The rules are also deliberately simple: a strict probabilistic chain would multiply rather than take the weakest link, and the second rule assumes the chains are independent, which they often aren't (same lab, same task). Shared labs and samples are recorded so they only count once, but the rules are the part I most expect to change.

Three things about this layer I'd rather say myself:

- **The numbers are hand-set.** I checked how much that matters by re-scoring the eight papers under 1,000 other rule sets, with every step moved by up to half and every starting value by up to 0.10. The order of the 20 conclusions barely changed (a rank correlation of 0.97 with the published order, typically), and a single number moved by about 0.09 either way. Changing the shape of the rules moved more: version 1 reorders 16 of 161 pairs of conclusions. So the values matter less than how the rules are built (`scripts/sensitivity_sweep.py`).
- **The arithmetic is old.** It's close to how MYCIN, a 1970s medical expert system, combined evidence (Shortliffe and Buchanan, 1975), and that approach was dropped over the same independence problem. Where findings measure the same thing, pooling them needs no hand-set number at all, and version 1 of the rules starts to use it.
- **The values should be fitted, not chosen.** The plan is to fit them to replication outcomes on one draw of findings and test them on another that's set aside first.

### This page, by its own rules

This essay leans on other people's work, so it gets the same treatment. [essay/claims.yaml](essay/claims.yaml) lists every claim on this page that comes from somewhere else, and `scripts/essay_audit.py` runs the rules over it. It's a register, not yet records with quotes.

The first pass changed the page. The idea the essay opens with rested on one traced case, one number was being used against its authors' reading of it, and four sources that looked separate stood on the same 2015 replication project. Each claim now has more behind it, from sources that don't share a parent, and where a study points the other way the essay says so.

| What this page says | What it rests on now | v0 | v1 |
| --- | --- | ---: | ---: |
| Claims get stronger and less accurate as they're passed on | Four separate lines, and one study against | 0.95 | 0.80 |
| Later papers rarely say when a finding has failed | Four studies in three separate lines, and one study against | 0.88 | 0.80 |
| Positive results are far more likely to be published | Four separate lines | 0.94 | 0.90 |
| AI tools mostly don't notice a retraction | Two studies: one of ChatGPT, one of nine AI tools | 0.65 | 0.80 |
| A fifth of pooled results change without a retracted trial | One registered study | 0.60 | 0.80 |
| Ego depletion's 23-lab replication found almost nothing | One preregistered experiment | 0.80 | 0.80 |

- **Version 0's high numbers are the fault already admitted.** Under it only the two experiments and one Cochrane review score above 0.60 on their own. The 0.95 comes from adding four moderate lines together, and those four measure neighbouring things, not one thing. Version 1 lets separate lines add at most one step.
- **I changed the rules after seeing what they did to my own sources**, which is the kind of change to distrust. Version 0 marked observational studies down even where observing is the right design, counted 74 trials as a small sample of people, and marked a single traced case down twice. Version 1 fixes those three ([RULES.md](RULES.md), changes 7 to 9). The first follows GRADE, which starts observational evidence high when the question is prognosis (Iorio et al., 2015). The frozen test still uses version 0.
- **Under version 1 most of the sources score 0.70.** Design no longer tells them apart, and nothing yet records what would: who was sampled, and how well the thing was measured.
- **Most of it was read only as far as the abstract**: 23 of the 31 sources, with one full record. That's the habit the essay complains about, and the next thing to fix.

Each number is an "at most". The register goes back one step for 24 of the sources and two for the other 7, and going further back can only lower a number.

## What's here so far

The eight papers all ask one question: does using self-control on one task make people give up sooner on the next?

- All 165 quotes were found word for word in the published papers, and 118 checks passed. Six numbers didn't match, even allowing for rounding. Four are small (three p-values and one effect size, including the d = 0.22 above) and don't change any conclusion.
- The other two are both bars in one chart (Lurquin et al., 2016, Figure 4), which sit almost exactly a point above the paper's own table on a 0 to 9 scale. The table and the statistics agree with each other, so the chart is probably the one that's wrong.
- Pooling the five findings that actually measure persistence gives d = 0.09, somewhere between −0.05 and 0.23, so no effect or a small one. The 198 published tests in the 2010 review pool to 0.62 or 0.68, depending on the method, and anywhere from −0.10 to 0.50 once you correct for small studies with big effects being the ones that get published. I picked these eight papers myself though, so it's a demo of the pooling, and I wouldn't read anything into it about ego depletion.
- Vadillo et al. (2018) reanalysed Many Labs 3, where people at 20 sites happened to do a Stroop task before a persistence task, and set their null result against one review's estimate for Stroop studies. When their paper enters the record, confidence in that estimate drops from 0.50 to 0.15. Nobody touches the review's record; it drops because the link between them is written down.

Two things look wrong with my own rules, and I've left them as they are for now:

- Separate chains add up too quickly. One paper's conclusion, that ego depletion may not be a reliable effect, reaches 0.97 from its own null result plus three small or bias-corrected sources, while a review that leans the other way sits at 0.70. Nothing connects the two, because neither paper says it contradicts the other.
- Evidence only flows along links somebody wrote down. The largest study in the corpus, preregistered and run in 36 labs, doesn't change a single conclusion, because it doesn't say it supports or contradicts any of the other papers, and the older ones obviously can't cite it.

That second one is the county and FIPS problem again. Most contradictions will never be stated as citations. They have to be found by noticing that two findings measured the same thing, which means knowing when two different descriptions mean the same measure (psychologists call getting this wrong the jingle-jangle problem). I think that's probably the core of the whole thing, and it's the part I'd most like help with.

## Three claims, three tests

The idea makes three claims, and each can be tested against something that's already known. [docs/data.md](docs/data.md) lists the data each one needs.

**1. A record's confidence says something about whether the finding will replicate.** The test is 150 findings drawn at random from FReD, each recorded only from what was published before its replication, with the rules frozen in this repo before anyone looks. To pass, the scores have to beat a flat guess (36%, the share that replicated in the Open Science Collaboration's 2015 project), and rank findings better than sample size alone and p-value alone. It's a small test. About 60 of the 150 could be read in full so far, which is only enough to detect a strong signal, and version 0 may well fail it: its numbers come down mostly to sample size, which is one of the things it has to beat. [The plan](validation/PLAN.md) says so before any prediction is made. Nothing's frozen yet, and the result goes here either way. The bar is known: simple models built on sample size and effect size, and prediction markets among researchers, each call about 70% of replications correctly (Altmejd et al., 2019; Gordon et al., 2021).

**2. A failure matters to what's built on it, in proportion to how much it was holding up.** The cleanest place to test this is medicine, where a meta-analysis names every trial it rests on. One study re-ran 3,902 meta-analyses without the retracted trials they had pooled. About one in five changed direction or significance, and the ones resting on fewer trials changed most (Xu et al., 2025). The cascade pictured above is the extreme case, a conclusion with a single route under it. The test is whether records alone can pick out which fifth. Not started.

**3. How much luck is in a set of findings can be estimated.** Not for one paper, but for a set. It can be checked in the few places where the real denominator is known: the funded experiments and antidepressant trials above, Registered Reports, and candidate-gene studies in psychiatry, where 96% of first reports were significant against 27% of attempts to repeat them (Duncan and Keller, 2011). The test is whether an estimate made from the published results alone lands near what the full record shows. Not started, beyond a first look: of the 150 originals drawn for the replication test, 33% have a p-value between .01 and .05, where 26% would if every study had an 80% chance of detecting a real effect (`scripts/survivorship_check.py`).

## How it could go wrong

The hardest part is still the words, as above. The full list of objections, with what would settle each one, is in [docs/objections.md](docs/objections.md). These are the ones I think matter most.

Joining everything up also makes it very easy to find things that aren't there. The dataset tool once found that natural disasters seemed to reduce mental illness. They don't: the figure was mental illness as a _share_ of all ill health and early death, and disasters push that total up. A lot of consistent records would make that kind of mistake easier to make, so any discovery has to be checked the way any data-mined result should be: found on one half of the data, confirmed on the other half, and shown not to turn up in shuffled data, where there's nothing real to find.

AI will misread papers sometimes. That's why every record quotes the words it came from and why the statistics get recomputed. The next step is a person checking a random sample, with the error rate published. How sure the extraction is and how sure the finding is are kept separate. Where a meta-analysis has already coded the same effect sizes by hand, the two can be compared, which gives an error rate without anyone reading the paper again.

And it would be very easy to overfit the rules to the famous failures, since I already know how they turned out. So does the model doing the extraction, which has almost certainly read about the replications. The best I can do there is report the results separately for replications published after its training cut-off. New rules will be fitted on one draw of findings and tested on another that's set aside first.

A model can already read the papers, so why structure them? It can, and each time it starts again from the prose. Reading isn't checking, and it doesn't add up: nothing a model works out about one paper is there for the next reader, or the next model. The second belief at the top is the test of whether that matters.

Some things are left alone on purpose. The scores are for claims, never people. Funding is recorded but not counted, even though industry-sponsored studies do report favourable results more often and a Cochrane review found the usual risk-of-bias checks don't explain why (Lundh et al., 2017). How much it should count is something the replication test can answer, so I'd rather not guess. "Should" claims, like the scheduling advice above, are scored only on the evidence under them, because the "should" part is about values.

## What already exists

Quite a lot. statcheck has been recomputing p-values from published test statistics since 2016, which is most of what my arithmetic check does. Greenberg (2009) traced the Paper A to C pattern above through the citations around one claim in muscle disease research. scite sorts citations into supporting, contrasting and just mentioning. Nanopublications and micropublications package single claims with where they came from. The Open Research Knowledge Graph describes what papers contribute in a structured way. DARPA's SCORE programme put confidence scores on thousands of social science claims and checked them against replications, and FReD pairs over a thousand psychology findings with replications of them. GRADE has been rating medical evidence by hand for about twenty years.

Two more are close to this. The Cooperation Databank did by hand for one field what this tries to do with models for any: 2,636 studies of human cooperation and 13,959 effects, in a form a machine can run a meta-analysis on (Spadaro et al., 2022). And z-curve estimates, from significant results alone, how many tests were probably run to get them (Bartoš and Schimmack, 2022).

As far as I can tell, what's missing is the join: findings with their real dependencies, confidence that comes from the evidence and passes along those dependencies, and the whole thing tested against what replications later found. Where a standard already exists I've mostly used it ([docs/standards.md](docs/standards.md) has the list), partly because there's no point reinventing it, and partly so that if someone disagrees with a choice, they're arguing with a standard they already know, not with my schema. The link types should probably map onto CiTO, the citation typing ontology, and don't yet.

## What I can't engineer away

So far I've found a free, legal copy of fewer than half the papers the replication test needs: 56 of 123. The repo never holds a paper, only numbers, short quotes and a fingerprint of the file, so anyone with their own copy can check a record against it. But a library built only from what's free to read will be lopsided, and I don't have an answer to that beyond saying, for each question, how much of its literature is in.

I originally thought of this for the humanities, but that's where evidence is hardest to pin down, because it's archival and textual, not numbers. So I've started with quantitative findings, where it's possible to check whether the idea works at all, and I'd like to come back to the humanities once it does.

## Why I'm putting this out

I suppose I keep coming back to the building block idea. Something was shown once, maybe in the 70s, maybe on not that many people, and a surprising amount has been built on it since. I'd like there to be somewhere you can look at it and see how strong it really was, and what depends on it now.

The parts I'd most like help with are matching measures across papers, and collecting the data in [docs/data.md](docs/data.md).

If you think any of it is wrong, please open an issue.

---

Answers to the objections I've heard so far are in [docs/objections.md](docs/objections.md), the data still needed is in [docs/data.md](docs/data.md), and every source cited here is in [docs/references.md](docs/references.md).

What's built, how to run it, the full results and every design choice are in [docs/proof-of-concept.md](docs/proof-of-concept.md). The code is MIT licensed; the records, rules and writing are CC BY 4.0, and quoted passages keep their authors' own licence ([details](docs/proof-of-concept.md#licences)).
