---
name: write-pr-description
description: Write or edit the title and the description of a pull request (gh pr create, gh pr edit) so that a reviewer understands it in less than one minute. Follows the conventions of the current repository.
---

# write-pr-description

Use this skill before every `gh pr create` or `gh pr edit --body`. A reviewer reads an example faster than a
wall of text.

## Who reads it

Real people read the body, not a tool. Write for them:

- **They have little time.** A long body gets skipped. If the reviewer must scroll, the body is too long.
- **They need context first.** Tell them the problem or the situation, then the change. A reader who knows
  why can follow what.
- **They learn from examples.** A commented snippet, a diagram, a link to a live preview or a screenshot
  explains more than a paragraph.
- **Many of them are not native English speakers.** Use plain English: short sentences, common words, one
  idea per sentence. No idioms, no slang, no clever wording.

## Learn the rules of the repository

A rule of the repository always wins over a default of this skill. Look for the rules in this order:

1. **Agent instructions:** `AGENTS.md` and `CLAUDE.md`, at the root and next to the changed files. They can
   name labels, reviewers, a preview tool, or a title format.
2. **Contribution docs:** `CONTRIBUTING.md`, `.github/pull_request_template.md` and
   `.github/PULL_REQUEST_TEMPLATE/`. If a PR template exists, fill in its sections. Do not replace it.
3. **Commit and release rules:** a commitlint config (`commitlint.config.*`, `.commitlintrc*`, the
   `commitlint` key of `package.json`) and a release config (`.releaserc*`, the `release` key of
   `package.json`).
4. **Merge strategy:**

   ```sh
   gh api repos/{owner}/{repo} --jq '{squash: .allow_squash_merge, merge: .allow_merge_commit, rebase: .allow_rebase_merge, squashTitle: .squash_merge_commit_title, squashMessage: .squash_merge_commit_message}'
   ```

5. **Recent style:** `gh pr list --state merged --limit 10 --json number,title`. Copy the title format and the
   tone of these PRs.

If you find no rule for a topic, use the default of this skill.

## Before you write

- Read the current body with `gh pr view <number> --json title,body`. Keep what is still true.
- If the repository squashes and the squash message is the PR body, the body goes into the history of the
  base branch. It must be true and short.
- Confirm with the user before you create or edit a PR: the team sees the change.

## The title

Use the format of the repository. The default is Conventional Commits:
`<type>(<scope>): <imperative subject>`, for example `feat(Table): sortable columns`. The scope is the main
module or component that the PR changes.

## The body

1. **Context, one or two sentences:** the problem or the situation before this PR. Skip it only when the
   title already says it.
2. **One sentence:** what changes. For a library, what changes for the code that uses it. For an
   application, what changes for the user.
3. **One example, 5 to 10 lines,** that shows the change in context: a usage snippet, a command and its
   output, or a request and its response. When the change is visual, add a screenshot or a link to a live
   preview (a playground, Storybook, a preview deployment) if the repository has one.
   - Show the shape of each new value: a real value or a comment, never a bare variable.
     Write `sort={{column: 1, direction: 'ascending'}} // or null`, not `sort={sort}`.
   - If a value comes from state, show its initial value.
   - Show behaviour with comments: what a callback receives, what the next interaction does.
   - The example must be correct: names, indexes and types match the code of the PR.
4. **A diagram, when a picture explains the change better than words.** Think of it as a short whiteboard
   session with the reviewer. GitHub renders Mermaid in a ` ```mermaid ` block. Use ASCII art where Mermaid
   does not render.
   - Structure or dependencies that change (a refactor, a new module): `flowchart`.
   - A flow between parts (a request, an event, async logic): `sequenceDiagram`.
   - A lifecycle or the states of a component: `stateDiagram-v2`.
   - A data model or a schema change: `erDiagram`.
   - A before and after: two small diagrams, or one diagram that marks what is new and what is removed.
   - Keep one idea per diagram, and label each arrow with what it means ("calls", "emits", "reads").
     If the diagram gets crowded, split it in two or move it into a `<details>` block.
   - Write one sentence next to each diagram. Do not add a diagram that only repeats the text.
5. **Bullets only when necessary:** a breaking change, a migration step, or a decision that the reviewer must
   know. Do not list every change: the diff, the tests and the docs show them.
6. **`Backward compatible.`** when it is true. For a breaking change, follow the release tool of the
   repository. With Conventional Commits, add a `BREAKING CHANGE: <what breaks and how to migrate>` footer.
   Prefer the footer to the `!` shorthand: some release presets, such as the angular preset of
   semantic-release, do not read `!`.
7. **The last line:** the link to the issue in the form of the repository, for example `Ref: #123`,
   `Closes #123` or a ticket key.

Shared context (a stack of PRs, the plan, the reasons, a diagram) goes into a collapsed `<details>` block
above the "This PR" section, and it is the same in every PR of the stack. Move a 👉 marker to the current
step.

## Example

````markdown
<details>
<summary><b>About the stack</b></summary>

...the stack table, the merge order, the shared rules...

</details>

## This PR: header sorting controls

Today a product that wants sortable columns must build its own header buttons.

Now a column can be sortable. The Table shows the sort, and the product orders `content`.

```tsx
// ascending by default
const [sort, setSort] = React.useState<TableSort | null>({column: 1, direction: 'ascending'});

<Table
  heading={['Name', {title: 'Date', sortable: true}]}
  sort={sort}
  onSortChange={setSort} // next press: {column: 1, direction: 'descending'}, then null
  content={rowsSortedByTheProduct}
/>
```

Backward compatible.

Ref: #1804
````

## After you write

- Add the labels and the reviewers that the rules of the repository ask for. Do not add others.
- Read the body back with `gh pr view` and check that no text from an old plan is left.
- Read it once more as a busy, non native reader. Remove each sentence that they can skip without loss.
  Make each long or complex sentence shorter.
