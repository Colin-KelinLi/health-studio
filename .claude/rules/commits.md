# Commits and Git

- **Branch names:** `<type>/<short-title>`, one branch for each topic.
- **Commit messages:** conventional commits, `type(scope): <imperative subject>`.
  A subject that needs a conjunction is probably two commits.
- **Arrange commits for the reviewer.** Each commit is one logical milestone,
  builds and passes the tests. A file gets its final content in the commit
  that adds or changes it.
- **Identity:** set the author with `git config --local`. Do not commit with
  an identity that the repository owner did not approve.
- **Push only after the user confirms**, including a new branch or a PR.
- **Never force-push** without explicit confirmation, including to your own
  branch.
- **Stage files by name.** Never `git add -A`. Never `git commit --no-verify`.
- **Never commit a health record**, a `.jsonl` history file or a secret.
