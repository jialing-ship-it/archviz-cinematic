# Cost control

- Estimate before approval, from the provider's configured price basis. Label it an estimate.
- Approve a maximum per attempt.
- Record the actual charge afterwards. While unreported it is `null`, not zero; charges can post late, so re-check before the next approval.
- A provider may require a balance above the expected charge before accepting a request.
- Dollars and provider credits are separate units. They are never added or converted: a credit from one service is not a credit from another.
- Cost belongs in the retry decision. A retry is a new purchase.
- If status polling fails, retrieve the same job. Never resubmit to find out what happened.

```bash
python -m scripts.records.ledger examples/
```

All example figures are illustrative. No real balances or invoices are published.
