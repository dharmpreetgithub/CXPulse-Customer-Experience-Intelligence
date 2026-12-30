# Business insights

What CXPulse found in 99,441 Olist orders (September 2016 to October 2018), and what a business could do about it.

**How to read this.** These are associations in one Brazilian marketplace's historical data. They show where to look and what to test. They are not proven causes, and they say nothing about the performance of Myntra or any other company.

## Summary

| # | Finding | What to do | Priority |
|---|---|---|---|
| 1 | 9.6% of orders produce 42.8% of negative reviews | Fix delivery reliability first | |
| 2 | Reviews collapse after day 2 of a delay | Alert and escalate on the promised date | P1 |
| 3 | 3.0% of orders never arrive, and 78% of their reviews are negative | Daily queue for stalled orders | P1 |
| 4 | 24 of 619 sellers are reliably worse than expected | Improvement plans, starting with those 24 | P1 |
| 5 | Some categories disappoint even when delivery is perfect | Audit their listings | P2 |
| 6 | One lane holds 18% of all late orders | Trial a second carrier | P2 |
| 7 | 47% of orders split across sellers get negative reviews | Show a date for each parcel | P2 |

## 1. A small share of orders causes much of the harm

The average score of 4.09 looks healthy. It hides 9,505 orders that arrived late or never arrived. They are 9.6% of orders and 6,205 of 14,494 negative reviews, or 42.8%.

**Implication:** averages are the wrong management metric here. Track the negative rate, and split it by delivery outcome.

## 2. Customers forgive a day or two

| Arrival | Reviewed orders | Negative |
|---|---|---|
| On time or early | 89,443 | 9% |
| 1-2 days late | 1,356 | 25% |
| 3-6 days late | 1,773 | 61% |
| 7-14 days late | 1,917 | 79% |

The gap between late and on-time orders stays at 53 points after adjusting for category, region, month, order value and dispatch. For 90% of orders 3-6 days late, the review was requested before the parcel arrived. Those customers rated the wait, not the product.

**Implication:** there is a short window for action. Tell the customer on the promised date, give a new date, and escalate within 48 hours. Ask for the review after delivery, and track delay complaints separately so that the change does not just hide the problem.

## 3. Undelivered orders are the worst experience, and hard to see

2,971 orders have no completed delivery. Only 1,234 are cancelled or unavailable, so the cancellation rate of 1.2% misses more than half of them. 78% of their reviews are negative.

**Implication:** report the non-delivery rate beside the cancellation rate, and act on orders with no status change past the shipping limit.

## 4. Most delay happens after the seller's part is done

| Group | Orders | Seller days | Transit days |
|---|---|---|---|
| On time | 89,922 | 1.8 | 7.0 |
| Late, seller shipped on time | 4,719 | 2.0 | 28.9 |
| Late, seller missed its limit | 1,814 | 10.3 | 15.3 |

Times are medians. 72% of late orders were handed to the carrier on time.

**Implication:** a programme aimed only at sellers would miss most late orders.

## 5. One lane stands out, and distance does not explain it

São Paulo to Rio de Janeiro has 1,152 late orders, a late rate of 14.1%, at a median 383 km. São Paulo to Minas Gerais is longer (489 km) and has 5.3%. The lane has about 600 more late orders than it would at the network rate.

**Implication:** the difference looks local: carrier, last mile or the promised date. The data has no carrier names, so it cannot say which.

## 6. Few sellers are truly worse than expected

The watchlist flags 67 sellers whose negative rate is reliably above average. After allowing for categories, regions, months and basket types, only 24 of 619 rated sellers are reliably worse than expected. Of the 66 watchlist sellers in that comparison, 43 are within the expected range.

The top 10% of sellers hold 71% of negative reviews, but also 66% of orders. The concentration is mostly size.

**Implication:** start with the 24. Review the others before penalising them.

## 7. Split orders fail quietly

Delivered orders with items from several sellers have 47% negative reviews, against 12% for the rest, yet only about 1% are recorded as late. The data holds one delivery date per order, so partial delivery is the likely explanation, not a proven one.

**Implication:** an on-time KPI at order level can hide a poor experience. Measure on-time delivery per parcel.

## 8. Some dissatisfaction is about the product

On orders that arrived on time from one seller, office furniture still has 17.9% negative reviews, against 8.7% across categories. Bed, bath and table has a smaller gap (10.8%) but the most such reviews, 880.

**Implication:** logistics will not fix this. Read the comments, then correct size, material and assembly information.

## 9. Frictions add up

| Frictions on a delivered order | Orders | Negative |
|---|---|---|
| None | 58,053 | 8% |
| One | 27,311 | 12% |
| Two | 8,270 | 40% |
| Three or more | 2,190 | 59% |

The five frictions are slow payment, late dispatch, long transit, late delivery and several sellers. They overlap, so this is not a causal ladder.

## 10. Two beliefs the data did not support

- **"High freight cost drives bad reviews."** The most freight-heavy fifth of orders is only 1 point worse after adjustment.
- **"A bad first order stops customers coming back."** 1.65% returned within 180 days after a late first order, against 2.02% otherwise. The adjusted odds ratio is 0.85 with an interval of 0.65 to 1.12, so the data shows no reliable link. So few customers return that a modest effect would be missed.

## 11. What changed recently

June to August 2018 against March to May: late deliveries fell from 10.1% to 3.6%, and negative reviews from 16.0% to 10.9%. Sellers missing their shipping limit rose from 7.0% to 8.3%.

August alone was a warning. The late rate rose from 3.4% in July to 6.2%. São Paulo customers explain 92% of that rise with 50% of orders.

**Implication:** the quarter looks good while its last month is getting worse. Compare months as well as quarters.

## What the options could be worth

The simulator fixes the same share of each problem (25%), and assumes that half of each gap is causal. The four strongest of its six options:

| Option | Orders fixed | Negative reviews avoided | Per 100 fixed |
|---|---|---|---|
| Fewer late deliveries | 1,634 | 424 | 26 |
| Rescue undelivered orders | 743 | 245 | 33 |
| Improve watchlist sellers | 3,122 | 137 | 4 |
| Bring weak regions to the normal late rate | 498 | 129 | 26 |

These are scenarios, not forecasts. Costs are not in the data, so no savings or return on investment are claimed.

## What to test first

| Test | Orders needed | Enrolment | Verdict |
|---|---|---|---|
| Delay alert | 516 | 5 weeks | Test now |
| Stalled-order queue | 228 | 16 weeks | Test now |
| Per-parcel dates | 874 | 37 weeks | Too slow as designed |
| Risk-based carrier check | 5,624 | 39 weeks | Too slow as designed |
| Second carrier on São Paulo to Rio | 5,268 | 47 weeks | Too slow as designed |
| Seller plan | 116,482 | 320 weeks | Use a staggered start instead |

Sizes assume a 20% relative improvement, 80% power and 5% significance. **No test has been run.**

## Limits of the evidence

- There is no carrier, return, support contact, stock, browsing or profit data.
- Review scores are a satisfaction proxy. They are not CSAT or NPS.
- Priority weights and actionability scores are judgements, shown so that they can be challenged.
- The data is from 2016-2018 and from Brazil. The method carries over to other marketplaces. The numbers do not.
