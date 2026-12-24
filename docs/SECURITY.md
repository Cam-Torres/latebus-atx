# Security

## What we protect
Keys for hosting, the database and AI, once they exist. They live in `.env`, which git ignores.

## Who could misuse it and how
Someone could send lots of requests to use up the free plan limits. Cache results and share one AI summary between all visitors.

## Rules we follow
- Always check website certificates when downloading data
- Treat downloaded data as untrusted: never run it, and escape it before showing it on the site

## What we're not worried about
There are no logins, payments or personal data. All bus data is already public.
