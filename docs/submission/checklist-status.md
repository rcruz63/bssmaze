# Submission checklist: status on 2026-11-29

DONE = verified by an agent with evidence. USER ACTION = only the user can do it.
Deadline: Thu 4 Dec 2026, 23:00 GMT+1. The user's own target: Mon 1 Dec.
Kiro credits request closes Tue 1 Dec, 12:00 Pacific (21:00 Spain).

## Required
| # | Requirement | Status | Evidence or exact action |
|---|---|---|---|
| 1 | Public GitHub repo | DONE (check again before submitting) | `curl -s -o /dev/null -w '%{http_code}' https://github.com/rcruz63/bssmaze` returned `200` without login. The repo name is `bssmaze` (two s). |
| 2 | OSI license visible in About | USER ACTION | `LICENSE` (MIT) is on `main` (raw URL returns 200). Open the repo page and check the right-hand About box says "MIT license". If it does not, GitHub > repo > Add file > use the license detector, or edit About. |
| 3 | `.kiro/` at the root, not gitignored | DONE | `git check-ignore -v .kiro` prints nothing (fresh clone, exit 1). `.kiro/` is on `main` (GitHub tree URL returns 200). |
| 4 | Work on the branch lands in `main` | USER ACTION | Branch `feature/kiro_config` has all new work. Open a pull request into `main` yourself and merge it. Agents do not merge or push to `main`. After the merge, `main` must still contain `.kiro/`. |
| 5 | Built 30 Oct - 4 Dec 2026, no old code | DONE | Git history starts 2026-11-25; README says no pre-existing code. |
| 6 | Category Resurrection | USER ACTION | Pick "Resurrection" in the Devpost form. |
| 7 | Functional app URL | USER ACTION | Today `https://d12yfjxeuwko19.cloudfront.net/` returns 403 (no page uploaded yet) while `POST /api/command` returns 200. Upload `static/` (see below). |
| 8 | Login for judges in Devpost testing instructions | USER ACTION | Copy `docs/submission/testing-instructions.md` into the field and replace `<USER>` and `<PASSWORD>` with the values in `~/.telnet_tales/demo-credentials.txt`. Never put them in the repo. |
| 9 | Text description | DONE (draft) | `docs/submission/devpost.md`. Fill the link placeholders. |
| 10 | Demo video < 3 min on YouTube | USER ACTION | Script in `docs/submission/video-script.md`. Record, check the length, upload as PUBLIC (the rules say publicly visible; unlisted is risky), paste the link. Step by step: `video-recording-guide.md`. Music and sound effects must be royalty-free. |
| 11 | README with quickstart, diagram, Kiro usage, screenshots | DONE | `README.md`, images in `docs/img/` (SVG captures of real output). |
| 12 | `make check` green on a fresh clone | DONE | Fresh `git clone --no-hardlinks`, `uv sync`, `make check`: 450 passed, 1 skipped (the packaging test needs `make package`) on 2026-11-29. On the main checkout with `dist/` present, `make check` now gives 457 passed. |

## Bonus prizes
| Prize | Status | Action |
|---|---|---|
| Bonus Blog | USER ACTION | Publish `docs/submission/blog-post.md` on a third-party blog (dev.to, Medium, Hashnode). It already says it was written as part of the Kiroween 2026 hackathon. Put the link in the form. |
| Social Blitz | USER ACTION | Post one variant from `docs/submission/social-post.md`. It starts with `#KiroweenHackathon26`. Put the post link in the form. |
| Best Kiro Crew App | Probably does NOT apply | That prize is only for apps created as Kiro Crew apps. This project is a game built with Kiro and a Kiro Crew bot, not a Kiro Crew app. You decide. |

## Steps that need you, in order
1. Upload the web page (a security policy blocks agents from writing to S3). From the repo root:
   ```bash
   B=telnet-tales-demo-sitebucket-vc6cu45dcwex
   aws s3 sync static/ s3://$B/ --exclude "*.js" --exclude "*.css" --profile casa --region us-east-1
   aws s3 sync static/ s3://$B/ --exclude "*" --include "*.js" --content-type text/javascript --profile casa --region us-east-1
   aws s3 sync static/ s3://$B/ --exclude "*" --include "*.css" --content-type text/css --profile casa --region us-east-1
   ```
2. Redeploy the Lambda so the demo has the new title screen, bulletins and `map` (code changed
   after the first deploy; agents were not allowed AWS writes in this phase). Steps: `make package`,
   then the `sam deploy` block under "Redesplegar" in `docs/despliegue-aws.md`.
3. Open the demo URL in a real browser and walk the testing instructions.

## Leftovers from the AWS phase (P3b)
| Item | Status | Detail |
|---|---|---|
| SNS confirmation email | USER ACTION | Open the "AWS Notification - Subscription Confirmation" e-mail and click Confirm subscription. Without it the three alarms do not notify. |
| Static upload (task 14.10) | USER ACTION | Step 1 above. Task 14.10 and parent task 14 stay unticked until then. |
| Optional Anthropic form | USER ACTION (optional) | Only needed for Claude models in Bedrock. The demo uses Nova Lite and works without it. |
| Web page and CSP in a real browser | NOT VERIFIED | The page, its Content-Security-Policy and the scripts have not been opened in a real browser against CloudFront. This is the first thing to look at after the upload. Local `make web` was exercised by tests only. |
| Daily cap with a forced fallback (14.6) | DONE | Covered by fake-client tests, no AWS calls (see `tasks.md`). |

## Kiro Crew and the bonus
The "Best Kiro Crew App" bonus is for apps built AS Kiro Crew apps. This project is not one,
so it probably does not apply. Mentioning Kiro Crew in the workflow still helps: the
criterion Technological Implementation rewards depth and variety of Kiro use. The story is
in `devpost.md` (Kiro Workflow), `blog-post.md`, `README.md` and scene 4 of the video.

## Last steps before you submit
1. Merge `feature/kiro_config` into `main` (item 4) and re-run the public checks (items 1-3).
2. Fill the placeholders in `devpost.md`: demo URL, repo URL, video, blog, social post.
3. Submit before Thu 4 Dec 23:00 GMT+1 (aim for Mon 1 Dec).
