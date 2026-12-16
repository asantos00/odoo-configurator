import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / '.agents' / 'skills'


class SkillPackagingTests(unittest.TestCase):
    def test_project_skills_match_names_and_have_resolvable_pointers(self):
        expected = {'odoo-interview', 'odoo-design', 'odoo-install-lab', 'odoo-verify',
                    'odoo-integrations', 'odoo-deployment', 'odoo-research'}
        self.assertEqual({p.parent.name for p in SKILLS.glob('*/SKILL.md')}, expected)
        index = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
        for path in SKILLS.glob('*/SKILL.md'):
            with self.subTest(path=path.name, skill=path.parent.name):
                content = path.read_text(encoding='utf-8')
                # Deliberately use the minimal Agent Skills format: no client-specific fields or preapproved tools.
                match = re.match(r'^---\nname: ([a-z0-9]+(?:-[a-z0-9]+)*)\ndescription: ([^\n]+)\n---\n', content)
                self.assertIsNotNone(match, 'expected only name and description in the frontmatter')
                self.assertEqual(match[1], path.parent.name)
                self.assertLessEqual(len(match[1]), 64)
                self.assertLessEqual(len(match[2]), 1024)
                self.assertTrue(match[2].strip())
                self.assertIn('Done:', content)
                self.assertIn(path.relative_to(ROOT).as_posix(), index)
                for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', content):
                    if not link.startswith(('https://', 'http://')):
                        self.assertTrue((path.parent / link).exists(), link)

    def test_design_and_deployment_share_the_edition_hosting_guide(self):
        guide = ROOT / 'docs' / 'edition-hosting-and-cost.md'
        self.assertTrue(guide.is_file())
        for skill in ('odoo-design', 'odoo-deployment'):
            with self.subTest(skill=skill):
                content = (SKILLS / skill / 'SKILL.md').read_text(encoding='utf-8')
                self.assertIn(f'](../../../docs/{guide.name})', content)

    def test_lab_requires_approval_before_docker_regardless_of_skill_discovery(self):
        path = SKILLS / 'odoo-install-lab' / 'SKILL.md'
        self.assertTrue(path.is_file())
        content = path.read_text(encoding='utf-8')
        self.assertIn('Without explicit approval, stop after the offline preview.', content)
        self.assertLess(content.index('Without explicit approval'), content.index('python3 -m odoo_installer verify'))


if __name__ == '__main__':
    unittest.main()
