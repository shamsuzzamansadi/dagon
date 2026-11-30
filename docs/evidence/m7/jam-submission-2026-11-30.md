# The submission to GitHub Game Off 2026, 2026-11-30

On 2026-11-29 the itch.io page was public, and the jam's form refused it because its draft predated the jam ([record](itch-page-and-submission-2026-11-29.md)). This records the owner's word on the submission, limited to what the owner said, and what the developer could check from outside.

## What the owner said

> DAGON — Beneath the Black Tide was submitted to Game Off 2026 on 30 November with build v0.2.0-alpha.2. itch.io shows it was submitted 1 day and 9 hours before the deadline. Record the jam-entry URL below in the M7 handoff and roadmap, alongside PR #14's merge commit c366f14. Mark the submission complete and keep the two first-time playtests and listening check open.
>
> Jam-entry URL: https://itch.io/jam/game-off-2026/rate/5483640

## What the developer checked: the public pages, 2026-11-30

Read at about 12:15 UTC, one plain request each, not signed in. The pages were saved to the developer's notes.

| | As the page shows it |
|---|---|
| **The jam entry,** <https://itch.io/jam/game-off-2026/rate/5483640> | HTTP 200. Title "DAGON — Beneath the Black Tide by shamsuzzamansadi for Game Off 2026". **"Submitted by shamsuzzamansadi — 1 day, 9 hours before the deadline"** |
| **The game page it links to,** <https://shamsuzzamansadi.itch.io/dagon-beneath-the-black-tide> | HTTP 200, with no draft or restricted notice. **Three downloads:** `dagon-v0.2.0-alpha.2-windows-x86_64.zip`, 42 MB, Windows; `dagon-v0.2.0-alpha.2-linux-x86_64.tar.gz`, 33 MB, Linux; `dagon-v0.2.0-alpha.2-macos-arm64.zip`, 33 MB, macOS. These are the release's names, and its sizes in itch's rounded megabytes. Status Released. itch's AI disclosure field filled in, as on 2026-11-29. itch's text said "Published 6 minutes ago" |
| **The page recorded on 2026-11-29,** <https://shamsuzzamansadi.itch.io/dagon> | HTTP 404 |

So the entry links to a newer game page than the one recorded on 2026-11-29, with the same three downloads, and the earlier page no longer answers.

## What this establishes

- **DAGON: Beneath the Black Tide is submitted to GitHub Game Off 2026,** with `v0.2.0-alpha.2`, on 2026-11-30, 1 day and 9 hours before the deadline as itch.io shows it. **The submission is complete.** The jam entry: <https://itch.io/jam/game-off-2026/rate/5483640>.
- **The repository as submitted, M7's preparation:** pull request [#14](https://github.com/shamsuzzamansadi/dagon/pull/14), squash-merged on 2026-11-29 as `c366f14`; `main`'s CI on it, run [46281258743](https://github.com/shamsuzzamansadi/dagon/actions/runs/46281258743), passed. The game in the build is `b271316`'s ([publication](../release-workflow/publication-v0.2.0-alpha.2.md)).

## What this does not establish

- **That the files on itch.io are byte for byte the release's.** Their names and rounded sizes match, but no download from itch.io has been hashed by the developer.
- **The roadmap's "downloaded build verified on both OSes,"** by a person. The owner has not reported a download test from itch.io. CI's smoke test of each package is from the release, not from itch.io.
- **The two first-time playtests and the listening check:** open, as the owner asked. As of this record the developer has received no recording, no answers and no listening sheet.
- **Every other open check** keeps its status ([plan](../../m7-plan.md) §5).
