# Security policy

## Supported versions

Security fixes are applied to the latest release on the default branch (`main`).

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security-sensitive reports.

Instead:

1. Use [GitHub private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability) if enabled on the repository, **or**
2. Open a minimal issue asking the maintainer for a private contact channel.

Include steps to reproduce, affected nodes, and impact (e.g. arbitrary file write, command injection). FFmpeg is invoked with fixed argument lists from node inputs; reports that show untrusted input reaching shell execution are especially helpful.

We aim to acknowledge reports within a reasonable timeframe and coordinate a fix before public disclosure when appropriate.
