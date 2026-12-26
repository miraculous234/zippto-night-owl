# Walkthrough notes (read before the call)

**A cleaning decision: timestamps.** `legacy_pos` rows end in Z, meaning UTC; `app` rows are IST. I added 5h30m to the Z rows before anything else. Proof it is right: all 3,702 duplicate pairs have identical times after conversion. Without it, night orders land in the wrong window.

**Duplicates.** Same order_id and status = one row. 3,702 removed (3,477 delivered, 123 refunded, 102 cancelled).

**How margin is computed.** 22% of (GMV - discount) + delivery fee - rider cost (by IST hour: 58 at night) - Rs 7 packaging - night store cost. Store cost = 16 stores x 56 nights x Rs 2,300 = Rs 20.6 lakh, divided over night orders, about Rs 70 each. Night: 113.71 - 58 - 7 - 70.23 = -21.52.

**Why refunds are not in the headline margin.** The cost sheet's net revenue formula does not include them. Deducting them in full makes night -34.44 and day 86.76.

**Could the experiment be wrong?**
- The group sizes are balanced (p=0.34), and so are city and pre-launch ordering.
- Signup tenure differs by 3 days (p=0.009). Adjusting for it leaves the lift at 14.9%.
- "Zero lift in week 8" is one week with a wide interval (-7% to +7%). The downward trend is the stronger evidence.
- It tests free vs Rs 25. It does not test having night delivery at all, or any other price.
- 8 weeks, one season. Users in the two groups may talk to each other.

**Weakest recommendation.** The Rs 25-for-everyone scenario assumes people behave like the control group did while others had free delivery.
