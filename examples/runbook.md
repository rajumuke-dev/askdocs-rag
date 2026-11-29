# Payments service runbook

## TLS certificate rotation
The payments service certificate is issued by the internal ACME server and renewed automatically 30 days before expiry.
If renewal fails, run `kubectl -n payments delete secret payments-tls` and restart the cert-manager pod; a new certificate is issued within 5 minutes.

## Kafka consumer lag
High consumer lag on the `payments.events` topic usually means a stuck consumer. Check `kafka-consumer-groups --describe --group payments`.
Scale the deployment to 6 replicas; do not exceed the 6 partitions of the topic, extra consumers stay idle.

## Database connection exhaustion
The Postgres pool size is 20 per pod. If you see "remaining connection slots are reserved", look for long-running transactions in `pg_stat_activity` and kill sessions idle in transaction for more than 10 minutes.
