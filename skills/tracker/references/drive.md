# Working with the applicant's Google Drive

Every grad-applications skill reads and writes the same Drive folder the same way. Follow this
guide exactly: it is what keeps the user's files safe.

## What the Drive connector can and cannot do

It can search, read, create files and folders, upload content, copy, and move or rename files.
It **cannot edit the content of an existing Doc or Sheet**. So the skills never edit in place:
they write a new file and move the old one into an `_old` folder. Nothing is ever deleted or
trashed, and nothing is ever shared with anyone.

## Rules

- **Work only inside the applicant's root folder** ("Graduate Applications YYYY"). Before you
  move or replace any file, check it is inside the root: search with
  `'<root_id>' in ancestors and title = '<title>'`. If a file you were asked to touch is outside
  the root, stop and ask.
- **Never edit or move anything in `1 Raw Stories`, `2 Writing Samples` or `3 Documents`.** Those
  are the user's originals. Read them only.
- **Never delete, trash or share** a file, and never change permissions.
- **Create the new file first, then move the old one.** If anything fails in between, the user
  has two copies, never zero.
- Titles: letters, digits, spaces and `. _ -` only (`grad.py` makes safe names for programmes).

## Finding the root folder

1. Search: `title contains 'Graduate Applications' and mimeType = 'application/vnd.google-apps.folder' and owner = 'me'`.
2. One match: use it. Several (different years, or a copy): ask which, naming each by title.
   None: run the grad-setup skill.
3. Find `_system` inside it: `parentId = '<root_id>' and title = '_system'`.
4. After reading profile.json, check `drive.root_folder_id` matches the folder you found.
   If not, stop and ask: the user may have copied the folder.

## Reading the state

The state is four JSON files in `_system`: `profile.json`, `stories.json`, `programs.json`,
`people.json`. Read only the ones the task needs.

1. Find each file: `parentId = '<system_id>' and title = 'programs.json'`. If two have the same
   title, use the newest by `modifiedTime` and mention the duplicate once.
2. Read it with `read_file_content`. Save the text exactly, unchanged, to a local working folder,
   for example `~/grad-work/<year>/_system/programs.json`.
3. Run `python scripts/grad.py --state ~/grad-work/<year>/_system validate`. If a file does not
   parse as JSON, read it again with `download_file_content` (it returns base64), decode it with
   Python into the same path, and validate again.

Never retype or "clean up" the JSON by hand. Change it only through `grad.py`.

## Writing the state back

For each JSON file a command reports under `written`:

1. Compute its SHA-256: `sha256sum <path>`.
2. `create_file` with `title` = the file name (e.g. `programs.json`), `parentId` = the `_system`
   ID, `contentMimeType` = `application/json`, `disableConversionToGoogleType` = true, and
   `base64Content` = `sha256:<hex>:<absolute path>` (a file reference: the app fills in the bytes).
3. Move the previous file into `_system/_old` with `update_file` (`parentId`), renaming it
   `programs YYYY-MM-DD HHMM.json`.

## The Dashboard and Story Bank sheets

They are views, rebuilt from the state each time. Before rebuilding the Dashboard:

1. Read the current Dashboard with `read_file_content` and look at the **Checklist** tab's Status
   and Notes columns and each **Rank** tab's Status column. Where the user changed a value by hand,
   apply it to the state first (`grad.py set <ID> --set status=done`), so their edit survives.
   The ID column on the Checklist tab tells you which item a row is.
2. `python scripts/grad.py --state <dir> render --out <dir>/../render`.
3. Upload `Dashboard.xlsx` with `title` = `Dashboard`, `parentId` = root,
   `contentMimeType` = `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
   (conversion on, so it becomes a Google Sheet with tabs) and the file reference as above.
4. Move the old Dashboard into the root's `_old`, renamed `Dashboard YYYY-MM-DD HHMM`.
5. Same for `Story Bank.xlsx` when stories changed.

Tell the user, once, that the Dashboard is rebuilt by Claude: edits to Status and Notes are kept,
other hand edits are not.

## Writing a Doc (briefs, essays, recommender briefs)

1. Write the content as Markdown to a local file.
2. `create_file` with `contentMimeType` = `text/markdown`, conversion on, the file reference as
   `base64Content`, `parentId` = the target folder, and the title. If Markdown is refused, use
   `text/plain`.
3. Replacing an earlier version: create the new one first (`Statement of Purpose v2`), then move
   the old one into that folder's `_old` (create `_old` there if missing).

## Folders for programmes and scholarships

`python scripts/grad.py --state <dir> folder-name P003` gives the parent folder and name. Create
the folder if a search under the parent finds none, and store its ID:
`grad.py set P003 --set folder_id=<id>`.

## If Drive isn't connected

If no Google Drive tools exist (check with tool search for "Google Drive"), say: "This needs your
Google Drive connected. Connect Google Drive in Claude's connector settings, then ask again."
Don't continue without it. In Claude Code without a Drive connector, the same layout can live in a
local folder; use the folder path as the root and copy files instead of uploading.
