# Checkable science

_A proof of concept, and the thinking behind it. December 2026._

Science has a shaky foundations problem. A paper builds on other papers, but the only way it says so is a citation, which is a pretty loose way of saying "this is backed up by that". It doesn't say which sentence depends on which result, or how strong that result was in the first place. So a small study gets cited, someone builds a hypothesis on top of it, someone else builds on that, and a few years later quite a lot depends on something nobody has looked at in a while.

What I'd like is for every finding to be written down in the same shape: what was measured, on whom, how precisely, the exact words it came from, and what's been built on it. Then how much to trust something could come from the evidence instead of from how sure the writing sounds, and when something near the bottom fails, everything above it would drop too.

The reason I think this matters now is AI. Models reason well, but most of what they know about how strong a finding is comes from how confident the writing sounded. I'd also hypothesise that having it all in one consistent shape would help them find things nobody has connected yet.

This repo is a small, working version: a record format, a checker, scoring rules, and eight real papers on one question worked through end to end.

## How a finding gets stronger without new evidence

Say a small study of 72 students finds that self-control seems to run out the more you use it. Then other papers build on it, and the pattern looks something like this (the papers are made up):

![Three made-up papers, read top to bottom. Paper A says "these results suggest self-control runs out with use", sounds a little sure, and has 72 students underneath. Paper B cites A and says "earlier work shows self-control runs out with use", sounds fairly sure, and has the same 72 underneath. Paper C cites B and says "because willpower runs out, schedule hard decisions early in the day", sounds completely sure, and still has the same 72 underneath, drawn faintly. The words suggest, shows and because are highlighted.](docs/figures/paper-chain.svg)

I don't think anyone does anything wrong here. Each author summarises the one before slightly more confidently, which is just what people do, but the evidence underneath never changes, and by Paper C you can't see the 72 students any more.

It doesn't work the other way round either: when a finding fails, the papers built on it mostly don't notice. In three big replication projects, the papers that failed to replicate had been cited more than the ones that replicated (Serra-Garcia and Gneezy, 2021). After a failed replication, citations of the original only drop a little, about 14% on average in one study of 228 papers (Clark, Connor and Isch, 2023), and in another, fewer than 3% of later papers citing the original also cited the replication (von Hippel, 2022).

The made-up example is loosely based on a real one. Ego depletion is the idea that self-control gets used up the more you use it. A 2010 review pooled 198 published tests and found a medium-to-large effect (Hagger et al., 2010). In 2016 a preregistered replication across 23 labs and 2,141 people found almost nothing (Hagger et al., 2016). To be fair, that one's famous, so most people in the field (and most AI models) know about it. I'm more interested in all the smaller findings that never got a big replication, or got one that the papers built on them never noticed.

## Why maths got there first

AI loves proofs, mostly because a proof can be checked. In November Levent Alpöge, working with Claude, released a Lean proof of the Riemann hypothesis, and the Lean FRO and the Mathlib Initiative certified the statement and the proof the next day ([report](https://thenextweb.com/news/lean-mathlib-certify-riemann-hypothesis-proof-alpoge-claude)). What's certified is the Lean itself, not a human write-up. From what I understand, a lot of it pulls in rarer results from random pockets of Mathlib, things someone had already proved and checked, and that's really what set this off for me. The building blocks were already there, and you could trust them without checking them again yourself.

Science can't have that library, at least not the same one, because you can't prove a finding. You can only say how much you trust it, and why. So the closest thing is a library where every block says how much weight it can take:

|              | In Lean                                 | In science                                                             |
| ------------ | --------------------------------------- | ---------------------------------------------------------------------- |
| Status       | proved, or not                          | a confidence from 0 to 1, with its reasons                             |
| Lifetime     | true forever                            | measured on someone, somewhere, at some point                          |
| Dependencies | each theorem names exactly what it uses | most citations are background; the real dependencies have to be found |

## The idea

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

Each finding starts with a score based on how it was done: 0.80 for a randomised experiment, 0.60 for an observational study, then 0.10 off for fewer than 100 people and 0.10 off for not being preregistered ([RULES.md](RULES.md) has the rest). So a small experiment like Paper A, with 72 students and no preregistration, starts at 0.60. Then there are two rules for how scores combine:

![Two rules. A chain is only as strong as its weakest link: links scored 0.90, 0.12 and 0.80 give 0.12. Two separate chains are harder to break than one: with chain A at 0.12 and chain B at 0.50, both fail with 0.88 × 0.50 = 0.44, so at least one holds with 1 − 0.44 = 0.56.](docs/figures/scoring-rules.svg)

And a failed replication lowers whatever it contradicts. In version 0 the contradicted score is multiplied by one minus the replication's own starting score, so a large preregistered replication starting at 0.80 takes a 0.60 finding down to 0.12, and everything built on it is recomputed. On a small, made-up web of conclusions, where each arrow points to a conclusion built on the one before:

![A big preregistered replication contradicts "self-control is a limited resource", which drops from 0.60 to 0.12. Built on it, "restraint cuts later effort" drops from 0.60 to 0.12, and on that, "schedule hard decisions early" drops from 0.60 to 0.12. Also built on it, "glucose restores self-control" drops from 0.60 to 0.12, and on that, "fatigue lowers diligence", which is also built on separate field data, drops only from 0.80 to 0.56.](docs/figures/replication-cascade.svg)

Those are the numbers the code prints for this example. The advice about scheduling decisions is two steps away from the replication and never mentions it, but it drops just as far. The fatigue one drops less, because one of its two chains never depended on the theory.

Like Lean's kernel, the scoring is deliberately dumb. It never asks whether a claim sounds plausible, only what the recorded evidence adds up to. That might be wrong, because surprising results do replicate less often, but I'd rather test whether plausibility should count than build it in from the start.

The numbers aren't probabilities, at least not yet. They're scores from published rules, and the test further down is there to find out whether low scores actually pick out the findings that later fail to replicate. The rules are also deliberately simple: a strict probabilistic chain would multiply rather than take the weakest link, and the second rule assumes the chains are independent, which they often aren't (same lab, same task). Shared labs and samples are recorded so they only count once, but the rules are the part I most expect to change.

## Why I think it's worth doing

Back to AI. There are structured places a model can look up facts about _things_, like Wikidata, and papers and who cites who, like OpenAlex. I'm not sure there's one for findings in general, with what was measured, how strongly, and what later work builds on it, although there are pieces for single fields, like FReD for psychology replications. With one, a model could say how sure it is about a finding and point to exactly why, instead of passing on how confident the papers sounded.

There's another benefit too, and I think it's a big one. A lot of what we know is stuck in dark corners: tables in supplementary PDFs, data portals with their own column names, papers that haven't been opened in twenty years. Or it's been absorbed into training data, which is a bit like having read something once and half remembering it. I'd hypothesise that having it all in one place, in one consistent shape, would make it much easier for a model to find things nobody has connected yet: a finding from one field that matters in another, or the gaps, like things that have never been measured together, or questions where every study comes from the same lab. I can't show that yet.

## What already exists

Quite a lot. statcheck has been recomputing p-values from published test statistics since 2016, which is most of what my arithmetic check does. Greenberg (2009) traced the Paper A to C pattern above through the citations around one claim in muscle disease research. scite sorts citations into supporting, contrasting and just mentioning. Nanopublications and micropublications package single claims with where they came from. The Open Research Knowledge Graph describes what papers contribute in a structured way. DARPA's SCORE programme put confidence scores on thousands of social science claims and checked them against replications, and FReD pairs over a thousand psychology findings with replications of them. GRADE has been rating medical evidence by hand for about twenty years.

As far as I can tell, what's missing is the join: findings with their real dependencies, confidence that comes from the evidence and passes along those dependencies, and the whole thing tested against what replications later found. Where a standard already exists I've mostly used it ([docs/standards.md](docs/standards.md) has the list), partly because there's no point reinventing it, and partly so that if someone disagrees with a choice, they're arguing with a standard they already know, not with my schema. The link types should probably map onto CiTO, the citation typing ontology, and don't yet.

## How it could go wrong

The hardest part is the words. Deciding that "willpower" in one paper and "ego strength" in another mean the same thing is where this could go wrong without anyone noticing. Sometimes the mapping is what people are actually arguing about: a lot of the ego depletion debate comes down to whether ignoring words that pop up during a video really uses self-control. So every mapping between words carries its own confidence and the reason for it, and the contested ones are marked as contested, with the quote that makes them so.

Joining everything up also makes it very easy to find things that aren't there. The dataset tool once found that natural disasters seemed to reduce mental illness. They don't: the figure was mental illness as a _share_ of all ill health and early death, and disasters push that total up. A lot of consistent records would make that kind of mistake easier to make, so any discovery has to be checked the way any data-mined result should be: found on one half of the data, confirmed on the other half, and shown not to turn up in shuffled data, where there's nothing real to find.

AI will misread papers sometimes. That's why every record quotes the words it came from and why the statistics get recomputed. The next step is a person checking a random sample, with the error rate published. How sure the extraction is and how sure the finding is are kept separate.

And it would be very easy to overfit the rules to the famous failures, since I already know how they turned out. So does the model doing the extraction, which has almost certainly read about the replications. The best I can do there is report the results separately for replications published after its training cut-off. The real test is 150 findings drawn at random from FReD, each recorded only from what was published before its replication, with the rules frozen in this repo before anyone looks. To pass, the scores have to beat a flat guess (36%, the share that replicated in the Open Science Collaboration's 2015 project), and rank findings better than sample size alone and p-value alone. Nothing's frozen yet, and the result goes here either way.

Some things are left alone on purpose. The scores are for claims, never people. Funding is recorded but not counted, even though industry-sponsored studies do report favourable results more often and a Cochrane review found the usual risk-of-bias checks don't explain why (Lundh et al., 2017). How much it should count is something the replication test can answer, so I'd rather not guess. "Should" claims, like the scheduling advice above, are scored only on the evidence under them, because the "should" part is about values. And anyone can publish their own rules and run them on the same records side by side, the way different analysts read one set of company accounts.

I originally thought of this for the humanities, but that's where evidence is hardest to pin down, because it's archival and textual, not numbers. So I've started with quantitative findings, where it's possible to check whether the idea works at all, and I'd like to come back to the humanities once it does.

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

Next is the replication test, and trying the same records on a few very different fields to see where the shape breaks.

## Why I'm putting this out

I suppose I keep coming back to the building block idea. Something was shown once, maybe in the 70s, maybe on not that many people, and a surprising amount has been built on it since. I'd like there to be somewhere you can look at it and see how strong it really was, and what depends on it now.

If you think any of it is wrong, please open an issue.

---

What's built, how to run it, the full results and every design choice are in [docs/proof-of-concept.md](docs/proof-of-concept.md). The code is MIT licensed; the records, rules and writing are CC BY 4.0, and quoted passages keep their authors' own licence ([details](docs/proof-of-concept.md#licences)).
