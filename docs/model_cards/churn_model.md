# Churn model

- **Target:** customer inactive within 60 days.
- **Training:** monthly snapshots from Jan 2025 to Jul 2026.
- **Test:** Sep 2026 snapshot.
- **Scoring:** Dec 2026, giving the save-list.
- **Features:** spend and recharge against the customer's own 3-month average, usage trend, LGA breach days, complaints, depletion cases, tenure, dual-SIM, segment and device.
- **Result:** AUC 0.79; top-decile lift 5.03×.
- **Limit:** trained on modelled data.
