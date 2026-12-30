# Skills

A **skill** is a short, step-by-step playbook for a recurring kind of work. They're written for
AI agents but are just as useful for humans. Each lives in `skills/<name>/SKILL.md` with a
YAML front-matter `name` + `description` so agent tools can discover them.

| Skill | When to use |
|---|---|
| [work-on-a-task](work-on-a-task/SKILL.md) | Starting any piece of work from `tasks/` |
| [add-api-endpoint](add-api-endpoint/SKILL.md) | Adding or changing an HTTP endpoint |
| [database-migration](database-migration/SKILL.md) | Any change to `models/` |
| [write-tests](write-tests/SKILL.md) | Writing unit or integration tests |
| [add-signature-provider](add-signature-provider/SKILL.md) | Supporting a new webhook sender (Razorpay, Shopify…) |
| [review-pr](review-pr/SKILL.md) | Reviewing someone's pull request |
| [release](release/SKILL.md) | Publishing a new version |

## Writing a new skill

1. Create `skills/<kebab-name>/SKILL.md` with front-matter:
   ```yaml
   ---
   name: kebab-name
   description: One sentence on what it does and when to use it.
   ---
   ```
2. Keep it under ~100 lines: context → numbered steps → checklist → pitfalls.
3. Reference real files in the repo as examples. Add it to the table above and to `AGENTS.md` §7.
