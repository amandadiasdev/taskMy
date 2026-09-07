# Gift lists and embedded images

Status: Implemented

Gift lists are a separate feature from notes. A person owns a list of gift
ideas. Each idea has a required title and optional link, observation, and image.
There are no purchase states, prices, reminders, or external services.

The implementation follows the existing Python domain, application operations,
SQLite repository, Qt WebChannel bridge, and React view. GiftLists and GiftBridge
are public testing boundaries. Tests use isolated SQLite files and the real
desktop interface.

Schema version 13 adds gift_people and gift_ideas without changing existing
records. Removing a person hides the complete list. It does not overwrite each
idea's removal state, so restoring the person does not restore ideas that had
already been removed separately. Permanent deletion is only available for
trashed records and requires explicit confirmation. Deleting a person
permanently also deletes the associated ideas.

Images are embedded as base64 data URLs in SQLite TEXT columns. This increases
image storage by about one third, but keeps image data in the existing backup
package and makes complete JSON export straightforward. The application accepts
PNG, JPEG, and WebP files up to 5 MB and 20 million pixels and decodes them before
saving. The original file is not needed afterward. Opening a link delegates only
HTTP and HTTPS URLs to the system browser.

The UI follows existing theme tokens, offers explicit save controls, warns
before discarding drafts, and uses the existing trash confirmation dialog.
Gift content remains available offline. Following a web link requires the
target website to be reachable.

Validation covers persistence, edits, image independence, invalid input,
recoverable and permanent deletion, version 1 and version 12 migrations, backup
restoration, export, and real Qt WebEngine interaction in both themes.
