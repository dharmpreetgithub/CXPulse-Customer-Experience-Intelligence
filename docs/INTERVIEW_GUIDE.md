# CXPulse interview guide

This guide teaches the whole project, from beginner to interview level. Every CXPulse figure in it comes from this repository. Case studies are hypothetical and say so.

**Contents**

1. [The project as a story](#1-the-project-as-a-story)
2. [Your short explanations](#2-your-short-explanations)
3. [Glossary](#3-glossary)
4. [Every dashboard page](#4-every-dashboard-page)
5. [The metrics](#5-the-metrics)
6. [Interview questions and answers](#6-interview-questions-and-answers)
7. [Business cases](#7-business-cases)
8. [Demo route and study plan](#8-demo-route-and-study-plan)

**If you have one hour:** read parts 1, 2 and 5, then practise questions 1-12.

---

## 1. The project as a story

### What business problem are we solving?

An online marketplace has an average review of 4.09 out of 5. A manager would call that healthy. But an average hides people. Behind that number, 14,494 orders got 1 or 2 stars.

A Customer Experience (CE) team needs five answers:

1. Where do customers have problems?
2. Why?
3. How many are affected?
4. What should we fix first?
5. How will we know that it worked?

CXPulse answers these five questions, in that order.

### Why does customer experience matter in e-commerce?

A shopper cannot touch the product or see the parcel. They pay first and trust a promise. If the promise breaks, they contact support, return the item, write a bad review or stop buying. Each of these has a cost. A review also influences other shoppers.

CXPulse measures the part of this that the data shows: broken delivery promises and bad reviews. It has no cost, support or return data, so it does not claim money savings.

### Why Olist?

- It is real marketplace data, not generated data.
- It links orders, delivery dates, sellers, payments and **reviews**. Few public datasets connect operations to customer opinion.
- It is a marketplace with many sellers, which is similar in structure to large fashion marketplaces.
- It is public, so anyone can check the results.

Its weakness: it is Brazilian, covers 2016-2018, and has no browsing, return or support data.

### What problems can the platform identify?

- Late and undelivered orders, and where they concentrate
- Delays that start with the seller, against delays in transit
- Sellers that do worse than their order mix explains
- Categories that disappoint even when delivery is perfect
- Weeks and segments that suddenly get worse
- Orders likely to arrive late

### How does data enter the system?

A Python script downloads nine CSV files. Think of them as nine spreadsheets: orders, customers, items, products, sellers, payments, reviews, locations and category names. They load into DuckDB, a database that lives in one file on your computer.

### How is it processed?

1. **Clean (staging).** Dates arrive as text and become real dates. Extra reviews are removed.
2. **Model (marts).** The nine tables become one main table with one row per order.
3. **Check.** 17 tests confirm that nothing was lost or duplicated. For example, the total item value before and after must match. If a test fails, the build stops.

### How do SQL and Python work together?

SQL is good at joining and summarising. Python is good at statistics, models and charts.

> Example: SQL works out that 62% of late orders got a bad review, against 9% of on-time ones. Python then asks: is that because late orders are different in other ways? It runs a regression and answers: after adjusting, the gap is still 53 points.

### How are insights generated?

1. Compare two periods, for example August with July.
2. Test whether the change could be chance.
3. Split the change by segment to see who caused it.
4. Write a sentence from those numbers.

Result: *"Late delivery rate rose 2.8 points to 6.2%. Customer state SP stands out: 50% of orders, 92% of the net change."* No text is typed in advance, so it changes with the filters.

### How do recommendations become decisions?

Each recommendation has an owner, evidence, an action, a KPI, a limitation and a test design. A published scoring rule sets its priority. For example:

| Part | Delay alert |
|---|---|
| Evidence | 61% negative at 3-6 days late, against 25% at 1-2 days |
| Action | Message the customer on the promised date and escalate in 48 hours |
| Owner | Logistics and CX |
| KPI | Negative rate among late orders |
| Proof | A/B test with 516 orders |

---

## 2. Your short explanations

### 60 seconds

> "I built CXPulse, a customer experience analytics platform, on about 99,000 real orders from a Brazilian marketplace.
>
> The average review was 4.1 out of 5, which looks fine. But when I split orders by outcome, late and undelivered orders were under 10% of volume and 43% of all negative reviews.
>
> Then I looked for the reason. Most late orders had left the seller on time and lost time in transit. Customers forgave a day or two, but after three days most reviews turned negative.
>
> So my first recommendation is to alert customers and escalate on the promised date, before day three. The dashboard also shows what changed each month, compares options in a simulator, and designs the experiment that would prove whether an action works.
>
> The numbers are Brazilian and will not transfer to Myntra. The method will."

### Three minutes

> **Problem.** "A CE team needs to know what to fix first. An average rating cannot tell them, so I linked reviews to what actually happened to each order.
>
> **Data.** The source is nine tables. I loaded them into DuckDB and modelled them in SQL. The main table has one row per order. The danger is that joining items and payments multiplies rows. On this data it would inflate sales by 4.5%. So I aggregated each table to order level first, and automated checks confirm that totals match.
>
> **Definitions.** I call an order late if it arrives after the promised calendar day, which gives 6.8%. I also track orders that never arrive. The cancellation rate is only 1.2%, but the true non-delivery rate is 3.0%.
>
> **Root cause.** Late orders have a negative rate 53 points higher, even after a regression adjusts for category, region, month and value. Sellers who miss their shipping deadline looked important at 12 points, but dropped to 3, because most of that effect runs through lateness.
>
> **Fairness.** A watchlist flagged 67 sellers. When I allowed for what they sell and where they ship, only 24 of 619 rated sellers were reliably worse than expected. So I would not penalise the whole list.
>
> **Prediction.** A model ranks orders by delay risk at checkout. The riskiest 10% contain 26% of late orders. Precision is only 11%, so I recommend it for cheap actions only. For service recovery I built a second model and then recommended a simple rule, because the model was less than one point better.
>
> **Decision.** I ranked seven actions with a published scoring rule. The first is a delay alert, which can be tested with about 516 orders. I have not run that test, so I call these associations and not proven causes."

---

## 3. Glossary

Each entry has the same parts: what it means, why it matters, how CXPulse uses it, and how to say it. A few terms are **not used** in the project. They are marked, so that you never claim them by mistake.

### 3.1 Business analytics

#### KPI

- **Meaning:** A Key Performance Indicator: a number that management agrees to watch because it reflects a goal.
- **Why it matters:** It turns "customers are unhappy" into something you can track and own.
- **In CXPulse:** There are nine headline KPIs, such as the negative review rate (14.7%). Each has one written definition in `src/cxpulse/kpis.py`.
- **In an interview:** "A KPI is a metric tied to a goal. My main one is the negative review rate, because it counts unhappy customers directly."

#### Metric

- **Meaning:** Any number you can measure. Every KPI is a metric, but not every metric is a KPI.
- **Why it matters:** Too many KPIs means nobody watches any of them.
- **In CXPulse:** Median transit time is a metric. It explains the late rate, but it is not a headline KPI.
- **In an interview:** "I keep few KPIs and use other metrics to explain them."

#### Dimension

- **Meaning:** A label that you group by, such as state, category or month.
- **Why it matters:** It tells you *where* a problem is.
- **In CXPulse:** The Investigation page offers 15 dimensions, including lane, basket type and days promised.
- **In an interview:** "The measure tells me how much. The dimension tells me where."

#### Measure

- **Meaning:** A number that you add up or average, such as orders, order value or late orders.
- **Why it matters:** You must know which measures can be added. Counts can. Rates cannot.
- **In CXPulse:** Late orders by state add up to 6,534. Late rates by state do not add up to 6.8%.
- **In an interview:** "I never average percentages. I add the numerators and denominators, then divide."

#### Benchmarking

- **Meaning:** Comparing a result with a fair reference point.
- **Why it matters:** A number alone is not good or bad.
- **In CXPulse:** Each seller is compared with what an average seller would get on the same categories, regions, months and basket types. One seller had 87 negative reviews against 21 expected.
- **In an interview:** "A fair benchmark compares like with like. Of 66 watchlist sellers in it, 43 were within the expected range."

Actual / expected = 87 / 21.4 = 4.1 times.

#### Segmentation

- **Meaning:** Splitting customers, orders or sellers into groups that behave differently.
- **Why it matters:** An average can hide opposite stories.
- **In CXPulse:** Customers are split into six segments, sellers into five tiers, and states and categories into three.
- **In an interview:** "I segment only when a different group would get a different action."

#### Pareto analysis

- **Meaning:** Checking whether a small share of causes creates most of the problem. People call it the 80/20 rule.
- **Why it matters:** It shows where to focus.
- **In CXPulse:** The top 10% of sellers hold 71% of negative reviews. But they also handle 66% of orders, so size explains most of it.
- **In an interview:** "I always draw the volume curve next to the problem curve. Otherwise big sellers look like bad sellers."

SQL: `sql/analysis/16_seller_pareto.sql` uses a running total.

#### Contribution analysis

- **Meaning:** Splitting a change in a KPI into the part that each segment caused.
- **Why it matters:** It answers "who moved the number?"
- **In CXPulse:** The late rate rose 2.8 points in August 2018. São Paulo customers contributed 92% of that with 50% of orders.
- **In an interview:** "I split each change into a rate effect and a mix effect, and the parts add up exactly."

Rate effect = average share × change in rate. Mix effect = change in share × (segment rate − overall rate).

#### Root-cause analysis

- **Meaning:** Working backwards from a symptom to the reasons behind it.
- **Why it matters:** Fixing a symptom does not last.
- **In CXPulse:** Raw gaps first, then a regression that adjusts for other factors, then the pattern by days late, then a priority ranking.
- **In an interview:** "I look for size, for whether the gap survives adjustment, and for a dose pattern. Then I say what an experiment would still need to prove."

#### Customer journey

- **Meaning:** The steps a customer goes through, from order to review.
- **Why it matters:** Problems at one step often show up at a later one.
- **In CXPulse:** Placed 99,441, approved 99,281, shipped 97,658, delivered 96,470, on time 89,936.
- **In an interview:** "I map the journey so that each problem has a step, and each step has an owner."

The data starts at the order. It has no browsing or cart steps.

#### Customer friction

- **Meaning:** Anything that makes the experience harder or slower than it should be.
- **Why it matters:** Small frictions can add up to one bad review.
- **In CXPulse:** Five are measured. Negative reviews go from 8% with none to 59% with three or more.
- **In an interview:** "One friction is often forgiven. Two together raise the negative rate to 40%."

#### Retention

- **Meaning:** Whether customers keep buying over time.
- **Why it matters:** Keeping a customer is often cheaper than finding one.
- **In CXPulse:** No month after the first purchase brings back more than 0.8% of any monthly cohort.
- **In an interview:** "Retention here is so low that this dataset cannot say much about loyalty. I say that openly."

#### Repeat purchase

- **Meaning:** A customer who orders more than once.
- **Why it matters:** It is a simple sign of satisfaction and habit.
- **In CXPulse:** 2,997 of 96,096 customers have two or more orders: 3.1%. A return within 24 hours counts as the same shopping trip in the retention analysis.
- **In an interview:** "I used `customer_unique_id`. With `customer_id` the repeat rate would be exactly zero, because it changes with every order."

#### Cohort analysis

- **Meaning:** Grouping customers by when they started, then following each group over time.
- **Why it matters:** It separates "customers changed" from "we have more new customers".
- **In CXPulse:** `sql/analysis/13_cohort_retention.sql` follows monthly cohorts and leaves out months that are not fully in the data.
- **In an interview:** "The trap is recent cohorts. A zero can mean nobody returned, or that the month has not happened yet."

#### RFM

- **Meaning:** Recency, Frequency and Monetary value: how recently, how often and how much a customer bought.
- **Why it matters:** It is a simple, explainable way to segment customers.
- **In CXPulse:** Recency and spend are split into fifths. Frequency is only yes or no, because about 3% of customers order twice.
- **In an interview:** "I adapted RFM to the data. Five frequency groups would have been meaningless."

SQL: `sql/analysis/08_customer_rfm.sql`.

#### Customer lifetime value (not used)

- **Meaning:** The total profit a customer brings over the whole relationship.
- **Why it matters:** It tells you how much you can spend to win or keep someone.
- **In CXPulse:** It is **not calculated**. There is no profit data, and with 3.1% repeat buyers any lifetime forecast would be guesswork. CXPulse shows past spend instead: the top 10% of customers hold 41% of it.
- **In an interview:** "I did not calculate CLV. The data has no margin and almost no repeat purchase, so I report historical spend and call it that."

Usual formula: average order value × orders per year × years × margin.

#### Business impact

- **Meaning:** What a problem or action changes in terms the business cares about.
- **Why it matters:** It decides what comes first.
- **In CXPulse:** Impact is measured as *excess* negative reviews: those above the rate of comparable orders. Late orders have 3,392.
- **In an interview:** "I use excess, not total, because some late orders would have had a bad review anyway."

Excess = reviewed orders affected × gap = 6,381 × 0.5315 = 3,392.

#### Guardrail metric

- **Meaning:** A number that must not get worse while you improve another one.
- **Why it matters:** It stops you from winning on paper and losing in reality.
- **In CXPulse:** The delay alert is judged on negative reviews. Its guardrails are review response rate, contacts per order and cancellations.
- **In an interview:** "If I promise longer dates, lateness falls. Conversion is the guardrail that shows the price."

### 3.2 SQL

All of these run in DuckDB. Open the named file before the interview.

#### INNER JOIN

- **Meaning:** Keeps only rows that match in both tables.
- **Why it matters:** It can silently drop rows.
- **In CXPulse:** `mart_order_sellers` joins items to orders this way, because an item without an order would be an error. The build checks that there are none.
- **In an interview:** "I use an inner join only when a missing match should be excluded, and I check how many rows I lose."

#### LEFT JOIN

- **Meaning:** Keeps every row of the first table, and adds matches from the second where they exist.
- **Why it matters:** It keeps orders that lack a review or items.
- **In CXPulse:** `mart_orders` starts from orders and left-joins everything else. That is why the 768 orders without a review are still counted.
- **In an interview:** "I start from the table whose rows I must not lose."

#### GROUP BY

- **Meaning:** Collapses rows that share a value, so that you can count or average each group.
- **Why it matters:** It is how rows become insights.
- **In CXPulse:** `04_state_performance.sql` groups delivered orders by state.
- **In an interview:** "I always say what one row of the result means."

#### HAVING

- **Meaning:** A filter on groups, applied after `GROUP BY`. `WHERE` filters rows before it.
- **Why it matters:** It removes groups that are too small to trust.
- **In CXPulse:** Categories need 300 orders to be ranked, and lanes need 200.
- **In an interview:** "WHERE filters rows, HAVING filters groups. I use it to avoid ranking tiny groups."

```sql
SELECT customer_state, COUNT(*) AS delivered, ROUND(100 * AVG(is_late::INT), 1) AS late_pct
FROM mart_orders
WHERE is_delivered
GROUP BY customer_state
HAVING COUNT(*) >= 1000
ORDER BY late_pct DESC;
```

#### CTE

- **Meaning:** A named step inside a query, written with `WITH`. CTE means Common Table Expression.
- **Why it matters:** It makes long queries readable from top to bottom.
- **In CXPulse:** `mart_orders` uses three: items per order, payments per order, then the join.
- **In an interview:** "I use one CTE per step, so a reviewer can check each one."

#### Window functions

- **Meaning:** Calculations across related rows that keep every row, unlike `GROUP BY`.
- **Why it matters:** They give running totals, ranks and comparisons with the previous row.
- **In CXPulse:** Used for the monthly change, the Pareto curve, the rolling eight-week baseline and customer order numbers.
- **In an interview:** "GROUP BY gives one row per group. A window function keeps the rows and adds the group's information."

#### ROW_NUMBER

- **Meaning:** A window function that numbers rows 1, 2, 3 within each group.
- **Why it matters:** It is the standard way to keep one row per group.
- **In CXPulse:** It keeps the latest review per order. The source has 551 extra review rows.
- **In an interview:** "I number the reviews of each order, newest first, and keep number 1."

```sql
SELECT order_id, review_id, review_score
FROM raw_reviews
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_answer_timestamp DESC, review_id) = 1;
```

`QUALIFY` filters on a window result. In MySQL, put the `ROW_NUMBER` in a CTE and filter with `WHERE rn = 1`.

#### RANK

- **Meaning:** Gives a position. Ties share it, and the next position is skipped: 1, 2, 2, 4. `DENSE_RANK` does not skip: 1, 2, 2, 3.
- **Why it matters:** The choice matters when values tie.
- **In CXPulse:** `03_category_performance.sql` uses `RANK`. `10_lane_performance.sql` uses `DENSE_RANK`.
- **In an interview:** "ROW_NUMBER never ties, RANK leaves gaps after ties, DENSE_RANK does not."

#### LAG

- **Meaning:** Reads a value from an earlier row.
- **Why it matters:** It gives month-on-month change without joining a table to itself.
- **In CXPulse:** `02_monthly_trend.sql` uses it for the change in late rate. March 2018 was 4.8 points above February.
- **In an interview:** "LAG looks back and LEAD looks forward. The first row has no previous value, so it is empty."

```sql
WITH m AS (
    SELECT purchase_month, AVG(is_late::INT) AS late_rate
    FROM mart_orders
    WHERE purchased_at >= '2018-01-01' AND purchased_at < '2018-09-01'
    GROUP BY purchase_month
)
SELECT purchase_month, late_rate, late_rate - LAG(late_rate) OVER (ORDER BY purchase_month) AS change
FROM m ORDER BY purchase_month;
```

#### Aggregations

- **Meaning:** Functions that turn many rows into one value: `COUNT`, `SUM`, `AVG`, `MEDIAN`.
- **Why it matters:** They treat missing values in ways that change results.
- **In CXPulse:** `AVG(is_late::INT)` skips undelivered orders, because `is_late` is empty for them. That gives the right denominator.
- **In an interview:** "`COUNT(*)` counts rows. `COUNT(column)` counts non-empty values. I rely on that difference for my denominators."

#### CASE WHEN

- **Meaning:** An if-then-else inside SQL.
- **Why it matters:** It turns business rules into columns.
- **In CXPulse:** It sets the late flag, the delay groups and the customer segments.
- **In an interview:** "I put business rules in CASE statements in one place, so that every report uses the same rule."

```sql
SELECT CASE WHEN days_vs_promise <= 0 THEN 'On time'
            WHEN days_vs_promise <= 2 THEN '1-2 days late'
            ELSE '3+ days late' END AS arrival,
       COUNT(*) AS orders, AVG(is_negative::INT) AS negative_rate
FROM mart_orders WHERE is_delivered GROUP BY 1 ORDER BY 3;
```

#### Date functions

- **Meaning:** Functions that cut, compare or extract parts of dates.
- **Why it matters:** Small date mistakes change KPIs.
- **In CXPulse:** `DATE_DIFF` gives delivery days. `DATE_TRUNC` gives the month. Comparing days, not timestamps, gives a late rate of 6.8% in place of 8.1%.
- **In an interview:** "The promise is stored as midnight. If I compare timestamps, an order delivered at 2 pm on the promised day counts as late. So I compare calendar days."

#### Query optimisation

- **Meaning:** Making a query do less work.
- **Why it matters:** Slow queries block people and cost money.
- **In CXPulse:** Tables are aggregated before they are joined, only needed columns are saved, and history uses `ASOF JOIN` in place of comparing every order with every other. DuckDB stores data by column, which suits summaries. No indexes were tuned.
- **In an interview:** "I reduce rows before joining, select only needed columns, and avoid self-joins. On a server database I would read the query plan first."

#### Data modelling

- **Meaning:** Deciding which tables to build and what one row means in each.
- **Why it matters:** A wrong row level gives wrong totals.
- **In CXPulse:** There are separate tables for items, order-seller pairs and orders. This is a small set of analysis tables, not a full star schema.
- **In an interview:** "I start with the grain: one row per what? Order KPIs come from the order table, seller KPIs from the order-seller table."

Joining items to payments directly gives R$14.2 million of item value. The correct total is R$13.6 million.

#### Primary and foreign keys

- **Meaning:** A primary key identifies each row. A foreign key points to a row in another table.
- **Why it matters:** Broken keys cause lost or duplicated rows.
- **In CXPulse:** `order_id` is the key of `mart_orders`. Keys are not declared in DuckDB. `validate.py` checks 8 for duplicates and 6 for missing references.
- **In an interview:** "The source files enforce nothing, so I tested the keys myself, and the build fails if one breaks."

### 3.3 Statistics

#### Mean, median and percentiles

- **Meaning:** The mean is the average. The median is the middle value. The 90th percentile is the value that 90% of cases stay under.
- **Why it matters:** A few extreme values pull the mean.
- **In CXPulse:** Late orders are 10.6 days late on average, but the median is 7. Delivery takes 10 days at the median and 23 at the 90th percentile.
- **In an interview:** "I report the median for a typical customer and the 90th percentile for the bad experience."

#### Correlation

- **Meaning:** A number from −1 to 1 that shows how closely two things move together.
- **Why it matters:** It is a quick first look, not an explanation.
- **In CXPulse:** The Spearman rank correlation between days past the promise and a negative review is 0.18. It looks weak because the damage jumps after the promised date and does not rise steadily.
- **In an interview:** "A weak correlation can hide a strong threshold effect. So I also look at the rate by group."

#### Statistical significance

- **Meaning:** A result is significant if it would be unlikely to appear by chance when nothing really changed.
- **Why it matters:** It stops you from reacting to noise.
- **In CXPulse:** August 2018: the late rate rose 2.8 points (significant). The negative rate fell 0.2 points (not significant), so no insight is written for it.
- **In an interview:** "Significant means unlikely to be chance. It does not mean large or important."

#### Confidence interval

- **Meaning:** A range of values that fit the data, usually at 95%.
- **Why it matters:** It shows how sure you can be.
- **In CXPulse:** The fall in the late rate between spring and summer 2018 is 6.5 points, with an interval of 6.0 to 7.0. Seller tiers use Wilson intervals, which behave well for small groups.
- **In an interview:** "If the interval is wide, I say that I do not know yet."

A seller with 2 bad reviews out of 3 has a Wilson interval of about 21% to 94%. That is too wide to judge anyone.

#### Hypothesis testing

- **Meaning:** Assume nothing changed (the null hypothesis), then check how surprising the data would be. The p-value measures that surprise.
- **Why it matters:** It is a disciplined way to decide.
- **In CXPulse:** KPI changes use a two-proportion test. When many segments are tested, the Benjamini-Hochberg method limits false alarms.
- **In an interview:** "A p-value of 0.03 means that a gap this large would appear about 3% of the time if there were no real difference. It is not a 97% chance that I am right."

#### Outlier detection

- **Meaning:** Finding values far from the normal pattern.
- **Why it matters:** Outliers are either errors or early warnings.
- **In CXPulse:** A week is flagged when its late rate is three standard errors from its previous eight weeks. Seven weeks are flagged, including Black Friday week 2017 (17.3% against 4.5% expected). Location points outside Brazil are removed as errors.
- **In an interview:** "I first ask whether it is a mistake or a real event. I delete errors and investigate events."

CXPulse does not remove extreme order values. It uses medians and logs for them.

#### Distribution

- **Meaning:** How values are spread: where most are, and how long the tail is.
- **Why it matters:** Two groups with the same average can be very different.
- **In CXPulse:** Reviews are 58% five-star and 12% one-star, with few in between. The average of 4.09 describes almost nobody.
- **In an interview:** "Reviews are polarised, so I manage the negative share and not the average."

#### Sampling

- **Meaning:** Studying part of a population to learn about all of it.
- **Why it matters:** A biased sample gives a confident wrong answer.
- **In CXPulse:** CXPulse uses all orders in the public dataset, which is itself a sample of Olist's business. Bootstrap resampling, 300 redraws, gives the interval around the model score.
- **In an interview:** "I did not sample the data, but Olist did when they published it. I do not know how, so I am careful about generalising."

#### Simpson's paradox

- **Meaning:** A pattern that reverses or disappears when you split the data into groups.
- **Why it matters:** A total can point to the wrong cause.
- **In CXPulse:** The mix and rate split guards against it by separating "segments got worse" from "volume moved to weak segments". No full reversal was found in the headline results. A milder relative was: many sellers who look bad overall look normal once their order mix is considered.
- **In an interview:** "Before I trust a total, I check whether it holds inside the main segments."

Invented example: a site's late rate rises although both metros and small towns improved, because more orders now go to small towns.

#### Selection bias

- **Meaning:** The people or orders you see are not typical of all of them.
- **Why it matters:** The conclusion only fits those you observed.
- **In CXPulse:** Sellers were flagged *because* of bad reviews, so their gap looks larger than it is. The fair test measures them on later orders: 22.7% negative, against 14.6% for others. Late orders also lack a review more often (2.3% against 0.5%).
- **In an interview:** "I tested flagged sellers on later data, because a group chosen for a bad result always looks bad on the same data."

#### Association versus causation

- **Meaning:** Association: two things occur together. Causation: one produces the other.
- **Why it matters:** Acting on a false cause wastes money.
- **In CXPulse:** Late delivery is strongly linked to bad reviews. The gap is large, survives adjustment and grows with delay. But poor carriers or stock problems could affect both.
- **In an interview:** "The evidence is strong, but it is observational. An A/B test is what would prove it."

### 3.4 Machine learning

#### Classification

- **Meaning:** Predicting which of two or more groups something belongs to.
- **Why it matters:** Many business questions are yes or no.
- **In CXPulse:** Late or not late at checkout. Negative review or not at the delivery date.
- **In an interview:** "It is a yes-or-no prediction, but I use the score to rank orders."

#### Logistic regression

- **Meaning:** A model that turns a weighted sum of facts into a probability between 0 and 1.
- **Why it matters:** It is simple, fast and explainable.
- **In CXPulse:** It is used twice: to adjust gaps in root cause analysis, and as the chosen delivery-risk model.
- **In an interview:** "I used it for two different jobs: once to explain, once to predict."

Log-odds = b0 + b1·x1 + b2·x2 + …. An odds ratio of 1 means no link.

#### Random forest

- **Meaning:** Many decision trees, each trained on a random part of the data. Their votes are averaged.
- **Why it matters:** It finds curves and combinations without being told.
- **In CXPulse:** It was tested with 300 trees and was not chosen: 0.661 on validation and 0.578 on test.
- **In an interview:** "I tried it as a candidate. It fitted the older pattern and did not hold up later."

LightGBM also uses trees, but builds each new one to correct the earlier ones.

#### ROC-AUC

- **Meaning:** The chance that a random late order gets a higher score than a random on-time order. 0.5 is guessing and 1.0 is perfect.
- **Why it matters:** It measures ranking quality without choosing a cut-off.
- **In CXPulse:** 0.696 on May-August 2018 orders, with an interval of 0.682 to 0.710.
- **In an interview:** "About 70% of the time, the model ranks a late order above an on-time one."

#### PR-AUC

- **Meaning:** A summary of precision and recall across all cut-offs. Its baseline is the share of positives.
- **Why it matters:** It is stricter than ROC-AUC when positives are rare.
- **In CXPulse:** 0.095, against a baseline of 0.044. LightGBM had a better PR-AUC on validation, which the model card states.
- **In an interview:** "With 4% late orders, PR-AUC shows more clearly how hard the problem is."

#### Precision

- **Meaning:** Of the orders you flagged, the share that really were late.
- **Why it matters:** It tells you how much effort is wasted.
- **In CXPulse:** 286 of 2,535 flagged orders were late: 11.3%.
- **In an interview:** "Nine of ten flagged orders are fine. So the action must be cheap and harmless."

Precision = true positives / all flagged.

#### Recall

- **Meaning:** Of all late orders, the share that you flagged.
- **Why it matters:** It tells you how much of the problem you reach.
- **In CXPulse:** 286 of 1,115 late orders: 25.7%. A random 10% would find 10%.
- **In an interview:** "Checking 10% of orders finds 26% of the problem, which is 2.6 times better than random."

Recall = true positives / all actual positives.

#### F1-score

- **Meaning:** One number that balances precision and recall. It is low if either one is low.
- **Why it matters:** It is useful when both matter equally.
- **In CXPulse:** 0.157 for the top 10%. It is reported, but the decision uses precision and recall separately.
- **In an interview:** "F1 treats both errors as equal. In business they rarely are, so I look at both."

F1 = 2 × precision × recall / (precision + recall) = 2 × 0.113 × 0.257 / 0.370 = 0.157.

#### Class imbalance

- **Meaning:** One outcome is much rarer than the other.
- **Why it matters:** A model can be 96% accurate by always saying "on time" and still be useless.
- **In CXPulse:** Only 4.4% of test orders were late. Balanced weights were tested and rejected: ROC-AUC fell from 0.731 to 0.708.
- **In an interview:** "I never quoted accuracy. I tested re-weighting, and it made the model worse."

#### Calibration

- **Meaning:** Whether predicted probabilities match reality. If the model says 20%, about 20% should happen.
- **Why it matters:** You need it to calculate expected costs.
- **In CXPulse:** It is poor: 13.6% predicted against 4.4% actual in the test months. Two corrections were tested, and neither won on the months used to choose.
- **In an interview:** "The ranking works, but the probabilities run three times too high. So I use rank only."

#### Data leakage

- **Meaning:** The model learns from information it would not have in real use.
- **Why it matters:** It gives excellent test scores and fails in production.
- **In CXPulse:** Seller history counts an order only from the day its outcome was known. During development, a second leak was found in the recovery model and fixed.
- **In an interview:** "I ask of every feature: would I know this at the moment of prediction?"

#### Temporal validation

- **Meaning:** Training on the past and testing on the future.
- **Why it matters:** A random split lets the model peek at the same weeks it is tested on.
- **In CXPulse:** Train before March 2018, choose on March-April, test on May-August. A backtest repeats this for 14 months.
- **In an interview:** "In use, the model predicts next month. So I tested it that way."

#### Feature importance

- **Meaning:** How much the model depends on each input.
- **Why it matters:** It helps to check that the model is sensible.
- **In CXPulse:** Shuffling "days promised" lowers ROC-AUC by 0.17. The next feature lowers it by 0.02.
- **In an interview:** "The promise itself is the main driver. So the promise is also a lever. But importance is not causation."

#### Threshold selection

- **Meaning:** Choosing the score above which you act.
- **Why it matters:** It turns a score into a decision.
- **In CXPulse:** The best F1 cut-off on validation would flag 60% of later orders. So the policy is "the riskiest 10%".
- **In an interview:** "A fixed cut-off broke when the late rate fell. A fixed share keeps the workload stable."

#### Baseline model

- **Meaning:** The simplest reasonable method, used for comparison.
- **Why it matters:** Without it you cannot say whether the model adds anything.
- **In CXPulse:** Delivery risk: ranking by the state's recent late rate gives 0.503. Service recovery: a three-step rule finds 39.7% of negative reviews.
- **In an interview:** "I always ask what a simple rule would achieve. In one case the rule won."

#### Model comparison

- **Meaning:** Testing candidates on the same data with a rule fixed in advance.
- **Why it matters:** It prevents choosing the answer you like.
- **In CXPulse:** Three models were compared on validation ROC-AUC. The simplest one won.
- **In an interview:** "I chose on validation, not on test. Otherwise the test score would be flattering."

#### Explainability

- **Meaning:** Being able to say why the model gave a score.
- **Why it matters:** People do not act on a score that they cannot question.
- **In CXPulse:** "Explain one order" shows how much each fact raised or lowered the risk. For logistic regression these parts add up exactly.
- **In an interview:** "I can show the contribution of each input for any order. That is one reason I like the simple model."

### 3.5 Experimentation

CXPulse **designs** experiments. None has been run.

#### A/B testing

- **Meaning:** Splitting cases at random into two groups, changing one thing for one group, and comparing results.
- **Why it matters:** Random assignment makes the groups alike, so the difference is caused by the change.
- **In CXPulse:** Six designs, from a delay alert to a second carrier.
- **In an interview:** "Randomisation is what turns a correlation into a causal result."

#### Control group

- **Meaning:** The group that gets the current process.
- **Why it matters:** It shows what would have happened anyway.
- **In CXPulse:** For the delay alert: late customers who find out alone, as today.
- **In an interview:** "Late rates fell from 10% to 4% in 2018 without my doing anything. Without a control group I could have claimed that."

#### Treatment group

- **Meaning:** The group that gets the change.
- **Why it matters:** It should differ from control in one way only.
- **In CXPulse:** Customers who get a same-day message with a reason and a new date.
- **In an interview:** "If I change two things at once, I cannot tell which one worked."

#### Sample size

- **Meaning:** How many cases you need to see an effect reliably.
- **Why it matters:** Too few gives no answer. Too many wastes time.
- **In CXPulse:** The delay alert needs 258 orders in each group. The formula is in `stats.sample_size`.
- **In an interview:** "It depends on the baseline, the smallest effect I care about, the power and the significance level."

n per group ≈ (1.96 + 0.84)² × [p1(1 − p1) + p2(1 − p2)] / (p1 − p2)². With p1 = 61.2% and p2 = 49.0%, this gives about 255. The code uses a slightly more exact version: 258.

#### Statistical power

- **Meaning:** The chance that a test detects a real effect of the chosen size.
- **Why it matters:** Low power means a real improvement is often missed.
- **In CXPulse:** 80% by default. The page also offers 70% and 90%.
- **In an interview:** "80% power means I accept a one-in-five chance of missing a real effect of that size."

#### Minimum detectable effect

- **Meaning:** The smallest change that the test can reliably find.
- **Why it matters:** It should be the smallest change worth paying for.
- **In CXPulse:** 20% relative by default. In 26 weeks, the lane test could only detect about 26%.
- **In an interview:** "I ask the business: what is the smallest improvement that would justify the cost?"

#### Primary KPI

- **Meaning:** The one metric that decides the test.
- **Why it matters:** Choosing it afterwards is a way to fool yourself.
- **In CXPulse:** Negative review rate among eligible orders, for the delay alert.
- **In an interview:** "I name one primary KPI before the test starts."

#### Guardrail metrics in a test

- **Meaning:** Metrics that must stay safe during the test.
- **Why it matters:** A win that breaks something else is not a win.
- **In CXPulse:** For the second carrier: damage rate, freight cost and slowest transit times.
- **In an interview:** "I agree in advance on what would make us stop."

#### Experiment duration

- **Meaning:** How long the test must run: time to enrol, plus time for outcomes to arrive.
- **Why it matters:** Stopping early because the result looks good creates false wins.
- **In CXPulse:** Delay alert: 5 weeks to enrol and 3 weeks for reviews to arrive.
- **In an interview:** "I fix the duration in advance and do not stop at the first good day."

Weeks = 516 orders / 122 eligible orders a week = 4.2, rounded up to 5.

#### False positives and false negatives

- **Meaning:** A false positive says there is an effect when there is none. A false negative misses a real one.
- **Why it matters:** They have different costs.
- **In CXPulse:** Tests allow 5% false positives and 20% false negatives. In the delivery model, 2,249 flagged orders were false positives and 829 late orders were missed.
- **In an interview:** "I ask which mistake costs more. A needless message is cheap. A needless second carrier is not."

### 3.6 Engineering

#### Python

- **Meaning:** A general programming language with strong data tools.
- **Why it matters:** One language covers download, statistics, models and the app.
- **In CXPulse:** All modules in `src/cxpulse/` and the dashboard.
- **In an interview:** "Python runs the pipeline, and SQL does the heavy data work inside it."

#### pandas

- **Meaning:** A Python library for tables.
- **Why it matters:** It filters and groups data quickly in memory.
- **In CXPulse:** `kpis.compute` takes any filtered table and returns the KPIs.
- **In an interview:** "SQL builds the tables. pandas recalculates KPIs when a user changes a filter."

#### NumPy

- **Meaning:** A Python library for fast calculations on lists of numbers.
- **Why it matters:** pandas and scikit-learn are built on it.
- **In CXPulse:** Used for confidence intervals, bootstrap resampling and the scoring simulation with 2,000 random weightings.
- **In an interview:** "It lets me calculate on whole columns without loops."

#### Streamlit

- **Meaning:** A library that turns Python scripts into web apps.
- **Why it matters:** An analyst can publish a tool without web development.
- **In CXPulse:** All 11 pages. Each click reruns the page script.
- **In an interview:** "It was fast to build and share. For thousands of users I would use a BI tool or a proper web app."

#### Plotly

- **Meaning:** A library for interactive charts.
- **Why it matters:** Hovering shows exact values and sample sizes.
- **In CXPulse:** Every chart, including the journey diagram and the heatmaps.
- **In an interview:** "I put the number of orders in each tooltip, so that nobody trusts a tiny group."

#### scikit-learn

- **Meaning:** A library of machine-learning models and metrics.
- **Why it matters:** It gives tested tools with one common pattern.
- **In CXPulse:** Logistic regression, random forest and all metrics. LightGBM is a separate library.
- **In an interview:** "I keep filling, scaling and modelling in one pipeline, so nothing is learned from test data."

#### Database and SQL layer

- **Meaning:** The part that stores and shapes data.
- **Why it matters:** Business rules live in one readable place.
- **In CXPulse:** DuckDB, with 4 build files and 19 analysis files.
- **In an interview:** "DuckDB needs no server and is fast for summaries. For a team with constant updates I would use a warehouse."

#### Modular architecture

- **Meaning:** Splitting code into parts with one job each.
- **Why it matters:** You can test and change one part without breaking others.
- **In CXPulse:** No analysis module imports Streamlit, so all calculations are tested without the dashboard.
- **In an interview:** "The dashboard only displays. The calculations live in modules that I can test alone."

#### API (not used)

- **Meaning:** A way for programs to ask each other for data or actions.
- **Why it matters:** It is how live systems connect.
- **In CXPulse:** CXPulse calls no web API and offers none. It downloads public files and reads local ones.
- **In an interview:** "There is no API in this version. In a company I would read from the warehouse, and expose the risk score through an API only if checkout needed it."

#### Unit testing

- **Meaning:** Checking one small part with a known answer.
- **Why it matters:** It finds the exact place that broke.
- **In CXPulse:** A simulator test calculates avoided reviews by hand and compares.
- **In an interview:** "I work out a small case on paper and check that the code agrees."

#### Integration testing

- **Meaning:** Checking that parts work together.
- **Why it matters:** Each part can be right while the whole is wrong.
- **In CXPulse:** SQL and Python must give the same KPIs. Every page is run with filters and empty selections.
- **In an interview:** "My most useful test compares two independent versions of the same KPI."

#### pytest

- **Meaning:** The Python tool that finds and runs tests.
- **Why it matters:** One command checks everything.
- **In CXPulse:** `python -m pytest` runs the full suite. The latest count is in [TEST_RESULTS.md](TEST_RESULTS.md).
- **In an interview:** "I run it before every change is merged."

#### Git

- **Meaning:** A tool that records every version of the code.
- **Why it matters:** You can see who changed what, and go back.
- **In CXPulse:** Work happens on branches and reaches `main` through pull requests.
- **In an interview:** "The main branch stays deployable. Changes arrive through reviewed branches."

#### GitHub Actions

- **Meaning:** A service that runs tasks automatically when code changes.
- **Why it matters:** Checks do not depend on memory.
- **In CXPulse:** `.github/workflows/tests.yml` installs everything, rebuilds from raw data and runs all tests.
- **In an interview:** "It proves that the project works on a clean machine, not only on mine."

#### Continuous integration

- **Meaning:** Testing every change automatically before it joins the main version.
- **Why it matters:** Problems are found while they are small.
- **In CXPulse:** A pull request shows a green or red check before the merge.
- **In an interview:** "CI answers one question before each merge: did this break anything?"

#### Deployment

- **Meaning:** Making the software available to users.
- **Why it matters:** An analysis that nobody can open has no impact.
- **In CXPulse:** A merge to `main` updates the live app on Streamlit Community Cloud.
- **In an interview:** "After one deploy, four pages failed because the server kept old data in memory. I reproduced it, fixed it, and added a test. It taught me to check the live app, not only the tests."

#### Caching

- **Meaning:** Keeping a result so that you do not calculate it twice.
- **Why it matters:** It makes pages fast, but it can serve old data.
- **In CXPulse:** `st.cache_resource` shares one copy of each table. `app/refresh.py` clears the cache when files change.
- **In an interview:** "Caching is easy. Knowing when to clear it is the hard part, and I learned that from a real failure."

---

## 4. Every dashboard page

"Follows the filters" means that the page recalculates when you change date, state or category.

### Monitor

#### Executive intelligence

- **Business question:** What changed, who caused it, and what is unusual?
- **Data:** All orders. Follows the filters, except the action list.
- **Calculations:** Eight headline KPIs, a significance test for each KPI change, a split of the change by segment, and weekly limits based on the previous eight weeks.
- **Charts:** Orange bars show segments that made the KPI worse, and blue bars show those that improved it. Orange dots mark unusual weeks. The paired bars compare a group's share of orders with its share of negative reviews.
- **Insight:** Late and undelivered orders are 9.6% of orders and 42.8% of negative reviews. In August 2018 São Paulo drove 92% of the rise in lateness.
- **Manager's action:** Ask the São Paulo logistics owner for a cause and a date, in place of asking everyone.

#### Customer journey

- **Business question:** Where does friction start, and how does it build up?
- **Data:** Timestamps for payment, seller handoff and delivery. Follows the filters.
- **Calculations:** Median and 90th percentile time per stage, orders reaching each step, and the negative rate with and without each of five frictions.
- **Charts:** The funnel shows how many orders reach each step. The friction ladder shows the negative rate by number of frictions. The flow diagram shows paths from dispatch to review. A wider band means more orders.
- **Insight:** A long transit has 28% negative reviews, but only 12% if the order still arrived on time. The broken promise does most of the damage.
- **Manager's action:** Protect the promised date first. Pure speed comes second.

#### Customer experience

- **Business question:** Who is unhappy, and about which categories?
- **Data:** Reviewed orders. Follows the filters.
- **Calculations:** Share of each star rating, negative reviews by month, and negative rate by category and order value. One option keeps only on-time, single-seller orders.
- **Charts:** Orange bars mark 1 and 2 stars. The category chart ranks the worst twelve.
- **Insight:** Office furniture has 17.9% negative reviews even when delivery was perfect. The average for such orders is 8.7%.
- **Manager's action:** Give the category manager the comments, and correct size, material and assembly information.

#### Delivery and operations

- **Business question:** Where are the delays, and who is involved?
- **Data:** Delivered orders, lanes and sellers. The lane and seller tables use the full dataset.
- **Calculations:** Days against the promise, who lost the time, late rate by state with intervals, excess late orders by lane, and seller tiers.
- **Charts:** The arrival chart shows early orders on the left and late ones on the right. Orange states are reliably worse than average.
- **Insight:** 72% of late orders left the seller on time. São Paulo to Rio de Janeiro has 1,152 late orders. The typical order arrives 12 days early, so promises already carry a large buffer.
- **Manager's action:** Review the carrier on that lane, and set promised dates lane by lane.

### Diagnose

#### Root cause analysis

- **Business question:** What is linked to bad reviews, and what ranks first?
- **Data:** All orders, with review and delivery facts. The ranking and the regression use the full dataset.
- **Calculations:** Raw and adjusted gaps, a priority score, and rank correlations.
- **Charts:** The days-late chart shows the jump after day 2. The effect chart compares the raw gap with the adjusted one. If a bar shrinks after adjustment, another factor explained part of it.
- **Insight:** Late delivery keeps its 53-point gap. A missed seller deadline falls from 12 points to 3.
- **Manager's action:** Put resources on lateness, and do not treat every correlation as a cause.

#### Investigation

- **Business question:** Which segment is behind a KPI, and what is behind that segment?
- **Data:** All orders. The drill-down follows the filters. The other panels use the full dataset.
- **Calculations:** Each segment against all others, with corrected significance. Pairs of factors found on early orders and checked on later ones. Actual against expected negative reviews for each seller.
- **Charts:** In the seller chart, the dotted line at 1 means "as expected". Orange dots are reliably worse. In the Pareto chart, compare the two curves: a gap between them means more than size.
- **Insight:** 24 of 619 sellers are reliably worse than expected. Bahia was above the network late rate in 18 of 19 months, all in one run.
- **Manager's action:** Start seller reviews with the 24. Treat Bahia as a structural problem, not a bad month.

#### Customer intelligence

- **Business question:** Who are the customers, what do they experience, and do they return?
- **Data:** Customers identified by `customer_unique_id`. Most panels use the full dataset.
- **Calculations:** RFM segments, monthly cohorts, a 180-day return comparison, and spend by tenth of customers.
- **Charts:** In the cohort heatmap, rows are the month of the first order and columns are months since. Blank cells are months that are not fully in the data.
- **Insight:** "New, high value" customers are 11% of customers and 30% of spend, and have the highest negative rate, 18.3%.
- **Manager's action:** Protect the first order of high-value new customers.

### Predict and decide

#### Delivery risk

- **Business question:** Which orders are likely to be late, and is acting on the score worth it?
- **Data:** 25,352 test orders from May to August 2018. Does not follow the filters.
- **Calculations:** Model scores, ranking quality, a monthly backtest, and a break-even calculation that needs no money values.
- **Charts:** The gain curve shows how many late orders you find by checking the riskiest share. The further above the diagonal, the better. The decile chart compares predicted with actual.
- **Insight:** The riskiest 10% hold 26% of late orders. If an action saves 30% of them, preventing one late delivery must be worth about 30 times the cost of one action.
- **Manager's action:** Pilot a cheap action with a control group. For service recovery, use the simple rule.

#### Decision simulator

- **Business question:** What could change if we fixed specific problems?
- **Data:** Counts and gaps from the current selection. Follows the filters.
- **Calculations:** Avoided negatives = orders fixed × gap × share assumed causal. Levers are combined so that no order is counted twice.
- **Charts:** The bar chart shows which lever avoids most negatives. The sensitivity chart shows which assumption matters most.
- **Insight:** The Moderate preset lowers the late rate from 6.8% to 4.7% and avoids 1,568 negative reviews. 680 of those come from a direct assumption about service recovery. Half that causal share gives 1,146.
- **Manager's action:** Compare options at equal effort, and test the assumption that matters most. This is a scenario, not a forecast.

#### Experiment design

- **Business question:** How would we prove that an action works, and how long would it take?
- **Data:** Baselines and weekly volumes from March to August 2018. The filters do not apply.
- **Calculations:** Sample size, duration, the smallest detectable effect, and a reader for finished tests.
- **Charts:** The curve shows how the smallest detectable improvement shrinks as the test runs longer.
- **Insight:** Two of six tests are practical as designed: the delay alert (516 orders) and the stalled-order queue (228 orders).
- **Manager's action:** Approve the delay alert test first.

### Act

#### Action centre

- **Business question:** What should each team do first?
- **Data:** All findings. The filters do not apply.
- **Calculations:** A score from impact (counted twice), scale, urgency and actionability. The first three are measured. Actionability is a judgement with a reason.
- **Charts:** The matrix shows impact against ease of action. Larger bubbles affect more orders.
- **Insight:** Three P1 actions: late orders, weak sellers and stalled orders.
- **Manager's action:** Assign the three P1 actions to their owners, and download the executive report.

---

## 5. The metrics

> These figures describe Olist's public data from 2016-2018. They are **not Myntra's performance**. Country, period, carriers, products and customers all differ. Never say "Myntra's late rate is 6.8%". Say "in the Olist data".

### Headline KPIs

| Metric | Numerator / denominator | Value | How to read it |
|---|---|---|---|
| Orders | Count of `order_id` | 99,441 | All statuses, including cancelled |
| Average review score | 403,216 stars / 98,673 reviewed orders | 4.09 | Looks healthy, and hides a polarised spread |
| Negative review rate | 14,494 / 98,673 reviewed orders | 14.7% | About one reviewed order in seven |
| On-time delivery | 89,936 / 96,470 delivered orders | 93.2% | Leaves out orders that never arrived |
| Late delivery | 6,534 / 96,470 delivered orders | 6.8% | The two rates add up to 100% |
| Average delay | Days late, summed / 6,534 late orders | 10.6 days | The median is 7, so a few very long delays pull it up |
| Cancellation | 1,234 / 99,441 orders | 1.2% | Status canceled or unavailable |
| Non-delivery | 2,971 / 99,441 orders | 3.0% | Includes cancelled **and** stuck orders |
| Repeat purchase | 2,997 / 96,096 customers | 3.1% | Counts people, not orders |
| Freight share | R$2,256,599 / R$13,591,644 | 16.6% | Total over total, not an average of ratios |

**Limits**

- **Reviews:** 0.8% of orders have none, and late orders lack one more often. This is a satisfaction proxy, not CSAT or NPS.
- **On-time rate:** it judges the promise, not the speed. A longer promise improves it without a faster delivery.
- **Non-delivery:** some "shipped" orders may have arrived without a recorded date.
- **Repeat purchase:** recent customers had less time to return.

### Customer journey

| Measure | Numerator / denominator | Value |
|---|---|---|
| Orders reaching delivery | 96,470 / 99,441 placed | 97.0% |
| Delivered on time, of all placed | 89,936 / 99,441 placed | 90.4% |
| Late orders that left the seller on time | 4,719 / 6,533 late orders with all timestamps | 72% |
| Negative with no friction | Negative / 58,053 reviewed deliveries | 8% |
| Negative with three or more frictions | Negative / 2,190 reviewed deliveries | 59% |

Note the two "on time" figures. 93.2% is out of delivered orders. 90.4% is out of all orders placed. Both are correct, because they answer different questions.

### Sellers

| Measure | Meaning | Value |
|---|---|---|
| Watchlist | 30+ orders, and the whole 95% interval of the negative rate is above average | 67 sellers |
| Dispatch risk | Same test, on missed shipping limits | 86 sellers |
| Worse than expected | Actual negatives reliably above those expected for the same order mix | 24 of 619 |
| Watchlist sellers within the expected range | | 43 of 66 |

**Limit:** the benchmark adjusts for order mix only. Price, stock and product quality are not in the data.

### Delivery-risk model (May-August 2018)

| Measure | Numerator / denominator | Value |
|---|---|---|
| ROC-AUC | Late-order and on-time-order pairs ranked correctly | 0.696 |
| Precision, top 10% | 286 late / 2,535 flagged | 11.3% |
| Recall, top 10% | 286 found / 1,115 late | 25.7% |
| Lift | 25.7% / 10% | 2.6 times random |
| Monthly ROC-AUC, 14 months | | 0.61 to 0.77 |

### Service recovery: model against rule

| Measure | LightGBM | Simple rule |
|---|---|---|
| ROC-AUC | 0.745 | 0.698 |
| Negative reviews found in the top 10% | 40.5% | 39.7% |
| Precision, top 10% | 46.0% | 45.0% |

The difference in negative reviews found is 0.8 points (95% interval 0.1 to 1.8). It is real but too small to pay for a model, so the recommendation is the rule.

### Experiment sizes

These assume a 20% relative improvement, 80% power and 5% significance.

| Test | Baseline | Orders needed | Enrolment |
|---|---|---|---|
| Delay alert | 61.2% negative | 516 | 5 weeks |
| Stalled-order queue | 81.6% negative | 228 | 16 weeks |
| Per-parcel dates | 46.8% negative | 874 | 37 weeks |
| Risk-based carrier check | 11.3% late | 5,624 | 39 weeks |
| Second carrier, São Paulo to Rio | 12.0% late | 5,268 | 47 weeks |
| Seller plan | 14.9% late handoffs | 116,482 | 320 weeks |

**How to read it:** high baselines need few orders. Rare outcomes need many. Tests by seller need about 28 times more, because orders from one seller are alike.

---

## 6. Interview questions and answers

Answers are short on purpose. **Follow-up** lines are what an experienced interviewer may ask next.

### Project overview

**1. Tell me about this project.**\
Use the 60-second version in [part 2](#2-your-short-explanations).

**2. What was your most important finding?**\
Late and undelivered orders are 9.6% of orders and 42.8% of negative reviews. It tells the team to fix reliability before anything else.\
**Follow-up: Is that not obvious?** The direction is. The size is not, and neither is the timing: 25% negative at 1-2 days late, 61% at 3-6 days. That gives a deadline for action.

**3. If you could do only one thing, what would it be?**\
Act on the promised date. Tell the customer, give a new date and escalate within 48 hours. The message uses data the company already holds, and it can be tested with about 516 orders.

**4. Which common belief turned out to be wrong?**\
That high freight cost drives bad reviews. After adjustment, the most freight-heavy fifth of orders is only 1 point worse.

**5. Did you use AI tools to build this?**\
Yes, AI assistance helped to write code and documents. The definitions, choices and limits are ones I can explain and defend. Pick any number, and I will show you where it comes from.\
**Follow-up: Then what did you learn?** Name one decision that you can defend in depth, such as the late-delivery definition or the choice of the rule over the model.

### The Business Analyst role

**6. What does a business analyst in a CE team do?**\
Turns customer problems into measured questions, finds the cause, recommends an action that a team can own, and checks whether it worked.

**7. A stakeholder says "customers are unhappy, fix it". What do you do first?**\
I clarify. Which customers, since when, and measured how? Then I agree on one KPI and its definition. Only then do I open the data.

**8. Two teams report different late rates. How do you resolve it?**\
I compare definitions before numbers: numerator, denominator, date field and time zone. In CXPulse, comparing timestamps gives 8.1% and comparing calendar days gives 6.8%, from the same data. Then I get one definition agreed in writing.

**9. How do you present bad news to a manager?**\
I lead with the finding and its size, then the likely reason, one recommendation, and what I do not know. I bring the evidence but do not start with it.

**10. How did you prioritise seven recommendations?**\
With a published score: impact counted twice, then scale, urgency and actionability. Impact, scale and urgency are measured. Actionability is my judgement, with the reason shown so that others can challenge it.\
**Follow-up: What if I disagree with your weights?** I would change them with you. For the separate problem ranking, I tested 2,000 random weightings. Late delivery came first in 67% of them, more than any other problem.

### SQL

**11. How did you avoid duplicated rows in joins?**\
I aggregated items, payments and reviews to one row per order before joining. Joining items directly to payments would inflate item value from R$13.6 million to R$14.2 million, about 4.5%. A check confirms that totals match.

**12. How do you keep the latest record per group?**\
`ROW_NUMBER` partitioned by the group and sorted newest first, then keep row 1. I used it for reviews, because 551 rows were extra.\
**Follow-up: Why not `MAX(date)`?** It gives the date, not the other columns. I would need to join back, and ties would return two rows.

**13. Find the seller with the highest sales in each state.**

```sql
WITH s AS (
    SELECT seller_state, seller_id, SUM(item_value) AS sales
    FROM mart_order_sellers
    GROUP BY seller_state, seller_id
),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY seller_state ORDER BY sales DESC) AS rn
    FROM s
)
SELECT seller_state, seller_id, sales FROM ranked WHERE rn = 1 ORDER BY sales DESC;
```

**Follow-up: What if two sellers tie?** `ROW_NUMBER` picks one. Use `RANK` to keep both.

**14. Which customers returned within 180 days of their first order?**

```sql
WITH firsts AS (
    SELECT customer_unique_id, purchased_at
    FROM mart_orders
    WHERE customer_order_no = 1 AND purchased_at < '2018-03-01'
)
SELECT COUNT(*) AS customers,
       AVG(EXISTS (
           SELECT 1 FROM mart_orders o
           WHERE o.customer_unique_id = f.customer_unique_id
             AND o.purchased_at >  f.purchased_at + INTERVAL 1 DAY
             AND o.purchased_at <= f.purchased_at + INTERVAL 180 DAY
       )::INT) AS return_rate
FROM firsts f;
```

**Follow-up: Why stop at 1 March 2018?** Everyone needs the same 180 days. Later customers had less time, which would make them look less loyal.

**15. Build a Pareto table of sellers by negative reviews.**

```sql
WITH s AS (
    SELECT seller_id, COUNT(*) AS orders, SUM(is_negative::INT) AS negatives
    FROM mart_order_sellers
    GROUP BY seller_id
)
SELECT seller_id, negatives,
       SUM(negatives) OVER (ORDER BY negatives DESC, seller_id ROWS UNBOUNDED PRECEDING) * 1.0
           / SUM(negatives) OVER () AS cumulative_share
FROM s
ORDER BY negatives DESC, seller_id
LIMIT 20;
```

**16. Compare each week with its previous eight weeks.**

```sql
WITH w AS (
    SELECT DATE_TRUNC('week', purchased_at) AS week, AVG(is_late::INT) AS late_rate
    FROM mart_orders
    WHERE purchased_at >= '2017-01-02' AND purchased_at < '2018-08-27'
    GROUP BY 1
)
SELECT week, late_rate,
       AVG(late_rate) OVER (ORDER BY week ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS baseline
FROM w
ORDER BY week;
```

The window stops before the current week. Otherwise a bad week would raise its own baseline.

**17. Find the longest run of bad months for each state.**\
This is the "gaps and islands" pattern. Number all months, then number only the bad months. The difference stays the same while bad months are consecutive, so it identifies each run.

```sql
WITH m AS (
    SELECT customer_state, purchase_month, AVG(is_late::INT) AS rate
    FROM mart_orders
    WHERE is_delivered AND purchased_at >= '2017-01-01' AND purchased_at < '2018-09-01'
    GROUP BY 1, 2 HAVING COUNT(*) >= 30
),
net AS (
    SELECT purchase_month, AVG(is_late::INT) AS network_rate
    FROM mart_orders WHERE is_delivered GROUP BY 1
),
f AS (
    SELECT customer_state, rate > network_rate AS bad,
           ROW_NUMBER() OVER (PARTITION BY customer_state ORDER BY purchase_month)
         - ROW_NUMBER() OVER (PARTITION BY customer_state, rate > network_rate ORDER BY purchase_month) AS run_id
    FROM m JOIN net USING (purchase_month)
)
SELECT customer_state, MAX(n) AS longest_run
FROM (SELECT customer_state, run_id, COUNT(*) AS n FROM f WHERE bad GROUP BY 1, 2) runs
GROUP BY customer_state
ORDER BY longest_run DESC;
```

Bahia has the longest run, at 18 months.

**18. How would you speed up a slow query?**\
Read the query plan first. Filter early, select only needed columns, aggregate before joining, and avoid functions on filtered columns. On a server database I would then check indexes or partitions. I did not need to tune indexes here.

**19. What is the difference between `WHERE` and `HAVING`, and between `COUNT(*)` and `COUNT(column)`?**\
`WHERE` filters rows before grouping, and `HAVING` filters groups after it. `COUNT(*)` counts all rows, and `COUNT(column)` skips empty values. My late rate depends on that: undelivered orders have an empty late flag.

### Statistics

**20. Does late delivery cause bad reviews?**\
I cannot prove it from this data. The case is strong: the gap is large, survives adjustment and grows with delay. But carrier quality or stock problems could affect both, so I would confirm it with an experiment.\
**Follow-up: Your regression has controls. Is that not enough?** It only controls for what I measured. It cannot remove something that is not in the data.

**21. Explain a p-value to a manager.**\
"If nothing had really changed, a gap this large would appear about 3 times in 100." I would then talk about the size of the change, because a tiny change can have a tiny p-value.

**22. You test hundreds of segments. How do you avoid false alarms?**\
At 5% significance, 100 harmless segments give about 5 false alarms. I use the Benjamini-Hochberg method, which limits the share of false alarms among those flagged. For pairs of factors I also checked them on later orders: 43 of 63 held up.

**23. The KPI moved. How do you find what drove it?**\
I split the change by segment into a rate effect and a mix effect. For August 2018, São Paulo customers explain 92% of the rise in lateness with 50% of orders, and it was a real change inside regions, not a shift in volume.

**24. A seller has twice the average negative rate. Is it a bad seller?**\
Not necessarily. It may sell difficult categories to remote regions. I estimate what an average seller would get on the same orders and compare. 43 of 66 watchlist sellers were within the expected range.

**25. You chose sellers for bad reviews and then showed that they have bad reviews. Is that circular?**\
It would be, so I tested it. Sellers flagged on orders before February 2018 had 22.7% negative reviews afterwards, against 14.6% for other rated sellers.

**26. Why use a median for delivery time?**\
A few parcels take months. The median shows the typical customer, and the 90th percentile shows the bad experience. I report both.

**27. What does the seller handoff result teach you?**\
Its raw gap is 12 points and its adjusted gap is 3. Lateness sits between the two: a late handoff causes delay, and delay hurts the review. So 3 points is the part *not* explained by lateness. It is not the full effect of a late handoff.

### Customer experience

**28. Why is the review score not CSAT or NPS?**\
CSAT asks how satisfied someone was with a specific interaction. NPS asks how likely they are to recommend. An order review has its own timing and response bias, so I call it a satisfaction proxy.

**29. What hidden bias is in the reviews of late orders?**\
For 90% of orders 3-6 days late, the review was requested before the parcel arrived. Those customers rate the wait, not the product.\
**Follow-up: So just send the request later?** That would be better for product feedback. But it could also hide the delay problem, so I would track delay complaints separately.

**30. Would you warn customers early if it might cause more complaints?**\
I would test it. Without a message, 61% of these customers already leave a bad review. Guardrails are contacts, cancellations and review response. Review timing must be the same in both groups, or I would be measuring timing.

**31. Do bad experiences reduce repeat purchases?**\
This data shows no reliable link. 1.65% returned after a late first order, against 2.02% otherwise, and the interval of the adjusted odds ratio includes 1. So few customers return that a modest effect would be missed. I would not assume the same for Myntra.

**32. Which customers would you protect first?**\
New, high-value ones. They are 11% of customers and 30% of spend, and have the highest negative rate, 18.3%.

### E-commerce operations

**33. Who is responsible for late orders, sellers or logistics?**\
Mostly transit. 72% of late orders were handed over on time, and their median transit was 29 days against 7. A missed handoff still matters: 21% of those orders ended up late.

**34. Why is one lane so late?**\
São Paulo to Rio has a 14.1% late rate at a median 383 km. A longer lane, to Minas Gerais, has 5.3%. So distance is not the reason. It could be the carrier, the last mile or the promised date. The data has no carrier names, so I would ask for them next.

**35. Longer promised dates reduce lateness. Why not just promise later?**\
It improves the KPI and not the experience. Orders promised in over 35 days already have 17% negative reviews, against 12% for those promised within 14. A slower promise could also lower conversion, which this data cannot show.

**36. Why is the cancellation rate misleading?**\
It is 1.2%, but 3.0% of orders never arrive. More than half of those are stuck in another status. Nobody sees them if the report shows only cancellations.

### Machine learning

**37. How does your delivery-risk model work?**\
At checkout it reads 19 facts, such as days promised, distance and the state's recent late rate. Logistic regression turns them into a score. I use the score to rank orders and act on the top 10%.

**38. How did you prevent leakage?**\
I used only facts known at checkout. A past order joins a seller's history only once its outcome was known. A test recounts that history with a second method.

**39. Tell me about a mistake you found.**\
In the recovery model, each seller's past negative rate left out only the order's own review. That let the tree model work backwards to the answer in training. It scored 0.71 on validation. With rates learned from separate groups of rows, it reached 0.84. A test now guards against it.

**40. Why did a simple model beat LightGBM?**\
Monthly late rates ranged from 1% to 19%. The likely reason is that the tree models fitted patterns from the hard months that did not repeat. LightGBM did have a better PR-AUC on validation, so I say that openly.\
**Follow-up: How do you know it was not luck?** I retrained every month for 14 months. The simple model won in 12.

**41. An AUC of 0.70 is not high. Is it useful?**\
For ranking, yes: the riskiest tenth holds 26% of late orders. For costly actions, no: only 11% of flagged orders are late. Carrier, holiday and stock data would help most.

**42. Why not report accuracy?**\
Only 4.4% of test orders were late. A model that always says "on time" would be about 96% accurate and find nothing.

**43. You built a model and then recommended a rule. Why?**\
For choosing whom to contact, the model finds 40.5% of negative reviews in the top 10%. The rule finds 39.7%: overdue orders first, then several sellers, then several items. Less than one point does not pay for running a model.

**44. How would you monitor the model in production?**\
Monthly ROC-AUC, late orders found in the top 10%, and predicted against actual rates. I would also check who gets flagged, by region and seller size. A holdout group shows whether the action still works.

### Experimentation

**45. How would you test the delay alert?**\
Randomly assign orders that miss their date to an alert or to the current process. The primary KPI is the negative review rate. Guardrails are contacts, cancellations and review response. I need 258 orders in each group, which takes about 5 weeks to enrol and 3 more for reviews to arrive.

**46. The test shows a significant improvement after four days. Do you stop?**\
No. Checking daily and stopping at the first good result raises false positives. I keep the planned size, unless a guardrail shows harm.

**47. What do you check before reading the result?**\
That the split is really 50/50. If it is not, the assignment is broken and I do not trust the result. Then the effect with its interval, then the guardrails.

**48. Why can you not randomise the seller plan by order?**\
The plan changes how a seller works, so it affects all its orders. I must randomise by seller. Orders of one seller are alike, which multiplies the sample by about 28, to 320 weeks. So I would start sellers in two waves and compare them.

**49. The test shows no significant difference. What do you say?**\
That we did not detect one. It does not prove that there is no effect. I would report the interval: if it rules out any improvement worth paying for, I would stop. If not, the test was too small.

### Dashboard design

**50. Who is the dashboard for, and how did that shape it?**\
A CE manager and an analyst. The pages follow their questions: what changed, why, what could we do, and what do we do first. The manager can stop at the first page. The analyst can drill down.

**51. How do you stop people from misreading a chart?**\
I show sample sizes in tooltips, hide tiny groups, and use orange only for "bad" or "reliably worse". Text on the page says when a panel ignores the filters and when a result is only an association.

### Business recommendations

**52. What would you tell the seller team tomorrow?**\
Start with the 24 sellers who are worse than their order mix explains. Judge sellers on dispatch, which they control, and not on carrier delays. Do not penalise the other watchlist sellers without a review.

**53. How much money would this save?**\
I cannot say, because the data has no costs. I can say that fixing a quarter of late orders would avoid about 424 negative reviews, if half of the gap is causal. With the cost of a contact, a refund and a lost customer, I could turn that into money.\
**Follow-up: Why half?** It is an assumption, and the simulator shows the result for other values. The A/B test would replace it with a measured one.

### Engineering decisions

**54. Why DuckDB and not MySQL?**\
This is local analysis of about 1.5 million rows. DuckDB is fast for summaries and needs no server. Most of the SQL is standard. `ASOF JOIN` and `QUALIFY` would need rewriting in MySQL.

**55. How do you know the numbers are right?**\
Automated tests run on every pull request. The strongest ones compare two independent versions: SQL against Python for the KPIs, and my statistics against a published library. The build also stops if keys or totals fail.

**56. Did anything break in production?**\
Yes. After a deploy, four pages failed, because the server kept old data and code in memory beside the new files. I reproduced it locally, added a check that clears the cache when files change, and wrote a test for it. Now I check the live app after each release.

### Limitations and future improvements

**57. What is the biggest weakness of the project?**\
It is observational, and no experiment has been run. So I know what goes together, not what works. The simulator's causal share is an assumption for the same reason.

**58. What would you add with Myntra's internal data?**\
Returns with reasons, support contacts, carrier and hub scans, size and fit data, stock, and browsing events. First I would check the definitions of "promised date" and "delivered". Then I would connect the order journey to contacts and returns.

**59. How would this change for fashion?**\
Returns and fit would become central, and Olist has neither. I would add return rate by reason, size availability, and the time from return to refund. The method stays: segment, adjust, prioritise, test.

**60. What would you improve next?**\
Run the delay alert test. Then add carrier data to explain the São Paulo to Rio lane. I would not add a more complex model before that, because data limits the current one more than the algorithm does.

---

## 7. Business cases

> **All ten scenarios are hypothetical.** They describe no real Myntra event or figure. Lines marked **CXPulse link** are real findings from the Olist data.

**Use the same six steps every time**

1. **Clarify** the metric, the period and the size of the change.
2. **Check the data.** Did tracking or a definition change?
3. **Locate** it: segment, region, seller, time.
4. **Explain** it: rate or mix, then likely causes.
5. **Act:** one owner, one action.
6. **Measure:** one KPI, guardrails and a control group.

The SQL below is a sketch. Table and column names are examples.

### Case 1. Negative reviews suddenly rise in a category

- **Approach:** Confirm that the change is larger than normal weekly movement. Then ask whether the product or the delivery got worse.
- **Data to request:** Orders, reviews with comments, delivery dates, sellers, brands, return reasons, listing changes and promotions.
- **SQL analysis:** Negative rate by week, brand and seller. Repeat it for on-time orders only.

```text
SELECT week, brand, COUNT(*) AS reviews,
       AVG(CASE WHEN rating <= 2 THEN 1.0 ELSE 0 END) AS negative_rate
FROM category_orders WHERE delivered_late = 0
GROUP BY week, brand HAVING COUNT(*) >= 100;
```

- **KPIs:** Negative rate, late rate, return rate by reason.
- **Root cause:** If on-time orders are fine, it is delivery. If they are also worse, look for a new seller, a new batch or a changed listing. Read 100 comments.
- **Recommendation:** Pause or correct the affected listings, and alert the brand.
- **Success:** The negative rate of on-time orders returns to its earlier level, with sales as a guardrail.
- **CXPulse link:** Office furniture has 17.9% negative reviews even on on-time orders, against 8.7% across categories.

### Case 2. Delivery delays rise in one region

- **Approach:** Split the journey into seller, hub, line haul and last mile. Find the stage that got slower.
- **Data to request:** Scan times, carrier, hub, pin code, order volume, promised date, weather and holidays.
- **SQL analysis:** Median and 90th percentile time per stage by week and carrier. Use `LAG` for the time between scans.

```text
SELECT order_id, scan_type, scan_time,
       scan_time - LAG(scan_time) OVER (PARTITION BY order_id ORDER BY scan_time) AS stage_time
FROM shipment_scans;
```

- **KPIs:** Late rate, stage time at the 90th percentile, contacts per 1,000 orders.
- **Root cause:** One carrier, one hub or everyone? Did volume exceed capacity? Did the promised date change?
- **Recommendation:** Move volume to a second carrier, extend the promise there for now, and message affected customers.
- **Success:** Late rate against similar regions, with conversion as a guardrail.
- **CXPulse link:** The August 2018 rise came almost entirely from São Paulo customers. 72% of late orders had left the seller on time.

### Case 3. Customers abandon orders before paying

- **Approach:** Define "abandon" first: cart, address, payment or a failed payment. Then find the step with the new drop.
- **Data to request:** Click events by step, device, app version, payment method, error codes, delivery fee and promised date.
- **SQL analysis:** A funnel by day, device and payment method.

```text
SELECT device, COUNT(DISTINCT session_id) AS carts,
       COUNT(DISTINCT CASE WHEN reached_payment = 1 THEN session_id END) AS payments,
       COUNT(DISTINCT CASE WHEN paid = 1 THEN session_id END) AS paid
FROM checkout_sessions GROUP BY device;
```

- **KPIs:** Conversion per step, payment success rate, share of sessions that see a delivery fee.
- **Root cause:** A sudden drop on one device suggests a bug. A slow fall may be fees, long delivery dates or a competitor.
- **Recommendation:** Fix technical errors first. Then test showing the fee and date earlier.
- **Success:** A/B test on completed orders, with cancellations as a guardrail.
- **CXPulse link:** None. Olist has no browsing or cart data, so CXPulse cannot answer this. Say so if asked.

### Case 4. Repeat purchase falls while ratings are stable

- **Approach:** Check whether customers changed or the mix changed. Averages also hide people who leave without rating.
- **Data to request:** Order history, first-order channel, discounts, returns, refund time and contacts.
- **SQL analysis:** Cohorts by first-order month, split by channel and discount. Give everyone the same window.
- **KPIs:** 90-day repeat rate, share of discounted first orders, share of first orders with a problem.
- **Root cause:** More discount hunters is a mix effect. A fall inside every channel is a rate effect.
- **Recommendation:** Fix the weakest step of the first order, or change the discount, depending on the cause.
- **Success:** 90-day repeat rate against a holdout group.
- **CXPulse link:** Only 2% returned within 180 days. A late first order showed no reliable link with returning, so do not assume that delivery is the reason.

### Case 5. One seller performs worse than others

- **Approach:** Judge fairly before judging. Compare with sellers who have similar products and regions.
- **Data to request:** Orders, dispatch times, stock cancellations, returns by reason, reviews, category and price.
- **SQL analysis:** Seller rates with order counts, against the rate of the same category.

```text
SELECT seller_id, COUNT(*) AS orders, AVG(is_negative) AS seller_rate, AVG(category_rate) AS expected_rate
FROM (SELECT o.*, AVG(is_negative) OVER (PARTITION BY category) AS category_rate FROM orders o) t
GROUP BY seller_id HAVING COUNT(*) >= 30;
```

- **KPIs:** Late dispatch rate, seller cancellations, returns for "not as described", actual against expected negatives.
- **Root cause:** Dispatch, stock accuracy or product quality? Separate what the seller controls from what the carrier controls.
- **Recommendation:** Share the scorecard and agree a 30-day plan. Limit promotion only if nothing improves.
- **Success:** Late dispatch and negative rate against similar sellers who start later.
- **CXPulse link:** 43 of 66 watchlist sellers were within the expected range once order mix was considered.

### Case 6. A promotion raises orders but lowers satisfaction

- **Approach:** Find out whether operations were overloaded, or whether different customers and products came in.
- **Data to request:** Orders by day, promotion flag, capacity, promised and actual dates, stock cancellations, customer type and reviews.
- **SQL analysis:** Compare promoted and other orders before, during and after. Split the change into rate and mix.
- **KPIs:** Orders, late rate, cancellations, negative rate, return rate and contacts per 1,000 orders.
- **Root cause:** If non-promoted orders also got worse, it is capacity. If only promoted ones did, look at product, stock or expectations.
- **Recommendation:** Cap daily volume, set honest dates for the event, and add temporary capacity.
- **Success:** At the next event, the same growth with a late rate within an agreed limit.
- **CXPulse link:** In November 2017 orders grew 63% on the month before. The late rate rose from 4.2% to 12.4% and the negative rate from 13.2% to 18.8%.

### Case 7. Product returns increase

- **Approach:** Check timing first. Recent orders may still be inside their return window.
- **Data to request:** Returns with reason, size, brand, seller, price, discount, customer type and listing changes.
- **SQL analysis:** Return rate by order week, not by return week. Then by reason and size.

```text
SELECT order_week, return_reason, COUNT(return_id) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY order_week) AS return_rate
FROM orders_with_returns WHERE return_window_closed = 1
GROUP BY order_week, return_reason;
```

- **KPIs:** Return rate by reason, exchange rate, refund time, net sales.
- **Root cause:** Size and fit, colour that differs from the photo, damage or a policy change.
- **Recommendation:** For size problems in a few brands, correct the size chart and add a fit note.
- **Success:** Test the fit note on half of the traffic. The KPI is size-related returns, and conversion is the guardrail.
- **CXPulse link:** None. Olist has no return data. The rate and mix method carries over.

### Case 8. Customers complain about receiving incorrect products

- **Approach:** Decide whether it is picking, packing, labelling or a wrong listing.
- **Data to request:** Complaint text, order and item codes, warehouse, shift, packer, seller, photos and barcode scans.
- **SQL analysis:** Wrong-item rate by warehouse, shift and seller. Then look for pairs of products that are often swapped.
- **KPIs:** Wrong items per 10,000 items, time to replacement, repeat contacts.
- **Root cause:** One warehouse suggests a process problem. One seller suggests labels. Similar product codes suggest storage positions.
- **Recommendation:** Add a barcode scan at packing where the rate is highest. Send replacements without waiting for the return.
- **Success:** Wrong-item rate at that site against others, with packing speed as a guardrail.
- **CXPulse link:** None directly. Delivered orders with two or more items from one seller have 24% negative reviews, against 12% for other delivered orders. The data does not say why.

### Case 9. A new delivery intervention needs evaluation

- **Approach:** Ask what decision the test will support. Then choose one primary KPI.
- **Data to request:** Eligible orders per week, the baseline rate, the cost of the action, and how orders can be assigned.
- **SQL analysis:** Baseline and weekly volume first. Afterwards, check the split, then compare the groups.

```text
SELECT test_group, COUNT(*) AS orders, AVG(is_late) AS late_rate, AVG(contacted_support) AS contact_rate
FROM experiment_orders GROUP BY test_group;
```

- **KPIs:** Late rate or negative rate as primary. Cost per order, damage and conversion as guardrails.
- **Root cause:** Check that treated parcels did not push others back. If they did, the comparison is unfair.
- **Recommendation:** Scale it if the effect is large enough to pay for itself and guardrails are safe.
- **Success:** The interval of the effect lies above the smallest improvement worth paying for.
- **CXPulse link:** The delay alert needs 516 orders. The second carrier test needs 5,268 and 47 weeks, so it needs a bolder change.

### Case 10. Management wants to prioritise CX investments

- **Approach:** Put all options on one scale. Agree on the scale before showing results.
- **Data to request:** Customers affected, severity, cost of each option, time to deliver, and evidence that it works.
- **SQL analysis:** For each problem, count affected orders and the gap in bad outcomes against comparable orders.

```text
SELECT problem, COUNT(*) AS affected, AVG(is_negative) - MAX(comparison_rate) AS gap,
       COUNT(*) * (AVG(is_negative) - MAX(comparison_rate)) AS excess_negatives
FROM problem_orders GROUP BY problem ORDER BY excess_negatives DESC;
```

- **KPIs:** Excess bad outcomes, cost per bad outcome avoided, time to effect.
- **Root cause:** Remove overlaps, because one order can have several problems.
- **Recommendation:** Fund one quick win and one structural fix. Pilot anything uncertain. Show low, middle and high cases.
- **Success:** Each investment has an owner, a KPI, a target date and a rule for stopping.
- **CXPulse link:** The action centre ranks seven actions this way. At equal effort, fewer late orders avoids most negatives (424). Rescuing undelivered orders avoids most per order fixed (33 per 100).

---

## 8. Demo route and study plan

### Five-minute demo

1. **Executive intelligence:** choose "Latest month vs previous month". Show that São Paulo drove the rise. Then show 9.6% against 42.8%.
2. **Customer journey:** show the friction ladder, from 8% to 59%.
3. **Root cause analysis:** show the jump after day 2, then raw against adjusted gaps.
4. **Investigation:** show the fair seller benchmark.
5. **Experiment design:** finish with the delay alert and its 516 orders.

Open the live app a few minutes early. It sleeps after 12 hours without visitors.

### Study plan

| Session | Do this | You are ready when |
|---|---|---|
| 1 | Parts 1 and 2. Say the 60-second version aloud ten times | You can say it without notes |
| 2 | Part 5. Cover the values and recall each numerator and denominator | You can explain 93.2% and 90.4% on time |
| 3 | Glossary 3.1 and 3.2. Run the SQL examples and change one thing in each | You can write questions 12 and 13 from memory |
| 4 | Glossary 3.3 to 3.5 | You can explain precision, recall and power with CXPulse numbers |
| 5 | Questions 20 to 49, aloud | Each answer takes under a minute |
| 6 | Three cases, ten minutes each, using the six steps | You ask about the metric before you give an answer |
| 7 | The demo, timed | It takes five minutes |

To run the SQL, build the warehouse with `python run_pipeline.py`, then:

```python
import duckdb
con = duckdb.connect("data/processed/cxpulse.duckdb", read_only=True)
con.sql("SELECT COUNT(*) FROM mart_orders").show()
```

### Three rules for the interview

1. **Name the denominator** whenever you say a percentage.
2. **Say "linked to", not "causes"**, unless an experiment proved it.
3. **Say what you do not know.** It shows judgement.

**More detail:** [architecture](ARCHITECTURE.md), [data dictionary](DATA_DICTIONARY.md), [analytical methodology](ANALYTICAL_METHODOLOGY.md), [model card](MODEL_CARD.md) and [business insights](BUSINESS_INSIGHTS.md).
