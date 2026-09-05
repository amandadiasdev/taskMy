import unittest

from backend.domain.category import (
    Category,
    EmptyCategoryName,
    InvalidCategoryColor,
    InvalidCategoryEmoji,
)


class CategoryDomainTests(unittest.TestCase):
    def test_category_can_be_created_with_a_name_and_color(self) -> None:
        category = Category.create("University", "#6C63FF")

        self.assertEqual(category.name, "University")
        self.assertEqual(category.color, "#6C63FF")
        self.assertEqual(category.emoji, "📁")
        self.assertFalse(category.archived)

    def test_category_emoji_can_be_changed(self) -> None:
        category = Category.create("University", "#6C63FF", "🎓")

        updated = category.change_emoji("🔬")

        self.assertEqual(category.emoji, "🎓")
        self.assertEqual(updated.emoji, "🔬")

    def test_category_rejects_an_empty_name(self) -> None:
        with self.assertRaises(EmptyCategoryName):
            Category.create("   ", "#6C63FF")

    def test_category_rejects_an_invalid_color(self) -> None:
        with self.assertRaises(InvalidCategoryColor):
            Category.create("University", "blue")

    def test_category_rejects_an_empty_emoji(self) -> None:
        with self.assertRaises(InvalidCategoryEmoji):
            Category.create("University", "#6C63FF", "  ")

    def test_category_can_be_archived_without_losing_its_data(self) -> None:
        category = Category.create("University", "#6C63FF")

        archived_category = category.archive()

        self.assertTrue(archived_category.archived)
        self.assertEqual(archived_category.name, "University")
        self.assertEqual(archived_category.color, "#6C63FF")
        self.assertEqual(archived_category.emoji, "📁")


if __name__ == "__main__":
    unittest.main()
