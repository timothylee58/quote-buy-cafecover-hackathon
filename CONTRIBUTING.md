# Contributing (team workflow)

1. Pick or create an issue on the board and assign it to yourself.
2. Branch from `main`: `git switch -c feat/<issue#>-short-name`
3. Commit small and often using [Conventional Commits](https://www.conventionalcommits.org/):
   `feat:` · `fix:` · `test:` · `docs:` · `refactor:` · `chore:` · `ci:`
4. Push and open a PR. Fill in the template, and add `Closes #<issue>`.
5. Get one review. Merge once CI is green. Delete the branch.
6. If an AI tool helped significantly, add an entry to [`docs/AI_JOURNAL.md`](docs/AI_JOURNAL.md).

`main` must always be demo-ready.
