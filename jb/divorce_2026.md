# Separation and Divorce After First Marriage

% TODO: link the 2017 post on divorce

In 2017 I used the National Survey of Family Growth (NSFG) to estimate how many first marriages end in divorce, and how that has changed over time. I've now redone that analysis with all eleven surveys, from 1982 to 2024–2025, using the same pipeline as the [recent update on marriage](marriage_2024_2025.md). The data cover women's first marriages from the 1960s to the 2020s, and men's from the 1980s, because the NSFG started interviewing men in 2002.

Among women married before 30, the percentage whose first marriage ended in separation or divorce within 10 years rose from 26% for marriages in the 1960s to about 35% for marriages in the 1980s, stayed there through the 2000s, and fell to 26% for marriages in the 2010s. For men, it fell from 34% for marriages in the 1980s to 24% in the 2010s.

## What is measured

The quantity I estimate is the percentage of first marriages that ended in separation or divorce by a given number of years after the wedding, for marriages that began in each decade.

The end of a marriage is the date the couple stopped living together, or the date of the divorce if that came first. NCHS publishes that date in every survey, and it is a better measure of when a marriage ended than the date of the legal divorce, which often comes a year or more later, and sometimes never. A separation followed by a reconciliation doesn't count; the survey asks for the date only if the marriage is no longer intact.

Some marriages end when a spouse dies. Those are counted separately, as a competing outcome, rather than treated as if the marriage might still have ended in divorce. At the ages the NSFG covers, widowhood is rare, so this makes very little difference.

## Comparing like with like

Two things make it hard to compare marriages from different decades.

First, people who marry young are more likely to divorce. Among women who married before 20 in the 1990s, 49% had separated or divorced within 10 years; among those who married at 25–29, it was 24%. And age at first marriage has gone up a lot: of women's first marriages in the 1970s, 48% were before age 20; in the 2010s, 6%. So a decline in divorce could reflect older brides rather than more durable marriages.

Second, the NSFG interviews people only up to age 44 (49 since 2015). A marriage can be followed for 20 years only if it began by age 24 (29 in the surveys since 2015), so the longer the duration, the more the data are made up of people who married young. Without some care, the estimates at long durations are biased upward.

To deal with both, the main figures are standardized: they show what the percentages would be if every decade had the same mix of ages at marriage, under 25 and 25–29. Marriages at 30 and older are left out of this comparison because the survey's age limit means they can't be followed long enough. Each curve stops where the data run out.

## Results

![Women: first marriages ended in separation or divorce, standardized](figs/divorce_under30_female.png)

For women, the curves for marriages in the 1980s, 1990s and 2000s nearly coincide: about 22% had ended by 5 years, 35% by 10 years and 42% by 15 years. Marriages from the 1970s are a little lower, and marriages from the 1960s are much lower, at 26% by 10 years.

Marriages from the 2010s are clearly lower than the three decades before them: 18% by 5 years and 26% by 10 years (90% interval 24 to 29). The curve for the 2020s goes out only three years, which is not enough to say much.

![Men: first marriages ended in separation or divorce, standardized](figs/divorce_under30_male.png)

For men, the trend is a steadier decline: by 10 years, 34% for marriages in the 1980s (30 to 38), 33% in the 1990s, 29% in the 2000s, and 24% in the 2010s (21 to 27). Men's estimates for the 2000s are lower than women's. They come from different respondents, and men and women may report their marriage histories differently; I haven't tried to explain the gap.

## By age at marriage

![Women: separation or divorce by age at first marriage](figs/divorce_bands_female.png)

Within groups by age at marriage, the trends go in different directions. For women who married before 20, marriages became less durable over time: by 10 years, 33% had ended for marriages in the 1960s, 42% in the 1970s, 49% in the 1990s and 54% in the 2000s. For women who married at 25–29, they became more durable: 29% for marriages in the 1980s, 24% in the 1990s, 22% in the 2000s and 18% in the 2010s.

So the women who still marry young face higher risks than they used to, but there are far fewer of them. And among women who marry in their late twenties, who are now the largest group, marriages have become more stable.

## All first marriages

![Women: all first marriages ended in separation or divorce](figs/divorce_marginal_female.png)

Without standardizing, the decline is steeper, because it combines more durable marriages with the shift to older ages at marriage. Among all women's first marriages, the percentage ended by 10 years was 36% for marriages in the 1980s, 34% in the 1990s, 31% in the 2000s and 23% in the 2010s. These curves stop at 10 or 15 years, because beyond that the selection by the survey's age limit can't be corrected.

## Caveats

The surveys don't always agree. When I estimate the same quantity from each survey separately, the differences are sometimes larger than sampling error can explain. For example, the 2011–2015 surveys give women's marriages from the 1990s and 2000s higher estimates than the surveys before and after. The intervals in the figures don't include this variation, so where it matters they are too narrow.

This matters most for the 2010s, because the only surveys that follow those marriages for 10 years are the two most recent ones, 2022–2023 and 2024–2025. A fairer comparison uses only those two surveys for both decades. By that comparison, the percentage ended by 10 years went from 29% for marriages in the 2000s to 24% in the 2010s for women, and from 28% to 22% for men. The decline is still there, but for women it is about 5 points rather than 8.

Since 2015, the surveys report dates in whole years, so the timing of recent marriages and separations is known only to within a year or so. The estimates account for that by repeatedly drawing plausible dates, consistent with everything else each respondent reported, and the uncertainty is included in the intervals. When I applied the same method to earlier surveys, where the exact months are known, it recovered the real estimates with errors of a few tenths of a percentage point.

Finally, these are retrospective reports from people who were alive, in the household population, and under the age limit at the time of the survey.

## What changed since 2017

Several things changed since the 2017 analysis, and I changed them one at a time to see how much each mattered. The biggest change is the definition of the event. The 2017 analysis counted legal divorce only, so a couple who had separated but not yet divorced dropped out of the calculation at the separation, as if their outcome were unknown. That understated the end of marriages by up to 9 percentage points for the youngest cohorts, whose separations had not yet become divorces. For comparison with research that uses legal divorce, the percentage legally divorced by 10 years is 4 to 7 points lower than the percentage separated or divorced, with the same trends over time.

The other changes are the ones described above: treating widowhood as a competing outcome (which makes almost no difference), using all eleven surveys instead of five, grouping by decade of marriage instead of decade of birth, standardizing for age at marriage, and computing intervals that account for the survey design.

The analysis, data processing, and figures are in the [MarriageNSFG repository](https://github.com/AllenDowney/MarriageNSFG). The data come from [pdt-nsfg](https://github.com/AllenDowney/pdt-nsfg), part of the [Public Data Toolkit](https://github.com/AllenDowney/PublicDataToolkit).
