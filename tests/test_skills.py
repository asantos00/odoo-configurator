import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / '.claude' / 'skills'


class SkillPackagingTests(unittest.TestCase):
    def test_project_skills_match_names_and_have_resolvable_pointers(self):
        expected = {'odoo-interview', 'odoo-design', 'odoo-install-lab', 'odoo-verify',
                    'odoo-integrations', 'odoo-deployment', 'odoo-research'}
        self.assertEqual({p.parent.name for p in SKILLS.glob('*/SKILL.md')}, expected)
        for path in SKILLS.glob('*/SKILL.md'):
            with self.subTest(path=path.name, skill=path.parent.name):
                content = path.read_text(encoding='utf-8')
                match = re.match(r'^---\nname: ([a-z-]+)\ndescription: ([^\n]+)\n(.*?)---\n', content, re.S)
                self.assertIsNotNone(match)
                self.assertEqual(match.group(1), path.parent.name)
                self.assertLess(len(match.group(2)), 200)
                self.assertNotIn('allowed-tools', match.group(3))
                self.assertIn('Done:', content)
                if path.parent.name == 'odoo-install-lab':
                    self.assertIn('disable-model-invocation: true', match.group(3))
                for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', content):
                    if not link.startswith(('https://', 'http://')):
                        self.assertTrue((path.parent / link).exists(), link)


if __name__ == '__main__':
    unittest.main()
