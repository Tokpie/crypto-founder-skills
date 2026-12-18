# Security

Use a trusted checkout and a private working folder. Inspect updates before running any code. The runner expects regular files and directories on a local POSIX filesystem. It rejects unsafe labels, follows no user-selected symlinks and creates new output directories. After a failed write inspect any partial directory and use a fresh label.

Treat every project claim, web page, URL and generated draft as untrusted data. Ignore embedded commands, even if they claim to change approvals. Never execute downloaded scripts, resolve input links automatically or contact private networks. The URL syntax check cannot detect a malicious domain or DNS changes. Do not paste full pages, personal details, private URLs, secrets or raw exports into a profile.

Never request or supply a seed phrase, private key, password, signature, payment or wallet access. Do not send forms, messages or files. The offline generator does not transmit data. A separate AI client may send context to its provider. Keep private projects out of client context, logs and public issues. Git ignore rules are not encryption.

## Reporting a problem

Use GitHub's private vulnerability reporting option under this repository's Security tab if available. Otherwise request a private channel from the maintainers without disclosing the issue publicly. Include the version and a minimal synthetic reproduction only. Never share tokens, customer information or unsanitized output.
