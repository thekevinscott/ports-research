# 2026-12-06T12:03Z GLM run hung on one tool call; left in the experiment's terms

glm-efforts run `20261206-020654-sparkling-cell` (glm-5.3-flash, low, javascript) worked for 23 minutes, then started one bash call and never returned. It was stopped by hand after 419 minutes (exit 143).

The call ran a script the agent wrote to pull test data out of the reference `.test.ts` files by bracket matching. When a block's brackets don't balance, the loop resets its search index to -1 and never ends. Replayed against the reference test files, it hangs; a guarded copy reports an unbalanced block on the first file.

Neither the harness nor the agent's bash tool times out a single call or a whole run. `20261203-184401-dawn-lab` (trashed) also stalled 2h46m on a single `node` call; cause not confirmed.

Kevin, 2026-12-06: "Best to keep to the parameters of the existing experiment and just note that down for the blog post". The harness is unchanged. Whether a hung tool call counts as a failure or something the harness should prevent is an open question for the write-up.
