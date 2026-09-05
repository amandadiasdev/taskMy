import unittest

from backend.domain.note import Note


class NoteDomainTests(unittest.TestCase):
    def test_note_can_be_created_with_markdown_content(self) -> None:
        note = Note.create(
            title="  Architecture notes  ",
            content_markdown="# Layers\n\n- Domain\n- Application",
        )

        self.assertEqual(note.title, "Architecture notes")
        self.assertEqual(
            note.content_markdown,
            "# Layers\n\n- Domain\n- Application",
        )
        self.assertIsNone(note.category_id)
        self.assertIsNone(note.task_id)
        self.assertIsNotNone(note.created_at)
        self.assertEqual(note.created_at, note.updated_at)

    def test_note_can_update_its_markdown_and_references(self) -> None:
        note = Note.create(
            title="Draft",
            content_markdown="Initial text",
        )

        updated_note = note.update(
            title="Final notes",
            content_markdown="## Result\n\n**Approved**",
            category_id=3,
            task_id=7,
        )

        self.assertEqual(updated_note.id, note.id)
        self.assertEqual(updated_note.title, "Final notes")
        self.assertEqual(
            updated_note.content_markdown,
            "## Result\n\n**Approved**",
        )
        self.assertEqual(updated_note.category_id, 3)
        self.assertEqual(updated_note.task_id, 7)
        self.assertEqual(updated_note.created_at, note.created_at)
        self.assertGreater(updated_note.updated_at, note.updated_at)

    def test_note_can_toggle_its_pinned_state(self) -> None:
        note = Note.create(
            title="Important note",
            content_markdown="Review before Friday",
        )

        pinned_note = note.toggle_pinned()
        unpinned_note = pinned_note.toggle_pinned()

        self.assertFalse(note.pinned)
        self.assertTrue(pinned_note.pinned)
        self.assertFalse(unpinned_note.pinned)
        self.assertGreater(pinned_note.updated_at, note.updated_at)

    def test_note_can_be_archived_and_restored_without_losing_content(self) -> None:
        note = Note.create(
            title="Reference",
            content_markdown="# Keep this content",
        ).toggle_pinned()

        archived_note = note.archive()
        restored_note = archived_note.restore()

        self.assertFalse(note.archived)
        self.assertTrue(archived_note.archived)
        self.assertFalse(restored_note.archived)
        self.assertEqual(restored_note.title, note.title)
        self.assertEqual(restored_note.content_markdown, note.content_markdown)
        self.assertTrue(restored_note.pinned)


if __name__ == "__main__":
    unittest.main()
