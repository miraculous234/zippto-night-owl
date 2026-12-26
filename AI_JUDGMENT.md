# AI judgment

**Where AI helped.** Claude (Anthropic) profiled the raw files, wrote the SQL, Python and Streamlit app, ran the statistics, and drafted the report and CFO memo.

**How it was checked.** Questions 1, 3-6 and 8-12 were recomputed in separate pandas code (`check.py`). Duplicate pairs match exactly after timezone conversion. City names were checked against the store table. Dashboard totals were compared with the SQL results for all data, night, day-type filters and Bengaluru night.

**Where it was wrong.**
1. The first refund check joined refunds to orders on `order_id` and found all 10,128 orphaned. Refund IDs carry a `-R` suffix.
2. The first city mapping missed `blr` and `hyd` (20,536 rows). Comparing order city with store city exposed it.
3. An early table seemed to show night orders before launch. They were refund rows, stamped 6 hours after the original order.
