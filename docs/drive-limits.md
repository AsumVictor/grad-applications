# Google Drive: what the connector can do, and how the skills work around it

| Need | Connector support | What the skills do |
|---|---|---|
| Create folders, Docs, Sheets | Yes | Used directly |
| Upload content (Markdown, xlsx, JSON) | Yes, converted to Google types on request | Essays and briefs upload as Markdown and become Docs; the Dashboard uploads as xlsx and becomes a Sheet with tabs |
| Read a file | Yes (text, Docs, Sheets, PDF, Word) | Raw stories, samples, CV, state files, the current Dashboard |
| Move or rename | Yes | Old versions go to `_old` |
| Edit the content of an existing Doc or Sheet | **No** | Every update is a new file; the old one moves to `_old` |
| Grant access to one folder only | **No**, Drive is connected as a whole | The skills restrict themselves to the root folder by rule and check a file's ancestors before touching it |
| Delete | Possible (trash), never used | Nothing is deleted |

## Consequences

- A file's ID changes when it's replaced, so the skills find the Dashboard, Story Bank and state
  files by name inside a known folder, and store only folder IDs.
- `_old` folders grow. They are safe to empty by hand when the cycle is over.
- Comments on a Doc stay on the old version when a new version is written. The essay-writer reads
  the latest version (including the user's edits) before revising.

## If a better connector appears

If a Google Docs or Sheets connector that edits in place becomes available, the Dashboard could be
updated cell by cell and essays inserted into one Doc per programme. Only `shared/drive.md` would
need to change; the CLI and data model stay the same.
