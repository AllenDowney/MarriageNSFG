# Recent Marriages Are More Stable

First marriages in the 2010s are more stable than marriages in recent decades, taking into account age at first marriage.

* Among women married in the 2010s, before age 30, the percentage whose first marriage ended in separation or divorce within 10 years was about 30%. That's lower than the rates for marriages in the 1980s, 1990s, and 2000s, which were 35%, 35%, and 37%.

* Among men married in the 2010s, before age 30, the divorce rate within 10 years was about 24%. That's lower than the rates for marriages in the 1980s, 1990s, and 2000s, which were 33%, 33%, and 29%.

These results come from the National Survey of Family Growth (NSFG). The National Center for Health Statistics (NCHS) has run it eleven times since 1982, each round with a new sample of people. The latest round, from 2024–2025, is now available. 
In [this previous article](https://www.allendowney.com/blog/2026/12/01/still-marrying-later-update-with-new-data/), I used it to report recent marriage patterns.

The NSFG asks whether each respondent's first marriage has ended, when, and how. For women, the data go back to marriages in the 1960s. For men they start in the 1980s, because the NSFG began interviewing men in 2002.

## Divorce rates

The quantity I estimate is the percentage of first marriages that ended in separation or divorce by a given number of years after the wedding, for marriages that began in each decade.

The end of a marriage is the date the couple stopped living together, or the date of the divorce if that came first. 

NCHS publishes that date in every round. It is a better measure of when a marriage ended than the date of the legal divorce, which often comes a year or more later, if at all.

A separation followed by a reconciliation doesn't count; the survey reports a separation date only if the marriage is no longer intact.

Some marriages end when a spouse dies. Those are counted separately, as a competing outcome, rather than treated as if the marriage might still have ended in divorce. At the ages the NSFG covers, widowhood is rare, so this modeling choice makes very little difference.

## Controlling for age

Two things make it hard to compare marriages from different decades.

First, people who marry young are more likely to divorce. Among women who married before 20 in the 1990s, 49% had separated or divorced within 10 years; among those who married at 25–29, it was 24%. And age at first marriage has gone up a lot: of women's first marriages in the 1970s, 48% were before age 20; in the 2010s, only 6%. So a decline in divorce could reflect later marriages rather than more durable marriages.

Second, the NSFG interviews people only up to age 44 (49 since 2015). A marriage can be followed for 20 years only if it began by age 24 (29 in the rounds since 2015), so the longer the duration, the more the data are made up of people who married young. Without some care, the estimates at long durations are biased toward higher divorce rates.

To deal with both, the following figures are standardized: they show what the percentages would be if every decade had the same mix of ages at marriage. The mix is over three age groups: for women, under 22, 22–24, and 25–29; for men, under 24, 24–25, and 26–29. The groups are as narrow as the data allow, while keeping enough people in each to follow marriages from the 2010s for 10 years. Narrower groups give nearly the same results.

Marriages at 30 and older are left out of this comparison because the survey's age limit means they can't be followed long enough. Each curve stops where the data run out.

## Results

![Women: first marriages ended in separation or divorce, standardized](figs/divorce_under30_female.png)

For women, the curves for marriages in the 1980s, 1990s and 2000s are close together, with the 2000s a little higher: 22–24% had ended by 5 years, 35–37% by 10 years and 43–44% by 15 years. Marriages from the 1970s are lower, at 32% by 10 years, and marriages from the 1960s are much lower, at 24%.

Marriages from the 2010s are clearly lower than the three decades before them: 20% by 5 years and 30% by 10 years (90% interval 27 to 33). For marriages from the 2020s, there is not yet enough data to say much.

![Men: first marriages ended in separation or divorce, standardized](figs/divorce_under30_male.png)

For men, the trend is a steadier decline: by 10 years, 33% for marriages in the 1980s (29 to 37), 33% in the 1990s, 29% in the 2000s, and 24% in the 2010s (21 to 28). Men's estimates for the 2000s are lower than women's. They come from different respondents, and men and women may report their marriage histories differently; I haven't tried to explain the gap.

## By age at marriage

![Women: separation or divorce by age at first marriage](figs/divorce_bands_female.png)

Within groups by age at marriage, the trends go in different directions. For women who married before 20, marriages became less durable over time: by 10 years, 33% had ended for marriages in the 1960s, 42% in the 1970s, 49% in the 1990s and 54% in the 2000s. For women who married at 25–29, they became more durable: 29% for marriages in the 1980s, 24% in the 1990s, 22% in the 2000s and 18% in the 2010s.

So the women who still marry young face higher risks than they used to, but there are far fewer of them. And among women who marry in their late twenties, who are now the largest group, marriages have become more stable.

## Caveats

The rounds of the NSFG don't always agree. 
When we estimate the same quantity from each round separately, the differences are sometimes larger than sampling error can explain. For example, the rounds from 2011–2015 give women's marriages from the 1990s higher estimates than the rounds before and after.

This matters most for the 2010s, because the only rounds that follow those marriages for 10 years are the two most recent ones, 2022–2023 and 2024–2025. A fairer comparison uses only those two rounds for both decades. By that comparison, the percentage ended by 10 years went from 35% for marriages in the 2000s to 29% in the 2010s for women, and from 30% to 24% for men. That is close to the decline in the figures: for women, 6 points here against 7 in the figures; for men, 6 against 5.

Since 2015, the NSFG reports dates in whole years, so the timing of recent marriages and separations is known only to within a year or so. The estimates account for that by repeatedly drawing plausible dates, consistent with everything else reported by the same respondent. The intervals include the uncertainty this adds. When I applied the same method to earlier rounds, where the exact months are known, it recovered the real estimates with errors of a few tenths of a percentage point.

Finally, these are retrospective reports from people who were alive, in the household population, and under the age limit at the time they were interviewed.

---

The data processing and analysis for this report are in the [MarriageNSFG repository](https://github.com/AllenDowney/MarriageNSFG). The data come from [pdt-nsfg](https://github.com/AllenDowney/pdt-nsfg), part of the [Public Data Toolkit](https://github.com/AllenDowney/PublicDataToolkit).
