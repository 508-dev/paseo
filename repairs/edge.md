# Repair the edge patch stack

Candidate: `edge-e2247e230649-fe59d8826b3a`.
Upstream commit: `e2247e230649986169aacf8d19e409c253e45134`. Distribution inputs: `fe59d8826b3a90599edf8b747edfbded240e6700`.
Failed stages: `compose`
Failed run: https://github.com/508-dev/paseo/actions/runs/48498249093

Reproduce each platform independently in a clean checkout of getpaseo/paseo at this commit:

~~~sh
python3 scripts/compose.py /path/to/paseo e2247e230649986169aacf8d19e409c253e45134 linux
python3 scripts/compose.py /path/to/paseo e2247e230649986169aacf8d19e409c253e45134 mac
~~~

Preserve shipped upstream behavior and the remaining patch intent. Publish reviewed port heads, add a dated ports/*.json entry, and run the candidate on this PR. Close this repair after a passing candidate is published.
