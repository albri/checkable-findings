# Checkable Findings

_Why every research finding should carry its evidence with it, and a small working version of the idea. December 2026._

You've probably heard this advice: make your hardest decisions early in the day, because willpower runs out as you use it. It sounds like settled science. Advice like that can rest on surprisingly little, and that's about to matter a lot more.

Say a small study of 72 students finds that self-control seems to run out the more you use it. Other papers build on it, and the pattern looks something like this (the papers are made up):

![Three made-up papers, read top to bottom. Paper A says "these results suggest self-control runs out with use", sounds a little sure, and has 72 students underneath. Paper B cites A and says "earlier work shows self-control runs out with use", sounds fairly sure, and has the same 72 underneath. Paper C cites B and says "because willpower runs out, schedule hard decisions early in the day", sounds completely sure, and still has the same 72 underneath, drawn faintly. The words suggest, shows and because are highlighted.](docs/figures/paper-chain.svg)

Nobody does anything wrong here. Each author summarises the one before a little more confidently, which is just what people do. But the evidence underneath never changes, and by Paper C you can't see the 72 students any more.

I want every research finding written down in a way that keeps the 72 students in view: what was measured, on whom, how precisely, and what has been built on it since. This repo is the start of that: a record format, a checker, a set of scoring rules, and eight real papers worked through end to end.

## A citation is a loose promise

Those three papers are made up, but this happens in real ones, and it's been measured. When researchers checked citations in medical journals against the papers being cited, about a quarter got the source wrong in some way, and one in eight weren't supported by it at all (Jergas and Baethge, 2015). A third of university press releases made stronger causal claims than the paper behind them, and the news followed the press release, not the paper (Sumner et al., 2014). Not everyone inflates (journalists tend to tone certainty down; Pei and Jurgens, 2021), but nothing in a citation records how strong the original was, so nothing stops it.

The problem is how little a citation carries. It says "this is backed up by that" and nothing more. It doesn't say which sentence depends on which result, or how strong that result was in the first place.

And when a finding fails, the papers built on it mostly don't find out. Of more than 13,000 passages citing a paper after it was retracted, about one in twenty mention the retraction (Hsiao and Schneider, 2021). In three big replication projects, the findings that failed had been cited more than the ones that held up (Serra-Garcia and Gneezy, 2021). Across 228 papers, a failed replication went with a 14% fall in citations to the original over fourteen years, which its authors read as science correcting itself (Clark, Connor and Isch, 2023). I'd call that slow.

The 72 students are loosely based on a real case. Ego depletion, the idea that self-control gets used up, was one of psychology's best-known findings. A 2010 review pooled 198 published tests and found a medium-to-large effect (Hagger et al., 2010). In 2016 a preregistered replication (one whose method and analysis were made public before any data came in) ran across 23 labs and 2,141 people and found almost nothing (Hagger et al., 2016). That one is famous, so most people in the field know it failed. What interests me is the thousands of smaller findings that never got their replication, or got one that nothing built on them ever noticed.

And some findings were lucky to begin with. If a hundred teams test an idea that isn't true, a few will get a result by chance, and those are the ones that get published. You only see this where every study that was run is on record. Of 74 antidepressant trials registered with the US regulator, the published papers made 94% look positive; the regulator's own reviews put it at 51% (Turner et al., 2008). And 96% of ordinary psychology papers report support for their main hypothesis, against 44% of Registered Reports, where the journal agrees to publish before the results are in (Scheel et al., 2021).

So a finding can be weaker than it looks in three ways a citation hides. It may have been lucky. It may have sounded surer each time it was repeated. And if it failed, nothing built on it found out.

## Why it matters more now

This used to be a problem for specialists. Now the first reader of research is usually a model. Researchers ask one to find the papers, summarise them and draft the next one, and the rest of us ask one what the science says.

Models are good readers now. That doesn't help, because the trouble was never the reading. It's what there is to read. A model meets research as prose, and prose carries the confidence of whoever wrote it last. It can't see the 72 students unless someone wrote them down next to the claim. Corrections don't travel either. A retraction is a separate document, and nothing joins it to the papers built on the retracted one, so their sentences read exactly as they did before. A better model reads all of this more fluently, but it can't read a connection nobody wrote down.

And there's about to be far more prose. Writing is cheap now and checking isn't. If checking stays manual, it falls further behind every year.

So the thing to fix is that missing connection. A model, or a person, should be able to see what a claim rests on and how strong that was, without having to trust how sure the writing sounds.

## Other fields solved this long ago

Fields where people build on work they can't recheck themselves have each built part of the answer:

| Field | What they built | The piece it matches here |
| --- | --- | --- |
| Mathematics | Lean and Mathlib: each theorem names exactly what it uses, and a program checks every step | Blocks you can build on without checking them again |
| Software | Dependency lists and security advisories: when a flaw turns up in one library, every project that uses it is told | A failure reaches everything built on it |
| Law | Citators: since 1873 a lawyer has been able to look up whether a case has since been overruled | "Is this still good?" answered right where the claim is |
| Company accounts | Every figure traces to a source document, and US filings tag each number with a shared concept | The paper's own words next to a shared concept |
| Medicine | GRADE: published reasons for trusting a body of evidence more or less | Confidence that comes with its reasons |

Science has some of these pieces, but nothing that connects a finding to everything built on it. It's harder here, too. A proof is either checked or it isn't, but a finding is only ever more or less supported: it was measured on someone, somewhere, at some point.

## The idea

Write every finding down in the same shape: what was measured, on whom, how precisely, the exact words it came from, and what's been built on it. Then how much to trust something comes from the evidence instead of from how sure the writing sounds, and when a finding fails, everything built on it drops too.

It comes in three layers.

### 1. Records, with receipts

Read a source and write down what it says, the same way every time. There are four kinds of record:

![A SOURCE (a paper, dataset, trial registration or retraction notice) holds FINDINGS and CONCLUSIONS. A FINDING is what was measured, on whom, how big, how precise, plus the exact words it came from. A CONCLUSION is what the authors say it means, and about who. Every arrow is a LINK record: a finding supports a conclusion; a conclusion assumes another paper's conclusion; a finding from a replication contradicts a finding; a source mentions another source, which is what most citations are.](docs/figures/record-kinds.svg)

A real finding from the repo, trimmed:

```yaml
- id: lurquin2016.f1
  estimand:
    outcome:
      as_written: "OSPAN: proportion of words recalled in correct serial order"
      concept: working-memory-span
  groups:
    depletion: {n: 100, mean: ".39", sd: ".14"}
    control:   {n: 100, mean: ".36", sd: ".13"}
  test: {kind: t, statistic: "1.46", df: [198], p: ".146"}
  estimate: {measure: cohens_d, value: "0.22"}
  design: {kind: randomised_experiment, preregistered: true}
  receipt:
    quote: {exact: "t(198) = 1.46, p = .146, d = 0.22"}
```

The receipt is the exact quote, checked word for word against the published paper, and the numbers are checked against each other. This one gets flagged: t = 1.46 with 100 people in each group gives d = 0.21, not 0.22. (d is the size of a difference in units of how much people vary; 0.2 is small, 0.5 medium.) It changes nothing, but it's exactly the kind of thing nobody checks by hand, and a machine checks every time.

That part needs nobody's judgement: the words are in the paper and the numbers agree. The rest of a record, like what kind of study it was, is judgement, and it's recorded as such.

### 2. Links, and which findings measure the same thing

A record on its own is just a tidier paper. The value is in the links between records: which finding supports which conclusion, which conclusion assumes another paper's, which findings contradict each other. When several findings measure the same thing, they can also be pooled, the way a meta-analysis (a study of studies) does it.

This is where it gets hard, because it comes down to words. Deciding that "willpower" in one paper and "ego strength" in another are the same thing is where the whole idea could quietly go wrong. So each record keeps the paper's own wording (`as_written`) next to the shared concept it's mapped to (`concept`), and every mapping carries its reason.

I came to this from a tool I've been building that looks for links between public datasets. Two datasets would often measure exactly the same thing and call it something completely different: one labels places by county name, the other by a five-digit FIPS code, and nothing says they're the same places. Papers have the same problem, with more riding on it.

### 3. A reading: how much to trust each one

The third layer turns the records into a score between 0 and 1. It's the part I'd most expect others to do differently, so it's kept apart: the rules are one published file, and anyone can run their own over the same records, the way different analysts read the same company accounts.

Each finding starts from how it was done. A randomised experiment starts at 0.80. An observational study trying to show a cause starts at 0.60, and one that only counts something starts at 0.80, because observing is the right way to count. Then 0.10 comes off for fewer than 100 people, and another 0.10 for not being preregistered. So Paper A, with 72 students and no preregistration, starts at 0.60. [RULES.md](RULES.md) has the rest. A conclusion rests on chains of evidence, and scores combine along them by two rules:

![Two rules. A chain is only as strong as its weakest link: links scored 0.90, 0.12 and 0.80 give 0.12. Two separate chains are harder to break than one: chain A at 0.12 breaks with 1 − 0.12 = 0.88, chain B at 0.50 with 1 − 0.50 = 0.50, both with 0.88 × 0.50 = 0.44, so at least one holds: 1 − 0.44 = 0.56.](docs/figures/scoring-rules.svg)

Separate chains can lift a conclusion at most 0.10 above its strongest one, so a pile of weak evidence never adds up to strong evidence. And a failed replication lowers whatever it contradicts, and everything built on it is worked out again. On a small, made-up web of conclusions, where each arrow points to a conclusion built on the one before:

![A big preregistered replication, scored 0.80, contradicts "self-control is a limited resource", which drops from 0.60 to 0.12. Built on it, "restraint cuts later effort" drops from 0.60 to 0.12, and on that, "schedule hard decisions early" drops from 0.60 to 0.12. Also built on it, "glucose restores self-control" drops from 0.60 to 0.12, and on that, "fatigue lowers diligence", which is also built on separate field data scored 0.50, drops only from 0.70 to 0.56.](docs/figures/replication-cascade.svg)

Those are the numbers the code prints. The scheduling advice is two steps from the replication and never mentions it, but it drops just as far. "Fatigue lowers diligence" drops less, because one of its two chains never depended on the theory: it's the two-chain sum from above, 0.12 and 0.50 giving 0.56.

The scoring is simple on purpose. It never asks whether a claim sounds plausible, only what the recorded evidence adds up to, and every reason is shown. The numbers are mine, set by hand, so I tested how much they matter: under 1,000 variations of the rules, with every step moved by up to half, the order of the conclusions barely changed. They're scores, not probabilities, and the point of the test below is to replace my values with ones fitted to what actually replicated.

## What happened on eight real papers

I took eight papers on ego depletion and worked them through end to end.

All 165 quotes were found word for word, and 118 number checks passed. Six didn't. Four are small. The other two are bars in one chart that sit almost exactly a point above the paper's own table and its statistics, so the chart is wrong, and I found no correction for it.

The links did something a citation can't. Vadillo et al. (2018) set a null result from 20 labs against one review's estimate. When their paper goes in, confidence in that estimate drops from 0.70 to 0.21, without anyone touching the review's record, because the link between them is written down.

Then the tool got something plainly wrong. The largest study in the corpus, preregistered and run in 36 labs, changed nothing at all. It doesn't say it supports or contradicts any of the other papers, and the older ones can't cite it, so its evidence had no path to flow along. The fix was to stop relying on stated links alone: the findings that answer the same question are pooled, and the pool counts for or against every conclusion that claims to answer it. Here the nine findings on whether using self-control lowers later performance pool to d = 0.01, between −0.10 and 0.12: no effect. Now, when the 36-lab study goes in, a review's claim that the effect is real drops from 0.49 to 0.35.

But that fix only works because someone decided, by hand, which findings answer the same question. That's the county and FIPS problem again. Most contradictions will never be stated as citations. They have to be found by noticing that two findings measured the same thing, which means knowing when two different descriptions mean the same measure. Psychologists call getting this wrong the jingle-jangle problem. It's the core of the whole thing, and it's where I'd most like help.

## How I'll know if I'm wrong

The idea makes three claims, and each can be tested against something already known. [docs/data.md](docs/data.md) lists the data each one needs.

**Low scores should pick out findings that later fail.** FReD is a database that pairs psychology findings with attempts to replicate them. The test takes findings from it at random, records each one only from what was published before its replication, and fixes the rules before anyone looks at how the replications went. To pass, the rules have to rank the findings that held above the ones that failed, better than chance and better than ranking them by sample size alone or by p-value alone. The first run is a pilot on 63 findings whose scores come down mostly to sample size, so that's a high bar. It's also the first time the rules meet findings they weren't shaped around: I tuned them on cases whose outcomes I knew. [The plan](validation/PLAN.md) is written down before any result. When the rules are fixed, a fingerprint of them goes on the Open Science Framework, where its date can't be changed, and the result goes here whichever way it comes out.

**A failure should matter in proportion to what it was holding up.** Medicine is the cleanest place to test this, because a meta-analysis names every trial it rests on. When one study re-ran 3,902 meta-analyses without their retracted trials, about one in five changed direction or crossed the line for statistical significance, and the ones resting on fewer trials changed most (Xu et al., 2025). The question is whether the records alone can pick out which fifth.

**The luck in a set of findings should be measurable.** Not for one paper, but for a group, and checked where the real number of attempts is known, like the antidepressant trials. A first pass on the 150 findings drawn for the replication test puts it at about three attempts behind each significant result, anywhere from 1.5 to 6 (z-curve; Bartoš and Schimmack, 2022). That range is wide and the findings span many topics, so it shows the estimate can be made, not what it is.

## What could go wrong

[docs/objections.md](docs/objections.md) has the objections I've heard and my answers. These are the ones I take most seriously.

Joining everything up makes it easy to find things that aren't there. My dataset tool once found that natural disasters seemed to reduce mental illness. They don't: the figure was mental illness as a _share_ of all ill health, and disasters push the total up. Any discovery here has to pass what any data-mined result should: found on one half of the data, confirmed on the other, and absent from shuffled data, where there's nothing real to find.

AI will misread papers, and the model doing the reading may already know how the replications turned out. That's why every record quotes its source and the statistics are recomputed, and why the rules lean on things like design and sample size that leave little room for hindsight. The next step is a person checking a random sample, with the error rate published.

Fewer than half the papers the test needs have a free, legal copy: 57 of 123. The repo never holds a paper, only numbers, short quotes and a fingerprint of the file, so anyone with their own copy can check a record. But a library built from what's free to read will be lopsided, so every question should say how much of its literature is in.

Some things are left out on purpose. The scores are for claims, never people. Funding is recorded but not counted until a test says how much it should. And "should" claims, like the scheduling advice, are scored only on the evidence under them, because the "should" part is about values.

## What already exists

Quite a lot, and I've borrowed wherever I could. statcheck recomputes p-values from published statistics, scite sorts citations into ones that support or contrast, DARPA's SCORE programme scored thousands of social science claims and checked them against replications, and GRADE rates medical evidence by hand. The closest is the Cooperation Databank, which did by hand for one field what this tries to do for any: 2,636 studies and 13,959 effects in a form a machine can analyse (Spadaro et al., 2022).

What's missing is putting it all together: findings with their real dependencies, confidence that comes from the evidence and flows along them, and the whole thing tested against what replications found. Where a standard already exists I've used it ([docs/standards.md](docs/standards.md)), so anyone who disagrees with a choice is arguing with a standard they already know, not with my schema.

## Why I'm putting this out

I keep coming back to the 72 students. Something was shown once, maybe in the 70s, maybe on not that many people, and a surprising amount has been built on it since. I'd like there to be somewhere you can look at it and see how strong it really was, and what depends on it now.

There's an upside too. In 1986 Don Swanson noticed that one set of papers tied fish oil to changes in the blood, and a completely separate set tied those same changes to Raynaud's syndrome. No paper cited both (Swanson, 1986). He joined them by hand, and a trial later backed the link (DiGiacomo et al., 1989). With every finding in one shape, that kind of connection stops depending on one person happening to read both.

I first came at this from the humanities, where evidence is archival and textual and hardest of all to pin down. Numbers are where to find out whether the idea works; I'd like to go back once it does.

The parts I'd most like help with are matching measures across papers, and collecting the data in [docs/data.md](docs/data.md). If you think any of it is wrong, please open an issue.

---

My answers to the objections so far are in [docs/objections.md](docs/objections.md), and every source cited here is in [docs/references.md](docs/references.md). I read most of them only as far as the abstract, which is the habit this essay complains about; the references say which.

What's built, how to run it, the full results and the design choices are in [docs/proof-of-concept.md](docs/proof-of-concept.md). The code is MIT licensed; the records, rules and writing are CC BY 4.0, and quoted passages keep their authors' own licence ([details](docs/proof-of-concept.md#licences)).
