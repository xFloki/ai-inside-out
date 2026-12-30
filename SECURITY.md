# Security policy

## Supported versions

There are no releases. Security fixes go to the `main` branch, and to the site once it is published
from it. Older commits and forks are not updated.

## Report a vulnerability

Please do not describe the problem in a public issue. Use GitHub's private form instead:

**[Report a vulnerability](https://github.com/xFloki/ai-inside-out/security/advisories/new)**

Only you and the maintainers can read the report. You need a GitHub account. If the form does not
open for you, open a normal issue that only asks for a private way to talk, with no details.

It helps to include:

- the file, page or command where the problem is, and the commit you looked at;
- the steps to reproduce it, as short as you can make them;
- what someone could do with it.

This is a small open-source project, so there is no guaranteed response time and no bounty. We will
answer in the report, tell you whether we can reproduce the problem, and credit you in the fix if
you want.

## What counts

- A page of the site that runs code or loads content it should not.
- Code in `lessons/`, `scripts/` or `web/` that puts the computer of someone following the course at
  risk, for example by running a model's output without the limits the lesson says it has.
- A secret committed to the repository.
- A vulnerable dependency, when this project uses the vulnerable part.

Some lessons show attacks on purpose, such as prompt injection, against scripted models or small
local ones. The attack working inside its lesson is not a vulnerability. The attack reaching anything
outside the lesson is.

A lesson that explains security wrongly is a mistake in the course: open a
[normal issue](https://github.com/xFloki/ai-inside-out/issues/new/choose).
