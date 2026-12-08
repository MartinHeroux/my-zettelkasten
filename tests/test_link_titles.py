import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from zettelkasten.collection import targets, update_link_titles
from zettelkasten.storage import ExternalChangeError, load_note, save_note


class LinkTitleTests(unittest.TestCase):
    def test_resolves_placeholders_preserves_custom_labels_and_code(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            target = root / 'n_target.md'
            target.write_text('# A title\n')
            source = root / 'n_source.md'
            original = ('[New linked idea](n_target.md)\n'
                        '[New Linked Note](./n_target.md#section)\n'
                        '[My wording](n_target.md)\n'
                        '[New linked idea](n_other.md)\n'
                        '![New linked idea](n_target.md)\n'
                        '`[New linked idea](n_target.md)`\n'
                        '```md\n[New linked idea](n_target.md)\n```\n')
            source.write_text(original)
            recovery = root / 'recovery'
            self.assertEqual(update_link_titles(root, target, '# A [title]\n', recovery), [])
            expected = original.replace('[New linked idea](n_target.md)', '[A \\[title\\]](n_target.md)', 1)
            expected = expected.replace('[New Linked Note](./n_target.md#section)', '[A \\[title\\]](./n_target.md#section)')
            self.assertEqual(source.read_text(), expected)
            self.assertEqual(targets(expected, source, root), {target, root / 'n_other.md'})
            self.assertEqual(next(recovery.glob('*.md')).read_text(), original)
            _, digest = load_note(target)
            digest = save_note(target, '# A [title]\n', digest, recovery)
            save_note(target, '# Later title\n', digest, recovery)
            self.assertEqual(update_link_titles(root, target, '# Later title\n', recovery), [])
            self.assertEqual(source.read_text(), expected.replace(r'A \[title\]', 'Later title'))
            self.assertEqual(target.read_text(), '# Later title\n')

    def test_blank_title_waits_and_conflicts_are_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            target = root / 'n_target.md'
            source = root / 'n_source.md'
            original = '[New linked idea](n_target.md)'
            source.write_text(original)
            self.assertEqual(update_link_titles(root, target, '# \n\n## Connections', root / 'recovery'), [])
            self.assertEqual(source.read_text(), original)
            with patch('zettelkasten.storage.save_note', side_effect=ExternalChangeError):
                self.assertEqual(update_link_titles(root, target, '# Title', root / 'recovery'), [source.name])
            self.assertEqual(source.read_text(), original)
