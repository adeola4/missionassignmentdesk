# Google Docs Behavior Notes

## create_doc.py vs recreate_doc.py

- `create_doc.py <file> "<title>"` always creates a **new** Google Doc and prints a new `DOC_ID`/`LINK`.
- `recreate_doc.py <file> <OLD_DOC_ID> "<title>"` uploads the file, copies/convert it to a **new** Google Doc, makes it public, then **deletes the old doc**.
- **The link changes.** After `recreate_doc.py`, the old `DOC_ID` returns 404. Tell the user the new link.
- For large docs (>5KB), `insertText`/`batchUpdate` silently fails. The upload-then-copy pattern is the only safe full-replace path.
- If you must preserve a doc ID, do not use `recreate_doc.py`. Edit in place with `save-to-google-doc` update path instead.
