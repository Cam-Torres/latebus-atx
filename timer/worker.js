// Starts the history collector on GitHub twice an hour. Runs on Cloudflare Workers (free plan).
// GitHub's own schedule was hours late, so this asks GitHub to run the same job on time.
//
// Set up in Cloudflare:
//   Secret:       GITHUB_TOKEN, a GitHub token that can only run actions in this one repository
//   Cron trigger: */30 * * * *

const RECORD_JOB =
  "https://api.github.com/repos/Cam-Torres/latebus-atx/actions/workflows/record.yml/dispatches";

export default {
  async scheduled(controller, env) {
    const response = await fetch(RECORD_JOB, {
      method: "POST",
      headers: {
        Accept: "application/vnd.github+json",
        Authorization: `Bearer ${env.GITHUB_TOKEN.trim()}`,
        "User-Agent": "latebus-atx-timer",
      },
      body: JSON.stringify({ ref: "main" }),
    });
    // Shows up as a failed run in Cloudflare. Only the number, so nothing secret is logged.
    if (!response.ok) throw new Error(`GitHub answered ${response.status}`);
  },
};
