# Checkable science

_The thinking behind the Checkable Findings Exchange (CFX), and a small working version of it. December 2026._

I want every research finding written down in one shape, with an honest account of how far it can be trusted. If a piece of advice rests on a study of 72 students, you should be able to see the 72 students. Nothing like that exists yet, and I think AI needs it before it can be trusted to tell anyone what the research says.

This repo is a small, working start: a record format, a checker, scoring rules, and eight real papers on ego depletion worked through end to end. It's also an argument, so it starts with what I believe and can't prove yet, and I've tried to be straight about where it's weak.

## What I believe

These are beliefs and hunches, not findings.

1. **AI is becoming the way people meet research.** In 2024, about four in five researchers at the Max Planck and Fraunhofer societies were already using AI tools in their work (Chugunova et al., 2026). Fewer use them to find research so far: about a quarter, in one publisher's survey (Springer Nature, 2025). I expect that share only to grow, and whatever the literature gets wrong, models will repeat at scale.
2. **Models mostly judge a finding by how sure the writing sounds.** A model meets research as prose, and prose gets surer every time it's summarised. I can't show this yet, and models are better at this than I expected: GPT-4 predicted the results of 70 survey experiments about as well as human forecasters (Ashokkumar et al., 2026). The test would be simple: give a model the same findings as prose and as records, and see which predicts replication better.
3. **Corrections don't reach models any better than they reach papers.** Asked about 217 retracted or questioned papers, thirty times each, ChatGPT (the small 4o-mini model) never once mentioned the retraction or the problems (Thelwall et al., 2025). That's one model, and the study didn't ask why. My guess is that it isn't carelessness: the correction is a separate document, and nothing joins it to the claim.
4. **AI will soon produce claims faster than anyone can check them by hand.** Writing is cheap now and checking isn't. By late 2024, up to 22% of computer science papers showed signs of text revised by a language model (Liang et al., 2025). Revised text isn't the same as claims made by AI, but it shows how fast the writing side is speeding up. If checking stays manual, it falls further behind every year.
5. **One consistent shape would help find things nobody has connected.** In 1986 Don Swanson noticed that one set of papers tied fish oil to changes in the blood, and a completely separate set tied those same changes to Raynaud's syndrome. No paper cited both (Swanson, 1986). He joined them by hand, and a trial later backed the link (DiGiacomo et al., 1989). A lot of what we know is still stuck in places like that: supplementary tables, data portals with their own column names, papers nobody has opened in twenty years.

So my aim is to structure all of it, and to say how far each piece can be trusted. I say "how far it can be trusted" and not "whether it's true" on purpose. Outside maths, nobody can prove a finding. What can be checked is the evidence under it, and an honest account of that is the closest a model, or a person, can get.

## How a finding gets stronger without new evidence

Science has a shaky foundations problem. A paper builds on other papers, but the only way it says so is a citation, which is a pretty loose way of saying "this is backed up by that". It doesn't say which sentence depends on which result, or how strong that result was in the first place. So a small study gets cited, someone builds a hypothesis on top of it, someone else builds on that, and a few years later quite a lot depends on something nobody has looked at in a while.

Say a small study of 72 students finds that self-control seems to run out the more you use it. Then other papers build on it, and the pattern looks something like this (the papers are made up):

![Three made-up papers, read top to bottom. Paper A says "these results suggest self-control runs out with use", sounds a little sure, and has 72 students underneath. Paper B cites A and says "earlier work shows self-control runs out with use", sounds fairly sure, and has the same 72 underneath. Paper C cites B and says "because willpower runs out, schedule hard decisions early in the day", sounds completely sure, and still has the same 72 underneath, drawn faintly. The words suggest, shows and because are highlighted.](docs/figures/paper-chain.svg)

I don't think anyone does anything wrong here. Each author summarises the one before slightly more confidently, which is just what people do, but the evidence underneath never changes, and by Paper C you can't see the 72 students any more.

That chain is made up, but the pattern isn't. When researchers checked citations in medical journals against the papers being cited, about a quarter got the source wrong in some way, and one in eight weren't supported by it at all (Jergas and Baethge, 2015). Press releases push it further: a third of university press releases made stronger causal claims than the paper behind them, and the news coverage followed the press release, not the paper (Sumner et al., 2014). It isn't all one way: a study of how news stories report findings found that journalists tend to tone certainty down (Pei and Jurgens, 2021).

It doesn't work the other way round either. When a finding fails, the papers built on it mostly don't notice. Of more than 13,000 passages that cite a paper after it was retracted, about one in twenty mention the retraction (Hsiao and Schneider, 2021). In three big replication projects, the findings that failed had been cited more than the ones that held up (Serra-Garcia and Gneezy, 2021). There is some movement: across 228 papers, a failed replication went with a 14% fall in citations to the original over fourteen years, which its authors read as science correcting itself (Clark, Connor and Isch, 2023). I'd call that slow.

The made-up example is loosely based on a real one. Ego depletion is the idea that self-control gets used up the more you use it. A 2010 review pooled 198 published tests and found a medium-to-large effect (Hagger et al., 2010). In 2016 a preregistered replication (one whose method and analysis were made public before any data came in) across 23 labs and 2,141 people found almost nothing (Hagger et al., 2016). To be fair, that one's famous, so most people in the field (and most AI models) know about it. I'm more interested in all the smaller findings that never got a big replication, or got one that the papers built on them never noticed.

There's a second problem underneath that one: some findings were lucky to begin with. If a hundred teams test an idea that isn't true, a few will get a result by chance, and those are the ones that get published. You only get to see the rest where every study that was run is on record. Of 74 antidepressant trials registered with the US regulator, the published papers made 94% look positive. The regulator's own reviews put it at 51% (Turner et al., 2008). And 96% of ordinary psychology papers say their main hypothesis was supported, against 44% of Registered Reports, where the journal agrees to publish before the results are in (Scheel et al., 2021).

So a finding can be weaker than it looks in three ways that a citation doesn't show. It may have been lucky in the first place. It sounded surer every time it was repeated. And when it failed, nothing built on it found out.

## This already works elsewhere

None of this is new outside science. Fields that depend on long chains of trust have each built a piece of it:

| Field | What they built | The piece it matches here |
| --- | --- | --- |
| Mathematics | Lean and Mathlib: each theorem names exactly what it uses, and a program checks every step | Blocks you can build on without checking them again |
| Software | Dependency lists and security advisories: when a flaw turns up in one library, every project that uses it is told | A failure reaches everything built on it |
| Law | Citators: since 1873 a lawyer has been able to look up whether a case has since been overruled | "Is this still good?" answered right where the claim is |
| Company accounts | Every figure traces to a source document, and US filings tag each number with a shared concept | The paper's own words next to a shared concept |
| Medicine | GRADE: published reasons for trusting a body of evidence more or less | Confidence that comes with its reasons |

Science has bits of these, but not the join. It's also harder here. A proof is either checked or it isn't, but a finding is only ever more or less supported. It was measured on someone, somewhere, at some point. And most citations are background, so the real dependencies have to be dug out.

## The idea

What I'd like is for every finding to be written down in the same shape: what was measured, on whom, how precisely, the exact words it came from, and what's been built on it. Then how much to trust something could come from the evidence instead of from how sure the writing sounds, and when something near the bottom fails, everything above it would drop too.

It comes in three layers, and I'm surer of each one than of the one after it.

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

The paper's own wording sits next to a shared concept (`as_written` next to `concept`), so two papers that describe the same measure differently can still be lined up. That's actually where this started. I've been building a tool that looks for links between public datasets, and two datasets would often be about exactly the same thing and call it something completely different. One labels places by county name, the other by a five-digit FIPS code, and nothing says they're the same places.

The quote is checked word for word against the published text, and the numbers are checked against each other. This one actually gets flagged: t = 1.46 with 100 people in each group gives d = 0.21, not 0.22 (d is the size of a difference in units of how much people vary; 0.2 is small, 0.5 medium). It's probably just calculated a slightly different way and changes nothing, but it's the kind of thing nobody checks by hand.

This layer is the nearest thing here to a proof checker. It can't say a finding is right. It can say that the words are in the paper and the numbers agree with each other, without anyone's judgement. The rest of a record is judgement, though: what kind of study it was, whether it was preregistered, whether it asks what causes something or just how often it happens, and which shared concept a measure maps to. Those fields carry no quote of their own yet, and nobody but the model that filled them in has checked them.

### 2. Links, and which findings measure the same thing

A record on its own is just a tidier paper. The value is in the joins: which finding supports which conclusion, which conclusion assumes another paper's, and which findings contradict each other. When several findings measure the same thing, they can also be pooled, the way a meta-analysis (a study of studies) does it, with the more precise ones counting for more.

The hardest part is the words. Deciding that "willpower" in one paper and "ego strength" in another are the same thing is where this could quietly go wrong. Sometimes the mapping is exactly what people are arguing about: a lot of the ego depletion debate comes down to whether ignoring words that pop up during a video really uses self-control. So every mapping carries its own confidence and the reason for it, and the contested ones are marked as contested.

### 3. A reading: how much to trust each one

The third layer turns the records into a score between 0 and 1. It's the part I'd most expect someone else to do differently, so it's kept apart: the rules are one published file, the records don't depend on them, and anyone can write their own rules and run them on the same records, the way different analysts read the same company accounts.

Each finding starts with a score based on how it was done and what it's trying to show. A randomised experiment starts at 0.80, and so does an observational study that only counts something. An observational study that's trying to show a cause starts at 0.60. Then 0.10 comes off for fewer than 100 people, and another 0.10 for not being preregistered ([RULES.md](RULES.md) has the rest). So a small experiment like Paper A, with 72 students and no preregistration, starts at 0.60. Then there are two rules for how scores combine:

![Two rules. A chain is only as strong as its weakest link: links scored 0.90, 0.12 and 0.80 give 0.12. Two separate chains are harder to break than one: with chain A at 0.12 and chain B at 0.50, both fail with 0.88 × 0.50 = 0.44, so at least one holds with 1 − 0.44 = 0.56.](docs/figures/scoring-rules.svg)

Separate chains only add up so far, though. Together they can lift a conclusion at most 0.10 above its strongest chain, so a pile of weak evidence never adds up to strong evidence.

And a failed replication lowers whatever it contradicts. A large preregistered replication takes a 0.60 finding down to 0.12, and everything built on it is worked out again. On a small, made-up web of conclusions, where each arrow points to a conclusion built on the one before:

![A big preregistered replication contradicts "self-control is a limited resource", which drops from 0.60 to 0.12. Built on it, "restraint cuts later effort" drops from 0.60 to 0.12, and on that, "schedule hard decisions early" drops from 0.60 to 0.12. Also built on it, "glucose restores self-control" drops from 0.60 to 0.12, and on that, "fatigue lowers diligence", which is also built on separate field data, drops only from 0.70 to 0.56.](docs/figures/replication-cascade.svg)

Those are the numbers the code prints for this example. The advice about scheduling decisions is two steps away from the replication and never mentions it, but it drops just as far. The fatigue one drops less, because one of its two chains never depended on the theory. (It starts at 0.70, not higher, because of that limit on adding chains up.)

The scoring is deliberately simple. It never asks whether a claim sounds plausible, only what the recorded evidence adds up to. That might be wrong, because surprising results do replicate less often, but I'd rather test whether plausibility should count than build it in from the start.

A few things about this layer I'd rather say myself:

- **The numbers are hand-set.** I checked how much that matters by re-scoring the eight papers under 1,000 other versions of the rules, with every step moved by up to half. The order of the conclusions barely changed (`scripts/sensitivity_sweep.py`). That shows the numbers are stable, not that they're right, and it keeps the shape of the rules fixed. Changing the shape did more: the fixes in the next point reordered 16 of the 156 pairs of conclusions. So how the rules are built probably matters more than the exact values, though that rests on one comparison.
- **The arithmetic is old.** It's close to how MYCIN, a 1970s medical expert system, combined evidence (Shortliffe and Buchanan, 1975), and that was dropped because it assumed separate pieces of evidence really were separate. Here, chains that share studies count once and separate chains add at most 0.10, which limits the damage without fixing it. Where findings measure the same thing, they're pooled by precision instead, which needs fewer hand-set numbers: only the steps for how far to trust the pool.
- **Contradictions are crude.** A replication that fails multiplies the original by one minus its own score, which treats how well the replication was run as the chance the original is wrong. It doesn't ask whether the two results actually disagree, which is a separate test. And it only works one way: a replication that held moves nothing, and separate support adds at most 0.10.
- **They're scores, not probabilities.** The two rules above talk about chains failing and holding because the arithmetic comes from probability, but nothing has checked that a 0.6 comes true six times in ten. The test below asks the simpler question first: do higher scores go with findings that hold up? After that, the values should be fitted to real outcomes, not chosen by me.

### This page, by its own rules

This essay leans on other people's work, so it gets the same treatment. Every claim here that comes from somewhere else is listed in [essay/claims.yaml](essay/claims.yaml), with how far I read each source, and `scripts/essay_audit.py` runs the rules over them.

It doesn't come out especially well. Fourteen claims use another source as evidence, and twelve of those rest on that one source alone, including every belief at the top and the claim that failed findings get cited more. The trial behind the fifth belief I haven't read at all. Only two claims have two separate lines under them: that citations and press releases say more than their sources, and that lucky results get published. Where a study points the other way, on news coverage and on whether science corrects itself, it's named next to the claim. Most of the sources score 0.70, about what one decent study gets. And I read twelve of the eighteen only as far as the abstract, and three only on the organisation's own page, which is exactly the habit this essay complains about. Turning each one into a full record, checked against the paper, is the next thing to fix.

Running it changed the rules once, which is the kind of change to be suspicious of: they were marking down observational studies even where observing is the right design, like counting how often citations get things wrong. That fix is written down in [RULES.md](RULES.md).

## What's here so far

I first thought of this for the humanities, but that's where evidence is hardest to pin down, because it's archival and textual, not numbers. So I've started with quantitative findings, where it's possible to check whether the idea works at all, and I'd like to come back to the humanities once it does.

The eight papers here are all about ego depletion.

- All 165 quotes were found word for word in the published papers, and 118 number checks passed. Six didn't. Four are small and change nothing. The other two are bars in one chart that sit almost exactly a point above the paper's own table, so the chart is probably wrong.
- They ask two questions, and the findings pool to two answers. The five that measure persistence, whether people give up sooner on the next task, give d = 0.09, somewhere between −0.05 and 0.23. The nine that answer the broader question, whether people do worse on any later task that needs self-control, give d = 0.01, between −0.10 and 0.12, and that's the pool that counts towards the conclusions' scores. Either way it's no effect or a small one. I picked these eight papers myself, so this is a demo of the pooling, not a verdict on ego depletion.
- One reanalysis shows the links doing something a citation can't. Vadillo et al. (2018) set a null result from 20 labs against one review's estimate. When their paper goes in, confidence in that estimate drops from 0.70 to 0.21, without anyone touching the review's record. It drops because the link between them is written down.

And one thing was plainly wrong. Evidence only flowed along links somebody wrote down, so the largest study in the corpus, preregistered and run in 36 labs, didn't change a single conclusion: it doesn't say it supports or contradicts any of the other papers, and the older ones obviously can't cite it. The fix was to pool the findings that answer the same question and let the pool count for or against every conclusion that says it answers that question. Now, when the 36-lab study goes in, a review's claim that the effect is real drops from 0.49 to 0.35. But that only works because someone declared, by hand, which findings answer the same question.

That's the county and FIPS problem again. Most contradictions will never be stated as citations. They have to be found by noticing that two findings measured the same thing, which means knowing when two different descriptions mean the same measure (psychologists call getting this wrong the jingle-jangle problem). I think that's probably the core of the whole thing, and it's the part I'd most like help with.

## How I'll know if it's working

The idea makes three claims, and each can be checked against something that's already known. [docs/data.md](docs/data.md) lists the data each one needs.

**Low scores should pick out findings that later fail.** FReD is a database that pairs psychology findings with attempts to replicate them. The test takes findings from it at random, records each one only from what was published before its replication, and fixes the rules before anyone looks at how the replications went. To pass, the rules have to rank the findings that held above the ones that failed better than chance, and better than ranking them by sample size alone or by p-value alone.

The first run is a pilot, because only 63 findings could be read in full so far, and it's a narrow one. It only tests starting scores: none of these findings is linked to another, so nothing in it tests a failure travelling downstream. And on these findings the starting scores come down mostly to sample size, so the rules may well not beat sample size alone. Simple models using sample size and effect size already call about 70% of replications correctly (Altmejd et al., 2019), and that's the bar once the rules are fitted to real outcomes. [The plan](validation/PLAN.md) is written down before any result, and the result goes here whichever way it comes out.

The freeze that fixes the rules is a file in this repo, which I control, and the replication database is already on my disk (the code reads only the original studies' columns from it). So when I freeze the rules I'll post the freeze's fingerprint on OSF, where its date can't be changed afterwards.

**A failure should matter in proportion to how much it was holding up.** Medicine is the cleanest place to test this, because a meta-analysis names every trial it rests on. When one study re-ran 3,902 meta-analyses without the retracted trials in them, about one in five changed direction or crossed the line for statistical significance, and the ones resting on fewer trials changed most (Xu et al., 2025). The question is whether the records alone can pick out which fifth.

**It should be possible to estimate how much luck is in a set of findings.** Not for one paper, but for a group. It can be checked where the real number of attempts is known, like the antidepressant trials and Registered Reports above. A first look at the 150 published findings drawn for the replication test: 33% have a p-value just under .05, the usual line for calling a result significant (between .01 and .05). That's more than the 26% you'd expect if every study had an 80% chance of finding a real effect, but fewer than the 46% at a 50% chance, so on its own it doesn't point to much luck. A method that works back from published results to how many attempts were probably run (z-curve; Bartoš and Schimmack, 2022) puts it at about three attempts behind each significant result, though anywhere from 1.5 to 6. The two don't agree, and the findings come from many topics, so this shows the estimate can be made, not what it is (`scripts/survivorship_check.py`).

## How it could go wrong

The full list of objections, with what would settle each one, is in [docs/objections.md](docs/objections.md). These are the ones I think matter most.

Joining everything up also makes it very easy to find things that aren't there. The dataset tool once found that natural disasters seemed to reduce mental illness. They don't: the figure was mental illness as a _share_ of all ill health and early death, and disasters push that total up. A lot of consistent records would make that kind of mistake easier to make, so any discovery has to be checked the way any data-mined result should be: found on one half of the data, confirmed on the other half, and shown not to turn up in shuffled data, where there's nothing real to find.

AI will misread papers sometimes. That's why every record quotes the words it came from and why the statistics get recomputed. The next step is a person checking a random sample, with the error rate published. The model doing the reading has probably also read how the replications turned out. The rules lean on things that leave it little room, like design and sample size, and the plan scores findings replicated after the model's training cut-off separately, but every replication in this sample came before it, so that check will be empty.

It would be very easy to fit the rules to the famous failures, since I already know how they turned out, and so does the model doing the reading. To an extent I already have. The rules were changed wherever they gave answers that looked plainly wrong on the ego depletion papers and four other topics, and on minimum wages "plainly wrong" partly meant the reverse of how that argument ended ([RULES.md](RULES.md)). So the FReD pilot is the first test on findings the rules weren't shaped around, and rules fitted later get fitted on one set of findings and tested on another that's put aside first.

And a model can already read the papers, so why structure them? It can, but it starts from the prose every time. Reading isn't checking, and it doesn't add up: nothing a model works out about one paper is there for the next reader, or the next model.

Some things are left out on purpose. The scores are for claims, never for people. Funding is recorded but not counted until the test can say how much it should. And "should" claims, like the scheduling advice above, are scored only on the evidence under them, because the "should" part is about values.

## What already exists

Quite a lot, and I've borrowed wherever I could. statcheck recomputes p-values from published statistics, scite sorts citations into ones that support or contrast, DARPA's SCORE programme scored thousands of social science claims and checked them against replications, and GRADE rates medical evidence by hand. The closest is the Cooperation Databank, which did by hand for one field what this tries to do for any: 2,636 studies and 13,959 effects in a form a machine can analyse (Spadaro et al., 2022).

As far as I can tell, what's missing is the join: findings with their real dependencies, confidence that comes from the evidence and flows along those dependencies, and the whole thing tested against what replications later found. Where a standard already exists I've used it ([docs/standards.md](docs/standards.md)), so that if someone disagrees with a choice, they're arguing with a standard they already know, not with my schema.

## What I can't engineer away

So far I've found a free, legal copy of fewer than half the papers the replication test needs: 57 of 123. The repo never holds a paper, only numbers, short quotes and a fingerprint of the file, so anyone with their own copy can check a record against it. But a library built only from what's free to read will be lopsided, and I don't have an answer to that beyond saying, for each question, how much of its literature is in.

## Why I'm putting this out

I suppose I keep coming back to the 72 students. Something was shown once, maybe in the 70s, maybe on not that many people, and a surprising amount has been built on it since. I'd like there to be somewhere you can look at it and see how strong it really was, and what depends on it now.

The parts I'd most like help with are matching measures across papers, and collecting the data in [docs/data.md](docs/data.md).

If you think any of it is wrong, please open an issue.

---

Answers to the objections I've heard so far are in [docs/objections.md](docs/objections.md), the data still needed is in [docs/data.md](docs/data.md), and every source cited here is in [docs/references.md](docs/references.md).

What's built, how to run it, the full results and every design choice are in [docs/proof-of-concept.md](docs/proof-of-concept.md). The code is MIT licensed; the records, rules and writing are CC BY 4.0, and quoted passages keep their authors' own licence ([details](docs/proof-of-concept.md#licences)).
