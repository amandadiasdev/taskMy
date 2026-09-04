import unittest

from taskmy.domain.note import Note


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


if __name__ == "__main__":
    unittest.main()
