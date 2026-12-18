# Contributing

Use a separate branch and small, reviewable changes. Keep the runner offline and dependency-free. Use English and synthetic examples with reserved .invalid hosts. Never add real projects, quotes, customer conversations, API keys, private files or copied third-party material.

## Updating sources

1. Before each release, and whenever a rule changes, open each primary source listed in the affected skill's references/guide.md. Verify the final destination, applicable asset type, scope and current wording. Check the Agent Skills and client documentation linked from the README if installation changes.
2. Record the actual check date per source. Paraphrase only what the source supports. If a rule cannot be confirmed, remove or qualify it. Do not infer a price provider or threshold from an unrelated example.
3. Update the corresponding decision logic in scripts/reports.py, instructions and tests together. Keep platform rules out of the general readiness priorities. Check that each external claim has a nearby source ID or a direct link.
4. Generate a fresh synthetic bundle with `python3 scripts/founder.py build --sample evm --out candidate`. Compare the Markdown with examples/evm/expected. Review each change before replacing snapshots individually. Do not copy real output.
5. Recheck optional resources anonymously, including the title and purpose of the commercial form. Leave out tools whose end-to-end behavior cannot be verified. Never submit a commercial request.
6. Run `python3 -m unittest discover -s tests -v` and the three CLI examples. For routing changes check skill discovery in clean project directories. Document verified client versions and remaining gaps. Record the update in CHANGELOG.md.

Before a pull request inspect `git diff --cached --check` and `git diff --cached`. Include test results and the reason for each changed source. The allowlist in .gitignore is intentional. Do not force-add ignored data.
