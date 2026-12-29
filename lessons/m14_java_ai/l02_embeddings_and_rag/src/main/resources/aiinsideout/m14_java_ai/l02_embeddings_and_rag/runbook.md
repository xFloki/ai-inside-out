# Larkspur runbook

Larkspur is an order service that does not exist. Its runbook was written for this lesson, so no
model has read it.

## Deploying

New versions ship on Tuesdays and Thursdays at 10:00, straight from the main branch. The first 5% of traffic goes to the new version for 20 minutes, and the rest follows if the error rate stays below 0.5%.

## Rolling back

Run `larkctl undo` to return to the previous version. It takes about 90 seconds. Database migrations are not reverted, so every migration must work with the version before it.

## Error LK-207

LK-207 means that a request waited 3 seconds for a database connection and got none. The usual cause is a slow report query that holds its connection for minutes. Stop the report first, then look at the pool.

## Database connections

Each instance keeps a pool of 40 connections. Do not raise the number: PostgreSQL accepts 500 in total, and 12 instances already use 480.

## Payment provider

Calls to the payment provider give up after 4 seconds and are tried twice more. If all three fail, the order stays in state PENDING and a job picks it up every 10 minutes.

## Memory

Each instance has a heap of 2 GB. When the heap is full, the JVM writes a dump to /var/dumps and exits, and the platform starts a new instance. Copy the dump within a day, because the disk is cleaned every night.

## Virtual threads

Since version 9 every request runs on its own virtual thread. Do not put virtual threads in a pool, and do not keep large objects in a ThreadLocal.

## Feature flags

Unfinished work is hidden behind a flag in the flags table. A change there reaches all instances within 30 seconds. Remove a flag two weeks after it is on for everyone.

## Secrets

Passwords and keys live in the vault, never in the repository. They change every 60 days. An instance reads them once, at startup, so restart after a change.

## On-call

The on-call week starts on Monday at noon. Outside office hours, page the person on duty first, then Noor Haddad, who leads the team.

## Logs

Logs are kept for 30 days. Search them by the X-Lark-Trace header, which follows one request through every service.

## Rate limits

A customer may send 50 requests per second. Above that the answer is 429, with a retry-after header of 1 second.

## Backups

The database is copied every night at 02:30. Once a month the team restores a copy on a test machine to prove that it works.
