# Security

## What we protect
Keys for the database, the AI and the GitHub token that starts the history collector. They live only in Render, GitHub and Cloudflare settings, or in `.env`, which git ignores. The GitHub token can only run actions in this one repository.

## Who could misuse it and how
Someone could send lots of requests to use up the free plan limits. Cache results and share one AI summary between all visitors.

## Rules we follow
- Always check website certificates when downloading data
- The server only answers with the bus list and the built site files, and never lists folders
- The app runs in its container as a user without admin rights
- Treat downloaded data as untrusted: never run it, and escape it before showing it on the site
- Never log the text of an error from a request that carries a key: it can include the key

## What we're not worried about
There are no logins, payments or personal data. All bus data is already public.
