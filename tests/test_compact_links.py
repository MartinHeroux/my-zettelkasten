import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from zettelkasten.app import EditorApp
from zettelkasten.collection import link_for
from zettelkasten.highlighting import spans


class CompactLinkTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.app = EditorApp.__new__(EditorApp)
        self.app.path = root / 'source.md'
        self.app.text = Mock()
        self.app._compact_links = {}
        self.target = root / 'n_fixed_id.md'
        self.title = 'Effect of pulse duration on recruitment: DRGS in rat A-alpha/B-fibers'

    def test_long_label_hides_tail_and_destination(self):
        markdown = link_for(self.app.path, self.target, self.title)
        link = next(span for span in spans(markdown) if span.kind == 'link')
        self.app._compact_note_link(markdown, link, {self.target: self.title})
        self.assertEqual(self.app._compact_links, {'compact_note_link_0': (self.target, self.title)})
        hidden = [call.args[1:] for call in self.app.text.tag_add.call_args_list
                  if call.args[0] == 'hidden_note_link']
        self.assertEqual(hidden[0], ('1.0+0c', '1.0+1c'))
        cutoff = self.title.rfind(' ', 24, 53)
        self.assertEqual(hidden[1], (f'1.0+{cutoff + 1}c', f'1.0+{len(markdown)}c'))

    def test_brackets_in_title_still_parse(self):
        markdown = link_for(self.app.path, self.target, 'Result [pilot]')
        link = next(span for span in spans(markdown) if span.kind == 'link')
        self.app._compact_note_link(markdown, link, {self.target: 'Result [pilot]'})
        self.assertIn('compact_note_link_0', self.app._compact_links)
        self.app.text.tag_add.assert_any_call('hidden_note_link', '1.0+8c', '1.0+9c')

    def test_other_links_and_code_stay_literal(self):
        for markdown in (
            '![Image](n_fixed_id.md)',
            '[External](https://example.com/n_fixed_id.md)',
            '[Missing](unknown.md)',
            '`[Example](n_fixed_id.md)`',
        ):
            for span in spans(markdown):
                if span.kind == 'link':
                    self.app._compact_note_link(markdown, span, {self.target: self.title})
        self.assertEqual(self.app._compact_links, {})
        self.app.text.tag_add.assert_not_called()
