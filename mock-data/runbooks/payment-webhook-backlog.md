# Runbook — Payment webhook backlog

- **Service:** Ledger payment-webhook-consumer
- **Owner:** Ledger
- **Last reviewed:** 2026-08-13 (after INC-241)

## Symptoms

- Queue-depth alert on `payment-webhook-queue` (threshold 5,000).
- Merchants reporting delayed payment confirmations.

## Checks

1. Consumer health dashboard — are consumers running and error-free?
2. Consumer count vs autoscaling max. If at max, that is the bottleneck.
3. Upstream source — is a partner sending an unusual batch volume?

## Mitigation

1. Raise consumer autoscaling max (current ceiling 20; safe to 40 short-term).
2. Confirm queue is draining (depth falling).
3. Once drained, verify all delayed confirmations were sent (backfill job report).
4. Return autoscaling max to steady-state value.

## Escalation

Ledger on-call → Ledger lead → Marc. Loop in Partnerships if a partner batch job is the trigger.

## Related

- INC-241 (2026-08-12)
- Alert: "consumers at max for > 5 min" (added after INC-241)
