# Checkable Findings

_Why every research finding should carry its evidence with it, and a small working version of the idea. December 2026._

You've probably heard this one: make your hardest decisions early in the day, because willpower runs out as you use it. It sounds like settled science, but advice like that can rest on surprisingly little. Here's how that happens.

Say a small study of 72 students finds that self-control seems to run out the more you use it. Other papers build on it, and the pattern looks something like this (the papers are made up):

![Three made-up papers, read top to bottom. Paper A says "these results suggest self-control runs out with use", sounds a little sure, and has 72 students underneath. Paper B cites A and says "earlier work shows self-control runs out with use", sounds fairly sure, and has the same 72 underneath. Paper C cites B and says "because willpower runs out, schedule hard decisions early in the day", sounds completely sure, and still has the same 72 underneath, drawn faintly. The words suggest, shows and because are highlighted.](docs/figures/paper-chain.svg)

Nobody does anything wrong here. Each author summarises the one before a little more confidently, which is just what people do. But the evidence underneath never changes, and by Paper C you can't see the 72 students any more.

I want every research finding written down in a way that keeps the 72 students in view: what was measured, on whom, how precisely, and what has been built on it since. This repo is my first go at that, a proof of concept. It has a format for writing findings down, a program that checks them, rules for scoring them, and eight real papers worked through from start to finish.

## A citation is a loose promise

I made those three papers up, but people have measured the real thing. When researchers checked citations in medical journals against the papers being cited, about a quarter got the source wrong in some way, and one in eight weren't supported by it at all (Jergas and Baethge, 2015). A third of university press releases made stronger causal claims than the paper behind them, and when a press release overstated, the news was far more likely to as well (Sumner et al., 2014). Journalists, on the whole, actually tone certainty down (Pei and Jurgens, 2021). But nothing in a citation records how strong the original was, so when someone does inflate it, nothing catches it.

A citation says "this is backed up by that", and that's all it says. It won't tell you which sentence leans on which result, or how strong that result was to begin with.

And when a finding fails, the papers built on it mostly don't find out. Of more than 13,000 passages citing a paper after it was retracted, about one in twenty mention the retraction (Hsiao and Schneider, 2021). In three big replication projects, the findings that failed had been cited more than the ones that held up (Serra-Garcia and Gneezy, 2021). Across 228 papers, a failed replication went with a 14% fall in citations to the original over fourteen years, which its authors read as science correcting itself (Clark, Connor and Isch, 2023). I'd call that slow.

The 72 students are loosely based on a real case. Ego depletion, the idea that self-control gets used up, was one of psychology's best-known findings. A 2010 review pooled 198 published tests and found a medium-to-large effect (Hagger et al., 2010). In 2016 a preregistered replication (one whose method and analysis were made public before any data came in) ran across 23 labs and 2,141 people and found almost nothing (Hagger et al., 2016). That result is famous, and most people in the field know about it. What I keep thinking about is the thousands of smaller findings that never got a replication at all, or got one that nothing built on them ever noticed.

Some findings were also just lucky. If a hundred teams test an idea that isn't true, a few will get a result by chance, and those are the ones that get published. You can only see this where every study that was run is on record. Of 74 antidepressant trials registered with the US regulator, the published papers made 94% look positive, while the regulator's own reviews put it at 51% (Turner et al., 2008). And 96% of ordinary psychology papers report support for their main hypothesis, against 44% of Registered Reports, where the journal agrees to publish before the results are in, so a dull result gets printed too (Scheel et al., 2021).

From the citing sentence alone, a finding that was lucky, or that has since failed, looks exactly like a solid one.

## Why now

For a long time this was a problem for specialists, the people who read the papers themselves. Now the first reader of a paper is usually a model. Researchers use one to find and summarise the literature and to draft the next paper, and the rest of us ask one what the science says.

Models read well now, and they'll keep getting better, but they can only read what's there. A model meets research as prose, and prose carries the confidence of whoever wrote it last. Unless someone wrote the 72 students down next to the claim, the model never sees them. Corrections are worse off still: a retraction is a separate document, nothing links it to the papers that built on the retracted one, and their sentences go on reading exactly as they did before. However good the reader, it can't follow a connection nobody wrote down.

There's also about to be a great deal more prose. Writing has become cheap and checking hasn't, so if checking stays a manual job it will fall further behind every year.

It doesn't have to stay manual, because the same models make the fix affordable. Until recently, writing papers down in this much detail meant experts doing it by hand, so it only ever happened one field at a time. Now a model can read a paper and write it up this way, accurately, in minutes.

So the connection nobody wrote down is what I want to fix. Anyone reading a claim, person or model, should be able to see what it rests on and how strong that was, without having to go on how sure the writing sounds.

## Other fields got here first

Plenty of fields depend on work that nobody has time to recheck, and several have built part of what's missing here.

Mathematicians working in Lean, with its shared library Mathlib, write proofs in which each theorem names exactly what it uses and a program checks every step, so a result can be built on without anyone checking it again. Software has dependency lists and security advisories: when a flaw turns up in one library, every project that uses it is told. Lawyers have had citators since 1873, so before relying on a case they can look up whether it has since been overruled. In company accounts every figure traces back to a source document, and US filings tag each number with a shared concept, so a number in one filing can be matched with the same kind of number in another. And medicine has GRADE, a published way of rating how far to trust a body of evidence, with the reasons written down.

Science has bits of all of these, but nothing that connects a finding to everything built on it. And science has a problem the others mostly don't. A proof is either checked or it isn't, but a finding is only ever more or less supported, because it was measured on one particular group of people and the next group might be different. So a finding can't just be marked right or wrong. It needs a degree of trust, and that's what the scores further down are.

## The idea

Write every finding down in the same shape: what was measured, on whom, how precisely, the exact words it came from, and what has been built on it since. Once findings are written like that, how far to trust one can be worked out from its evidence, and when a finding fails, everything built on it can be marked down too.

There are three layers to it.

### 1. Records, with receipts

The first layer is careful note-taking: read a source and write down what it says, the same way every time. There are four kinds of record:

![A SOURCE (a paper, dataset, trial registration or retraction notice) holds FINDINGS and CONCLUSIONS. A FINDING is what was measured, on whom, how big, how precise, plus the exact words it came from. A CONCLUSION is what the authors say it means, and about who. Every arrow is a LINK record: a finding supports a conclusion; a conclusion assumes another paper's conclusion; a finding from a replication contradicts a finding; a source mentions another source, which is what most citations are.](docs/figures/record-kinds.svg)

Here's a real finding from the repo, trimmed:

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

The receipt is the exact quote, and the checker looks for it word for word in the published paper. It also checks the numbers against each other, and this one gets flagged: t = 1.46 with 100 people in each group gives d = 0.21, not the 0.22 that's printed. (d is the size of a difference, measured in units of how much people vary; 0.2 counts as small and 0.5 as medium.) A slip that size changes nothing, but nobody checks this sort of thing by hand, and a machine can check it every time.

Checking quotes and arithmetic takes no judgement. Other parts of a record do, such as deciding what kind of study it was, and those are marked as judgement calls.

### 2. Links, and which findings measure the same thing

On its own, a record is just a tidier version of the paper. It gets useful once records are linked: this finding supports that conclusion, this conclusion assumes one from another paper, these two findings contradict each other. When several findings measure the same thing, they can also be pooled, the way a meta-analysis (a study of studies) does.

This is the hard part, and it comes down to words. If I decide that "willpower" in one paper and "ego strength" in another are the same thing and I'm wrong, everything downstream goes wrong with me, and nobody would notice. So each record keeps the paper's own wording (`as_written`) beside the shared concept it's been mapped to (`concept`), and every mapping says why.

I ran into this first with a tool I've been building that looks for links between public datasets. Two datasets would often measure exactly the same thing under completely different names: one labels places by county name, another by a five-digit FIPS code, and nothing tells you they're the same places. Papers have the same problem, and more rides on getting it right.

### 3. A reading: how much to trust each one

The third layer turns the records into a score between 0 and 1. This is the part where I'd most expect people to disagree with me, so it's kept separate. The rules live in one published file, and anyone can write their own and run them over the same records, much as different analysts read the same company accounts and come to different views.

A finding's score starts from how the study was done. A randomised experiment starts at 0.80. An observational study that's trying to show a cause starts at 0.60, but one that's only counting something starts at 0.80, because you don't need an experiment to count things. Then 0.10 comes off for having fewer than 100 people, and another 0.10 for not being preregistered, so Paper A, with its 72 students and no preregistration, starts at 0.60. The rest is in [RULES.md](RULES.md). Conclusions rest on chains of evidence, and scores combine along those chains by two rules:

![Two rules. A chain is only as strong as its weakest link: links scored 0.90, 0.12 and 0.80 give 0.12. Two separate chains are harder to break than one: chain A at 0.12 breaks with 1 − 0.12 = 0.88, chain B at 0.50 with 1 − 0.50 = 0.50, both with 0.88 × 0.50 = 0.44, so at least one holds: 1 − 0.44 = 0.56.](docs/figures/scoring-rules.svg)

There's a cap: separate chains can lift a conclusion at most 0.10 above its strongest one, so a heap of weak evidence can never add up to strong evidence. When a replication fails, it pulls down whatever it contradicts, and everything built on that is worked out again. Here's a small, made-up web of conclusions, where each arrow points to a conclusion built on the one before:

![A big preregistered replication, scored 0.80, contradicts "self-control is a limited resource", which drops from 0.60 to 0.12. Built on it, "restraint cuts later effort" drops from 0.60 to 0.12, and on that, "schedule hard decisions early" drops from 0.60 to 0.12. Also built on it, "glucose restores self-control" drops from 0.60 to 0.12, and on that, "fatigue lowers diligence", which is also built on separate field data scored 0.50, drops only from 0.70 to 0.56.](docs/figures/replication-cascade.svg)

Those are the numbers the code actually prints. The scheduling advice sits two steps away from the replication and never mentions it, yet it falls just as far. "Fatigue lowers diligence" falls less, because one of its two chains never depended on the theory. It's the same sum as the two-chain example above, where 0.12 and 0.50 give 0.56.

I've kept the scoring simple on purpose. It never asks whether a claim sounds right. It only adds up the evidence on record, and it shows its working for every number. The numbers in the rules are my own guesses, so I checked whether the guesses make much difference. I made 1,000 copies of the rules with every number nudged up or down, some by as much as half, and scored the same conclusions with each copy. The ranking barely moved: whichever copy I used, the same conclusions came out near the top and the same ones near the bottom. What my guesses can't tell you is how likely a claim is to be true. A score of 0.80 doesn't mean an 80% chance. For that, the numbers have to be fitted to what actually replicated, and the test further down is the first step towards it.

## What happened on eight real papers

Then I tried it on eight real papers about ego depletion, working each one through from start to finish.

All 165 quotes were found word for word, and 118 of the number checks passed. Of the six that failed, four are small slips. The other two are bars in one chart that sit almost exactly a point above the paper's own table and statistics, which means the chart is wrong, and as far as I can find it has never been corrected.

The links did what a citation can't. Vadillo et al. (2018) went back over a 20-lab replication that found no effect, and showed it was big enough to have caught the effect one review reported, even at the low end of that review's estimate. Add their paper, and confidence in the review's estimate drops from 0.70 to 0.21. Nobody had to touch the review's record. The link between the two papers is written down, and the score follows it.

The tool also got something plainly wrong. The largest study in the set, preregistered and run in 36 labs, changed nothing at all. It never says it supports or contradicts any of the other papers, and the older papers can't cite it, so there was no path for its evidence to travel along. I changed that: findings that measure the same thing are now combined into one overall result, and every conclusion on that question is held up against it, whether or not the papers cite each other. The nine findings on whether using self-control lowers later performance pool to d = 0.01 (between −0.10 and 0.12), which is no effect, and now, when the 36-lab study goes in, a review's claim that the effect is real drops from 0.49 to 0.35.

That fix only works because someone, me in this case, decided by hand which findings answer the same question, which is the county-and-FIPS problem again. Most contradictions will never show up as citations. Someone has to notice that two findings measured the same thing under different descriptions; psychologists call getting this wrong the jingle-jangle problem. Everything else depends on getting it right, and it's where I'd most like help.

## How I'll know if I'm wrong

The idea makes three claims I can test against things we already know, and [docs/data.md](docs/data.md) lists the data each one needs.

The first is that low scores should pick out the findings that later fail. FReD is a database that pairs psychology findings with attempts to replicate them. My test draws findings from it at random, records each one using only what was published before its replication, and fixes the rules before anyone looks at how the replications went. To pass, the rules have to rank the findings that held up above the ones that failed, better than chance, and better than ranking them by sample size or p-value alone. In the first run, a pilot on 63 findings, the scores come down mostly to sample size, which makes beating sample size alone hard: the two rankings are nearly the same. It's also the first time the rules meet findings they weren't shaped around, since I tuned them on cases whose outcomes I already knew. [The plan](validation/PLAN.md) is written down before any result. When the rules are fixed, a fingerprint of them goes on the Open Science Framework, where its date can't be changed, and the result goes here whichever way it comes out.

The second is that a failure should count for more the more it was holding up. Medicine is the cleanest place to test this, because a meta-analysis names every trial it rests on. When one study re-ran 3,902 meta-analyses without their retracted trials, about one in five changed direction or crossed the line for statistical significance, and the ones resting on fewer trials changed most (Xu et al., 2025). The question is whether the records alone could have picked out which fifth.

The third is that you can measure how much luck is behind a set of findings, meaning roughly how many studies were run for each significant result that got published. You can't tell that from one paper, but across a set the pattern in their statistics gives it away, and the method can be checked where every attempt is on record, as with the antidepressant trials. A first pass on the 150 findings drawn for the replication test, using a method called z-curve (Bartoš and Schimmack, 2022), comes out at about three studies run for each significant result, somewhere between 1.5 and 6. That's a wide range over a mixed bag of topics, so for now all it shows is that the estimate can be made.

## What could go wrong

I've collected the objections I've heard, with my answers, in [docs/objections.md](docs/objections.md). These are the ones I take most seriously.

Joining everything up makes it easy to find things that aren't there. My dataset tool once told me that natural disasters seemed to reduce mental illness. They don't. The figure was mental illness as a _share_ of all ill health, and disasters push the total up. So anything discovered here has to pass the checks any data-mined result should: it has to be found in one half of the data, hold up in the other half, and disappear when the data is shuffled so there's nothing real left to find.

Even a good model will misread the odd paper, and the model doing the reading may already know how the replications turned out. That's why every record quotes its source and every statistic is recomputed, and why the rules lean on things like design and sample size, which leave little room for hindsight. Next, a person will check a random sample of records, and I'll publish the error rate.

Then there's access. Only 57 of the 123 papers the test needs have a free, legal copy. The repo never holds a paper, just numbers, short quotes and a fingerprint of the file, so anyone with their own copy can check a record against it. But a library built from whatever happens to be free will be lopsided, so every question should say what share of the relevant papers it has actually been able to read.

A few things are left out on purpose. The scores are for claims and never for people. Funding is recorded, but it doesn't count towards a score until a test shows how much it should. And "should" claims, like the scheduling advice, are scored only on the evidence underneath them, because the "should" itself is a question of values.

## What already exists

Quite a lot, and I've borrowed wherever I could. statcheck recomputes p-values from published statistics. scite sorts citations into ones that support a finding and ones that contrast with it. DARPA's SCORE programme scored thousands of social science claims and checked them against replications, and GRADE rates medical evidence by hand. The closest thing to this project is the Cooperation Databank, which did by hand for one field what I'm trying to do for any: 2,636 studies and 13,959 effects, in a form a machine can analyse (Spadaro et al., 2022).

What none of them does is put the pieces together: record what each finding is built on, let a failure lower everything that depends on it, and check the scores against what actually replicated. Wherever a standard already existed I've used it ([docs/standards.md](docs/standards.md)), so many of the choices you might argue with aren't really mine.

## Why I'm putting this out

I keep coming back to the 72 students. So much of what we take as known was shown once, maybe in the 70s, maybe on not that many people, and a surprising amount has been built on it since. I'd like there to be somewhere you can go and see how strong it really was, and what depends on it now.

But I want more than that, and I should say so plainly. I believe everything we've found out, in every field, should be written down in one consistent shape, with its evidence attached and its connections drawn. Right now what we know is spread across millions of papers written as prose, each in its own words, and nobody can hold more than a corner of it. Put it all in one place, in one form, and it becomes something you can reason over as a whole.

That's what AI is missing too. Today's models learned about the world by reading that prose, so they took in its confidence along with its facts, and they can't tell a finding that's been tested a hundred times from one that rests on 72 students. What they have is a very good impression of what's known. Give them the structure underneath, every finding with what it rests on and how strong that is, and they'd have the real thing to reason over.

It's also where I expect new discoveries to come from. In 1986 Don Swanson noticed that one set of papers tied fish oil to changes in the blood, and a completely separate set tied those same changes to Raynaud's syndrome. No paper cited both (Swanson, 1986). He joined them by hand, and a trial later backed the link (DiGiacomo et al., 1989). There must be thousands of links like that sitting between fields right now, each waiting for someone who happens to read both sides. With every finding in one place, a model could read both sides of everything and go looking for them on purpose.

I came at this from the humanities, where evidence lives in archives and texts and is hardest of all to pin down. I started with numbers because that's where you can find out whether the idea works, and if it does, I want to take it back to the humanities, and eventually to everything we know.

Eight papers on ego depletion is a very small start on a very large thing, and it's meant to be. This is a proof of concept. It shows the whole thing can be built and run end to end, but building it properly takes what I don't have: access to the papers behind paywalls, and researchers in every field to check the work. The people best placed to do it are the ones who already read everything, the labs training the models and the publishers and indexes that hold the papers. I'm putting this out to make the case to them. If that's you, take the idea and run with it. Everything here is open, and I'd gladly help build it.

In the meantime, where I'd most like help is in matching measures across papers and in collecting the data listed in [docs/data.md](docs/data.md). And if you think any of this is wrong, please open an issue and tell me.

---

My answers to the objections so far are in [docs/objections.md](docs/objections.md), and every source cited here is in [docs/references.md](docs/references.md). I read most of them only as far as the abstract, which is exactly the habit this essay complains about; the references say which.

What's built, how to run it, the full results and the design choices are in [docs/proof-of-concept.md](docs/proof-of-concept.md). The code is MIT licensed; the records, rules and writing are CC BY 4.0, and quoted passages keep their authors' own licence ([details](docs/proof-of-concept.md#licences)).
