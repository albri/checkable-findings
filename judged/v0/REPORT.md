# Confidence under rules v0 (2026-12-09)

Written by `groundwork confidence`. Don't edit by hand.

## Claims

| Claim | Says | Confidence | Premises read | Flags |
| --- | --- | ---: | ---: | --- |
| lurquin2016.c1 | People told to ignore on-screen words did no worse on a later working memory task than people who watched normally, even allowing for moderators. | 0.80 | 4 of 5 | unread premises |
| lurquin2016.c2 | Ego depletion may not be a reliable effect. | 0.80 | 1 of 5 | scope: intervention, scope: outcome, scope: population, unread premises |
| lurquin2016.c3 | Many people told to ignore the words didn't fully, and many in the comparison group tried to ignore them anyway, which blurs the line between the two conditions. | 0.50 | 4 of 4 |  |
| lurquin2016.c4 | The working memory task (OSPAN) is a fair measure of self-control. | unknown | 0 of 3 | unread premises |

## Results

| Result | What it measured | Base | After contradictions | How the base was set |
| --- | --- | ---: | ---: | --- |
| lurquin2016.r1 | Working memory after ignoring words vs watching normally | 0.80 | 0.80 | randomised experiment 0.80; 200 people, interval 0.56 wide: precise enough; preregistered |
| lurquin2016.r2 | Harder trials (more words to hold) lower working memory scores | 0.80 | 0.80 | randomised experiment 0.80; 200 people: precise enough; preregistered |
| lurquin2016.r3 | Scores fall steadily as trials get harder | 0.80 | 0.80 | randomised experiment 0.80; 200 people: precise enough; preregistered |
| lurquin2016.r4 | Whether the depletion effect depends on trial difficulty | 0.80 | 0.80 | randomised experiment 0.80; 200 people: precise enough; preregistered |
| lurquin2016.r5 | Depletion group did better on 3-word trials only | 0.70 | 0.70 | randomised experiment 0.80; 200 people: precise enough; unclear if preregistered -0.10 |
| lurquin2016.r6 | Whether difficulty's steady effect differs by condition | 0.80 | 0.80 | randomised experiment 0.80; 200 people: precise enough; preregistered |
| lurquin2016.r7 | Scores slightly lower in the second half of the task | 0.80 | 0.80 | randomised experiment 0.80; 200 people: precise enough; preregistered |
| lurquin2016.r8 | Whether the depletion effect differs between task halves | 0.80 | 0.80 | randomised experiment 0.80; 200 people: precise enough; preregistered |
| lurquin2016.r9 | Motivation before the video, by condition | 0.80 | 0.80 | randomised experiment 0.80; 200 people, interval 0.55 wide: precise enough; preregistered |
| lurquin2016.r10 | Effort put into the video, by condition | 0.80 | 0.80 | randomised experiment 0.80; 200 people, interval 0.56 wide: precise enough; preregistered |
| lurquin2016.r11 | Motivation for the memory task, by condition | 0.80 | 0.80 | randomised experiment 0.80; 200 people, interval 0.56 wide: precise enough; preregistered |
| lurquin2016.r12 | Effort put into the memory task, by condition | 0.80 | 0.80 | randomised experiment 0.80; 200 people, interval 0.55 wide: precise enough; preregistered |
| lurquin2016.r13 | No motivation or effort measure changed the depletion effect | 0.80 | 0.80 | randomised experiment 0.80; 200 people: precise enough; preregistered |
| lurquin2016.r14 | Memory for the on-screen words, by condition | 0.80 | 0.80 | randomised experiment 0.80; 200 people, interval 0.62 wide: precise enough; preregistered |
| lurquin2016.r15 | How hard people tried to remember the words, by condition | 0.70 | 0.70 | randomised experiment 0.80; 200 people, interval 0.59 wide: precise enough; unclear if preregistered -0.10 |
| lurquin2016.r16 | How hard people tried to ignore the words, by condition | 0.70 | 0.70 | randomised experiment 0.80; 200 people, interval 0.65 wide: precise enough; unclear if preregistered -0.10 |
| lurquin2016.r17 | Effort to ignore the words didn't change the depletion effect | 0.70 | 0.70 | randomised experiment 0.80; 200 people: precise enough; not preregistered -0.10 |
| lurquin2016.r18 | Effort to remember the words didn't change the depletion effect | 0.70 | 0.70 | randomised experiment 0.80; 200 people: precise enough; not preregistered -0.10 |
| lurquin2016.r19 | Most people told to ignore the words still tried a little to remember them | 0.50 | 0.50 | observational study 0.60; 100 people: precise enough; unclear if preregistered -0.10 |

## Waiting on papers not in the corpus

- lurquin2016.d1: lurquin2016.r1 contradicts Schmeichel (2007), which isn't in the corpus yet.
- lurquin2016.d2: lurquin2016.r1 contradicts Healey et al. (2011), which isn't in the corpus yet.

## Why each claim has its number

```text
lurquin2016.c1: People told to ignore on-screen words did no worse on a later working memory task than people who watched normally, even allowing for moderators.
Confidence 0.80 under rules v0

it rests on (step 1.00, default for assumes and supports):
  supports result lurquin2016.r1 "Working memory after ignoring words vs watching normally": 0.80
    base 0.80: randomised experiment 0.80; 200 people, interval 0.56 wide: precise enough; preregistered
  supports result lurquin2016.r4 "Whether the depletion effect depends on trial difficulty": 0.80
    base 0.80: randomised experiment 0.80; 200 people: precise enough; preregistered
  supports result lurquin2016.r8 "Whether the depletion effect differs between task halves": 0.80
    base 0.80: randomised experiment 0.80; 200 people: precise enough; preregistered
  supports result lurquin2016.r13 "No motivation or effort measure changed the depletion effect": 0.80
    base 0.80: randomised experiment 0.80; 200 people: precise enough; preregistered
  assumes claim lurquin2016.c4 "The working memory task (OSPAN) is a fair measure of self-control.": unknown
    route 'schmeichel2007' (step 1.00, default for supports):
      supports paper schmeichel2007 "Schmeichel (2007)": unknown
        not in the corpus yet, so it can't be counted
    route 'healey2011' (step 1.00, default for supports):
      supports paper healey2011 "Healey et al. (2011)": unknown
        not in the corpus yet, so it can't be counted
    route 'engle2002' (step 1.00, default for supports):
      supports paper engle2002 "Engle (2002)": unknown
        not in the corpus yet, so it can't be counted
  = lowest of step and premises: min(1.00, 0.80, 0.80, 0.80, 0.80) = 0.80

Note: 1 of 5 premises can't be read yet (papers not in the corpus, or claims with nothing under them); the number uses only what can be read.
```

```text
lurquin2016.c2: Ego depletion may not be a reliable effect.
Confidence 0.80 under rules v0

route 'this-study' (step 1.00, default for supports):
  supports claim lurquin2016.c1 "People told to ignore on-screen words did no worse on a later working memory task than people who watched normally, even allowing for moderators.": 0.80
    it rests on (step 1.00, default for assumes and supports):
      supports result lurquin2016.r1 "Working memory after ignoring words vs watching normally": 0.80
        base 0.80: randomised experiment 0.80; 200 people, interval 0.56 wide: precise enough; preregistered
      supports result lurquin2016.r4 "Whether the depletion effect depends on trial difficulty": 0.80
        base 0.80: randomised experiment 0.80; 200 people: precise enough; preregistered
      supports result lurquin2016.r8 "Whether the depletion effect differs between task halves": 0.80
        base 0.80: randomised experiment 0.80; 200 people: precise enough; preregistered
      supports result lurquin2016.r13 "No motivation or effort measure changed the depletion effect": 0.80
        base 0.80: randomised experiment 0.80; 200 people: precise enough; preregistered
      assumes claim lurquin2016.c4 "The working memory task (OSPAN) is a fair measure of self-control.": unknown
        route 'schmeichel2007' (step 1.00, default for supports):
          supports paper schmeichel2007 "Schmeichel (2007)": unknown
            not in the corpus yet, so it can't be counted
        route 'healey2011' (step 1.00, default for supports):
          supports paper healey2011 "Healey et al. (2011)": unknown
            not in the corpus yet, so it can't be counted
        route 'engle2002' (step 1.00, default for supports):
          supports paper engle2002 "Engle (2002)": unknown
            not in the corpus yet, so it can't be counted
      = lowest of step and premises: min(1.00, 0.80, 0.80, 0.80, 0.80) = 0.80
  = lowest of step and premises: min(1.00, 0.80) = 0.80
route 'carter2013' (step 1.00, default for supports):
  supports paper carter2013 "Carter and McCullough (2013)": unknown
    not in the corpus yet, so it can't be counted
route 'xu2014' (step 1.00, default for supports):
  supports paper xu2014 "Xu et al. (2014)": unknown
    not in the corpus yet, so it can't be counted
route 'carter2014' (step 1.00, default for supports):
  supports paper carter2014 "Carter and McCullough (2014)": unknown
    not in the corpus yet, so it can't be counted
route 'carter2015' (step 1.00, default for supports):
  supports paper carter2015 "Carter et al. (2015)": unknown
    not in the corpus yet, so it can't be counted

Flag (scope: intervention): The claim is about using self-control on a first task; its evidence is about watching a video while ignoring words on screen, which is narrower (the link holds with confidence 0.70). Version 0 flags this rather than lowering the number.
Flag (scope: outcome): The claim is about how well someone does on a later task that needs self-control; its evidence is about how many items someone can hold and recall in order while doing something else, which is narrower (the link holds with confidence 0.60). Version 0 flags this rather than lowering the number.
Flag (scope: population): The claim is about people in general; its evidence is about university undergraduates, which is narrower (the link holds with confidence 0.90). Version 0 flags this rather than lowering the number.
Note: 4 of 5 premises can't be read yet (papers not in the corpus, or claims with nothing under them); the number uses only what can be read.
```

```text
lurquin2016.c3: Many people told to ignore the words didn't fully, and many in the comparison group tried to ignore them anyway, which blurs the line between the two conditions.
Confidence 0.50 under rules v0

it rests on (step 1.00, default for supports):
  supports result lurquin2016.r14 "Memory for the on-screen words, by condition": 0.80
    base 0.80: randomised experiment 0.80; 200 people, interval 0.62 wide: precise enough; preregistered
  supports result lurquin2016.r15 "How hard people tried to remember the words, by condition": 0.70
    base 0.70: randomised experiment 0.80; 200 people, interval 0.59 wide: precise enough; unclear if preregistered -0.10
    note: The paper doesn't say whether this analysis was planned; counted as not preregistered.
  supports result lurquin2016.r16 "How hard people tried to ignore the words, by condition": 0.70
    base 0.70: randomised experiment 0.80; 200 people, interval 0.65 wide: precise enough; unclear if preregistered -0.10
    note: The paper doesn't say whether this analysis was planned; counted as not preregistered.
  supports result lurquin2016.r19 "Most people told to ignore the words still tried a little to remember them": 0.50
    base 0.50: observational study 0.60; 100 people: precise enough; unclear if preregistered -0.10
    note: The paper doesn't say whether this analysis was planned; counted as not preregistered.
  = lowest of step and premises: min(1.00, 0.80, 0.70, 0.70, 0.50) = 0.50

```

```text
lurquin2016.c4: The working memory task (OSPAN) is a fair measure of self-control.
Confidence unknown under rules v0

route 'schmeichel2007' (step 1.00, default for supports):
  supports paper schmeichel2007 "Schmeichel (2007)": unknown
    not in the corpus yet, so it can't be counted
route 'healey2011' (step 1.00, default for supports):
  supports paper healey2011 "Healey et al. (2011)": unknown
    not in the corpus yet, so it can't be counted
route 'engle2002' (step 1.00, default for supports):
  supports paper engle2002 "Engle (2002)": unknown
    not in the corpus yet, so it can't be counted

Note: 3 of 3 premises can't be read yet (papers not in the corpus, or claims with nothing under them); the number uses only what can be read.
```
