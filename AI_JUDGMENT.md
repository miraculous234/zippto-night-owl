# AI judgment

I used Claude (Anthropic) for this project.

| Where AI was used | Why | How it was checked | What should be improved |
|---|---|---|---|
| Data cleaning (SQL) | Profile 340,249 rows quickly and find hidden issues | Duplicate pairs match after timezone conversion; city checked against store table | Add automatic tests for refund IDs and new city spellings |
| 12 business answers | Write consistent queries with the same definitions | All 12 recomputed in pandas (check.py) | Confirm the definitions with the business team |
| Margin calculation | Apply the cost sheet the same way to every order | Night recomputed in pandas: -Rs 21.52 | Confirm with finance how refunds should be treated |
| Experiment analysis | Run significance tests, intervals and weekly trend | Group balance checked; lift re-estimated with tenure adjustment | Run longer and test other night fees |
| Dashboard | Build filters and drill-down fast | I compared the live night filter with the report | Add margin after refunds and confidence intervals |
| Report and memo | Draft clear findings and a decision | Figures taken from the analysis outputs | Test the Rs 25 recommendation before closing any city |

**Where AI was wrong, and why**

| Mistake | Why it happened | Fix |
|---|---|---|
| All 10,128 refunds looked orphaned | Joined on order_id without noticing the -R suffix | Removed the suffix before joining |
| 20,536 rows had unmatched cities | The mapping missed blr and hyd | Added both and compared with store city |
| Night orders appeared before launch | Refund rows, stamped 6 hours later, were counted as orders | Counted delivered rows only |
