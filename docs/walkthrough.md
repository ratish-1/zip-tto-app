# Zippto Night Owl walkthrough

## 90-second opening

“I recommend ending blanket free delivery and testing fewer night shifts in Hyderabad and Gurugram. We saw 29,343 night orders in eight weeks. They earned ₹48.71 each after rider and packaging costs, but each order carried ₹70.23 of overnight store costs. That left a loss of ₹21.52 per delivery.

“Growth is right that many customers returned. Of 8,968 night buyers, 7,687 ordered at least twice. To isolate the fee effect, I compared everyone assigned to free delivery with everyone assigned to control, including people who never ordered. The waiver increased night orders per person by 14.85%, yet reduced contribution before fixed costs by ₹12.48 per assigned user. By week eight, the difference in ordering was close to zero.

“I’d keep measuring total contribution across day and night after ending the waiver. I’d test smaller overnight coverage in matched zones and expand only if the savings outweigh the lost sales without hurting service.”

## Live demonstration

1. Open [Overview](https://zippto-night-owl-null.onrender.com). Select Hyderabad. Confirm 5,061 night deliveries and a margin of −₹52.14 per order. Reset filters.
2. In Financials, compare revenue and overnight staffing costs. In Experiment, show the final confidence interval crossing zero.
3. In Simulator, set the average fee to ₹35. Then reduce demand by 10%. Explain why the fixed-volume result changes.
4. Ask Zippto “Compare Bengaluru and Mumbai” and “What happens if fees rise by ₹10?” The reference comes from calculations. The small language model suggests a next step.
5. In Reports, show Q12 and open [the SQL](../answers.sql). Explain the left join and the assigned-user denominator.

## Questions judges may ask

**1. Where did you use SQL?**

DuckDB executes [model.sql](../model.sql) to read raw files, standardize placement time, deduplicate IDs, link refunds, and calculate costs. [answers.sql](../answers.sql) contains the twelve queries. Python runs them, calculates uncertainty and feeds Streamlit aggregate files. The web app reads a historical snapshot.

**2. Why did an exact duplicate check miss rows?**

The same ID can appear with a UTC timestamp in one system and local time in another. Only 1,133 extra rows matched exactly. Deduplicating by ID found 3,702 extra rows after checking core fields. Refunds retain their separate suffix until linking.

**3. Which orders count as night?**

Use placement time in IST, starting at midnight and ending just before 04:00. A UTC order at 18:30 on 27 September becomes midnight on 28 September and counts in the launch window.

**4. How do you avoid subtracting refunds twice?**

Subtract linked refunds for net GMV. The cost sheet separately defines revenue as 22% of gross GMV less discounts inside the brackets, plus fees. Its formula has no separate refund deduction. The simulator lets you stress-test that assumption.

**5. What happens to empty store-nights?**

Each of 16 enabled stores costs ₹2,300 on each of 56 nights. The calendar keeps all 896 shifts. Each had at least one delivery here. The SQL still subtracts any unallocated costs in the aggregate.

**6. How did you calculate lift?**

Divide 15,754 by 21,098 assigned waiver users and 13,589 by 20,902 controls. Divide the first rate by the second and subtract one. The result is 14.85%. Restricting to buyers would bias this comparison.

**7. Did more people try the service?**

Conversion increased by 0.35 percentage points. The 95% interval runs from −0.43 to +1.14 points, so the data leave the direction uncertain. Order frequency rose by 0.0966 per assigned user, with a 95% interval of 0.0670 to 0.1262.

**8. Could the experiment be wrong?**

The assignment split, pre-launch activity and city balance checks found no clear imbalance. Shared capacity could affect both groups. Buyer-only averages can change as the mix of buyers changes. The fee was randomized. All cities got the launch, so its causal effect needs a separate comparison.

**9. Why use variable contribution for pricing?**

Night shift costs are fixed over the tested period. Assigning more of them to waiver users as their order volume rises would exaggerate the direct cost of the pricing change. Full contribution matters when deciding whether to operate a shift.

**10. Can you claim a habit formed?**

No. Repeat buying covers the promotional period. A test after incentives end is necessary to establish persistence. The weekly lift fell from 2.90 extra orders per 100 users to roughly zero.

**11. How reliable is the forecast?**

The last observed week gave a mean absolute error of 55 orders over four rolling checks. The four-week baseline is 14,152 orders under unchanged policy. A short series cannot establish seasonal accuracy.

**12. What did AI get wrong?**

An early model treated refund-adjusted sales as revenue. The cost sheet corrected that. A small language model also invented a fee calculation. Python now calculates reference answers, and the deployed model uses approved phrases for suggestions. It cannot access customer accounts.

**13. How did you verify the numbers?**

[The pandas audit](../audit.py) uses the last copy per order ID and full city-level shift costs. It checks the results against DuckDB and the published [answer table](../results/answers.csv). All twelve matched. This checks consistency with the dataset, independently of any judging key.

## Additional demo questions

**14. What does customer segmentation tell you?**

In Customers, the 8,968 buyers fall into five mutually exclusive groups. There were 1,281 one-time buyers, 1,720 inactive repeat buyers, 2,016 active high spenders, 1,240 other active frequent shoppers and 2,711 other repeat buyers. The separate trait counts overlap. Among all buyers, 1,252 repeat buyers used item discounts on at least half their purchases. This pattern does not establish causality. The randomized treatment was the delivery fee.

**15. Where is advanced SQL used?**

[Advanced SQL](../advanced.sql) computes the spend percentile with PERCENT_RANK, checks consecutive weekly purchases with LEAD, measures weekly changes with LAG, and computes cumulative contribution with SUM over a window. There is no follow-up for week eight, so its return rate is unknown. Operating results also appear in Financials.

**16. Which strategy breaks even?**

At full pilot scale and unchanged volume, a flat ₹25 fee leaves ₹237,663 of losses. If shifts also cost 15% less and demand is 15% higher, the combined scenario reaches ₹344,899 positive contribution. These are assumptions, not outcomes from the experiment. Test a demand decline in Simulator before recommending a change.

**17. Can you estimate lifetime value from eight weeks?**

Only as an illustration. The customer value control multiplies observed variable contribution per active buyer by the assumed probability of staying active in each future period. The finite horizon excludes acquisition costs, reactivation and fixed staffing. A credible lifetime estimate would need longer observation and validation of retention.
