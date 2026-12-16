import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from odoo_installer.research import AUTHORITIES, locate, read_index, source
from odoo_installer.spec import PlanError

ROOT = Path(__file__).resolve().parents[1]


class ResearchTests(unittest.TestCase):
    def test_selects_versioned_native_sources_for_sector_questions(self):
        queries = {'rastrear lote de chouriço com validade': 'perishable-stock',
                   'MTO vs expiry reorder buffer and reordering rules': 'replenishment-and-warehouse',
                   'subcontracting actual costing and by products': 'manufacturing-costing',
                   'preço wholesale e tabela de preços': 'wholesale-pricing-and-units',
                   'balança com weighted barcode and printer': 'retail-and-hardware',
                   'loja online PrestaShop variant sync': 'prestashop-and-store-sync',
                   'DPD Portugal shipping label': 'carrier-and-labels',
                   'TOConline fiscal duplicate invoice': 'finance-fiscal-and-banking',
                   'project billing and timesheets': 'services-and-recurring-sales',
                   'OpenUpgrade migration and staging': 'migration-and-release',
                   'OCA plugin manifest': 'addon-discovery-and-review',
                   'connector API transaction and webhook retry': 'connector-development'}
        for query, expected in queries.items():
            with self.subTest(query=query):
                result = locate(query, 20, 'sh')
                self.assertEqual(result['routes'][0]['id'], expected)
                self.assertLessEqual(len(result['routes']), 3)
                versioned = [s for s in result['routes'][0]['sources'] if '/documentation/' in s['url']]
                self.assertTrue(all('/20.0/' in s['url'] for s in versioned))

    def test_online_is_research_not_addon_compatibility(self):
        result = locate('third party plugin', 19, 'online')
        self.assertIn('cannot install third-party code addons', ' '.join(result['limits']))
        self.assertIn('/19.0/', next(s for s in result['routes'][0]['sources']
                                     if '/documentation/' in s['url'])['url'])
        self.assertNotIn('compatible', result['status'])

    def test_nonmatch_does_not_invent_a_module_or_transmit_input(self):
        with patch('socket.create_connection', side_effect=AssertionError('unexpected network call')):
            result = locate('nonexistent_zxy_private_alias', 20, 'self-hosted')
        self.assertEqual(result['status'], 'no_index_match')
        self.assertEqual(result['routes'], [])
        self.assertGreaterEqual(len(result['start_here']), 4)
        self.assertNotIn('nonexistent_zxy_private_alias', json.dumps(result))

    def test_registry_urls_are_public_versionable_authority_routed(self):
        catalog = read_index()
        rows = catalog['directory'] + [s for lane in catalog['routes'] for s in lane['sources']]
        self.assertEqual(len({lane['id'] for lane in catalog['routes']}), len(catalog['routes']))
        for row in rows:
            for version in (19, 20):
                item = source(row, version)
                self.assertIn(item['authority'], AUTHORITIES)
                self.assertTrue(item['url'].startswith('https://'))
                if '/documentation/' in item['url']:
                    self.assertIn(f'/documentation/{version}.0/', item['url'])
        with self.assertRaises(PlanError):
            source({'title': 'untrusted', 'authority': 'official-docs',
                    'url': 'https://www.odoo.com@untrusted.invalid/path'}, 20)
        with self.assertRaises(PlanError):
            locate('api', 18, 'online')

    def test_cli_returns_provider_and_source_routes_without_docker(self):
        cmd = subprocess.run([sys.executable, '-m', 'odoo_installer', 'research', 'TOConline fiscal connector',
                              '--major', '20', '--hosting', 'sh'], cwd=ROOT, capture_output=True, text=True, timeout=5)
        self.assertEqual(cmd.returncode, 0, cmd.stderr)
        sources = json.loads(cmd.stdout)['routes'][0]['sources']
        self.assertTrue(any(x['authority'] == 'provider-docs' and 'toconline.pt' in x['url'] for x in sources))
