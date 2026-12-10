# Security

Report vulnerabilities privately to Mark Cromwell. Do not open a public issue
that discloses a flaw.

This package inspects source repositories and may execute product code only in
a disposable venv with host credentials scrubbed. Docker isolation is refused
until it is implemented — a venv is never presented as a container. It must
not print real tokens, and it must refuse non-loopback HTTP without a real
key (`SOV_MANUAL_TOKEN`).
