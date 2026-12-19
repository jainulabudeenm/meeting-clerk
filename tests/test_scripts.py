#!/usr/bin/env python3
"""Tests for split_export.py. Each test builds its own temp folder.

The fixture, tests/fixtures/gemini-export.md, is a made-up meeting in the shape Drive's
markdown export of a "Notes by Gemini" doc takes: three tabs in one file (quick notes,
full notes, transcript), then the screenshots as base64 at the very end.

run: python3 -I tests/test_scripts.py
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'skills', 'meeting-clerk', 'split_export.py')
FIXTURE = os.path.join(HERE, 'fixtures', 'gemini-export.md')


def run(*args):
    p = subprocess.run([sys.executable, '-I', SCRIPT] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def slurp(path, mode='r'):
    with open(path, mode, **({} if 'b' in mode else {'encoding': 'utf-8'})) as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = os.path.realpath(self._t.name)
        self.out = os.path.join(self.d, '2026-03-03-roadmap-sync')

    def tearDown(self):
        self._t.cleanup()

    def p(self, *parts):
        return os.path.join(self.out, *parts)


class SplitFixture(Base):
    def setUp(self):
        super().setUp()
        self.code, self.log = run(FIXTURE, self.out)

    def test_writes_three_files_and_reports_end_time(self):
        self.assertEqual(self.code, 0, self.log)
        for name in ('quick-notes.md', 'full-notes.md', 'transcript.md'):
            self.assertTrue(os.path.isfile(self.p(name)), name)
        self.assertIn('transcript ends at 00:41:52', self.log)

    def test_each_tab_lands_in_its_own_file(self):
        quick, full, transcript = (slurp(self.p(n)) for n in ('quick-notes.md', 'full-notes.md', 'transcript.md'))
        self.assertIn('Next steps', quick)
        self.assertNotIn('Invited', quick)
        self.assertNotIn('Transcript**', quick)
        self.assertIn('Invited', full)
        self.assertNotIn('Next steps', full)
        self.assertNotIn('00:12:40', full)
        self.assertIn('00:12:40', transcript)
        self.assertIn('Transcription ended after 00:41:52', transcript)
        self.assertNotIn('Invited', transcript)

    def test_no_base64_left_anywhere(self):
        for name in ('quick-notes.md', 'full-notes.md', 'transcript.md'):
            self.assertNotIn('base64', slurp(self.p(name)), name)

    def test_images_decoded_and_linked_where_used(self):
        png = slurp(self.p('images', 'image1.png'), 'rb')
        jpg = slurp(self.p('images', 'image2.jpg'), 'rb')
        self.assertTrue(png.startswith(b'\x89PNG\r\n\x1a\n'))
        self.assertTrue(jpg.startswith(b'\xff\xd8\xff'))
        full, quick, transcript = (slurp(self.p(n)) for n in ('full-notes.md', 'quick-notes.md', 'transcript.md'))
        self.assertTrue(full.rstrip().endswith('[image1]: images/image1.png'), full)
        self.assertTrue(quick.rstrip().endswith('[image2]: images/image2.jpg'), quick)
        self.assertNotIn('image1', quick)
        self.assertNotIn('image2', full)
        self.assertNotIn('[image', transcript)

    def test_second_run_never_overwrites(self):
        write(self.p('transcript.md'), 'hand edit that must survive\n')
        with open(self.p('images', 'image1.png'), 'wb') as f:
            f.write(b'changed')
        code, log = run(FIXTURE, self.out)
        self.assertEqual(code, 0, log)
        self.assertEqual(slurp(self.p('transcript.md')), 'hand edit that must survive\n')
        self.assertEqual(slurp(self.p('images', 'image1.png'), 'rb'), b'changed')
        self.assertNotIn('wrote', log)
        self.assertIn('kept', log)

    def test_source_export_is_not_changed(self):
        self.assertIn('data:image/png;base64,', slurp(FIXTURE))


class OtherShapes(Base):
    def test_older_notes_only_doc_is_one_file(self):
        src = os.path.join(self.d, 'old.md')
        write(src, 'Mar 1, 2026\n\n## **Planning**\n\nnotes only, no tabs\n')
        code, log = run(src, self.out)
        self.assertEqual(code, 0, log)
        self.assertEqual(sorted(os.listdir(self.out)), ['full-notes.md'])
        self.assertIn("no 'Transcription ended' line found", log)

    def test_two_transcript_tabs_stop_instead_of_guessing(self):
        src = os.path.join(self.d, 'odd.md')
        tab = 'Mar 3, 2026\n\n## **Sync \\- Transcript**\n\n### **00:00:01**\n\nhi\n\n'
        write(src, '*the Quick notes tab*\n\n## **Sync**\n\n' + tab + tab)
        code, log = run(src, self.out)
        self.assertNotEqual(code, 0)
        self.assertIn('two tabs look like transcript.md', log)
        self.assertFalse(os.path.exists(self.p('transcript.md')))

    def test_undecodable_image_is_skipped_not_fatal(self):
        src = os.path.join(self.d, 'bad.md')
        write(src, 'Mar 3, 2026\n\n## **Sync**\n\n![][image1]\n\n[image1]: <data:image/png;base64,abc>\n')
        code, log = run(src, self.out)
        self.assertEqual(code, 0, log)
        self.assertIn('skipped [image1]', log)
        self.assertFalse(os.path.exists(self.p('images', 'image1.png')))

    def test_self_check(self):
        code, log = run()
        self.assertEqual(code, 0, log)
        self.assertIn('self-check ok', log)

    def test_wrong_arguments_print_usage(self):
        code, log = run('only-one-arg')
        self.assertNotEqual(code, 0)
        self.assertIn('split_export.py <downloaded.md> <meeting-folder>', log)


if __name__ == '__main__':
    unittest.main(verbosity=1)
