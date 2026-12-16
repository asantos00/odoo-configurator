import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from odoo_installer.__main__ import main
from odoo_installer.lab import LabError, check_compose, docker_prefix, script
from odoo_installer.spec import PlanError, digest, load, preview, validate

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'examples' / 'factory.json'


class BlueprintTests(unittest.TestCase):
    def setUp(self):
        self.plan = load(PLAN)

    def assert_rejected(self, change, reason):
        candidate = copy.deepcopy(self.plan)
        change(candidate)
        with self.assertRaisesRegex(PlanError, reason):
            validate(candidate)

    def test_preview_is_stable_and_read_only(self):
        original = copy.deepcopy(self.plan)
        preview1 = preview(self.plan)
        preview2 = preview(load(PLAN))
        self.assertEqual(preview1, preview2)
        self.assertEqual(self.plan, original)
        self.assertEqual(preview1['plan_sha256'], digest(self.plan))
        self.assertIn('live Odoo', preview1['excluded'])

    def test_unsupported_target_and_extra_fields(self):
        self.assert_rejected(lambda p: p['target'].update(environment='production'), 'only disposable')
        self.assert_rejected(lambda p: p['target'].update(edition='enterprise'), 'only disposable')
        self.assert_rejected(lambda p: p['target'].update(major=[]), 'supported majors')
        self.assert_rejected(lambda p: p['target'].update(endpoint='https://outside.invalid'), 'unsupported')
        self.assert_rejected(lambda p: p.update(schema=True), 'expected integer')

    def test_duplicate_and_wrong_role(self):
        self.assert_rejected(lambda p: p['products'].append(p['products'][0]), 'duplicate sku')
        self.assert_rejected(lambda p: p['products'][0].update(supplier='retailer'), 'unknown supplier')
        self.assert_rejected(lambda p: p['recipes'][0]['components'].update(pack=1), 'known material')

    def test_units_and_yield(self):
        self.assert_rejected(lambda p: p['products'][0].update(unit='case'), 'kg and unit')
        self.assert_rejected(lambda p: p['products'][0].update(expiry_days=1), 'expected integer|expiry window')
        self.assert_rejected(lambda p: p['acceptance'].update(make=100.25), 'pack quantities must be whole')
        self.assert_rejected(lambda p: p['acceptance'].update(ship=100), 'ship less')
        self.assert_rejected(lambda p: p['recipes'][0]['components'].update(wrapper=0.5), 'must be whole')
        self.assert_rejected(lambda p: p['warehouse'].update(finished_hold=False), 'requires two-step')

    def test_duplicate_json_key_is_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'duplicate.json'
            path.write_text('{"schema":999,"schema":1}', encoding='utf-8')
            with self.assertRaisesRegex(PlanError, 'duplicate JSON key'):
                load(path)

    def test_user_literals_are_serialized_not_inserted_as_source(self):
        self.plan['company']['name'] = "'); raise RuntimeError('untrusted') #"
        validate(self.plan)
        generated = script(self.plan, 'apply')
        self.assertNotIn(self.plan['company']['name'], generated)
        code = generated.split('\n')[:4]
        namespace = {}
        exec('\n'.join(code), namespace)  # Only the constant decoding prelude, not Odoo execution.
        self.assertEqual(namespace['PLAN'], json.loads(json.dumps(self.plan)))

    def test_cli_passes_pull_to_lab_for_a_clean_docker_daemon(self):
        evidence = {'status': 'pass', 'odoo_image': 'odoo:19.0', 'controls': {}, 'stages': {
            'verify': {'workflow': {'produced': 100, 'shipped': 60, 'remaining': 40}},
        }}
        with patch('odoo_installer.__main__.run_lab', return_value=evidence) as lab, patch('builtins.print'):
            self.assertEqual(main(['verify', str(PLAN), '--pull', '--out', 'unused']), 0)
        lab.assert_called_once_with(self.plan, Path('unused'), pull=True)

    def test_invalid_cli_plan_stops_before_docker_and_writes_no_evidence(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            path = root / 'invalid.json'
            self.plan['target']['environment'] = 'production'
            path.write_text(json.dumps(self.plan), encoding='utf-8')
            output = root / 'evidence'
            cmd = subprocess.run([sys.executable, '-m', 'odoo_installer', 'verify', str(path), '--out', str(output)],
                                 cwd=ROOT, capture_output=True, text=True, timeout=5)
            self.assertEqual(cmd.returncode, 2)
            self.assertIn('only disposable', cmd.stderr)
            self.assertFalse(output.exists())


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            'services': {'db': {'image': 'postgres:16', 'networks': {'lab': {}},
                                'environment': {'POSTGRES_DB': 'postgres', 'POSTGRES_USER': 'odoo', 'POSTGRES_PASSWORD': 'local-lab-only'},
                                'volumes': [{'type': 'volume', 'source': 'db-data', 'target': '/var/lib/postgresql/data'}]},
                         'runner': {'image': 'odoo:19.0', 'networks': {'lab': {}},
                                    'environment': {'HOST': 'db', 'PORT': '5432', 'USER': 'odoo', 'PASSWORD': 'local-lab-only'},
                                    'volumes': [{'type': 'volume', 'source': 'odoo-data', 'target': '/var/lib/odoo'}]}},
            'networks': {'lab': {'internal': True, 'name': 'odoi-proof_lab'}},
            'volumes': {'db-data': {'name': 'odoi-proof_db-data'}, 'odoo-data': {'name': 'odoi-proof_odoo-data'}},
        }

    def test_compose_boundary_rejects_preserved_shape_mutations(self):
        check_compose(self.config, 'odoi-proof', 'odoo:19.0')
        for effect in ('network', 'disk', 'ports', 'credentials', 'extra_service'):
            data = copy.deepcopy(self.config)
            if effect == 'network':
                data['networks']['lab']['internal'] = False
            elif effect == 'disk':
                data['services']['runner']['volumes'][0].update(type='bind')
            elif effect == 'ports':
                data['services']['db']['ports'] = [{'published': '5432'}]
            elif effect == 'credentials':
                data['services']['runner']['environment']['HOST'] = 'customer.example'
            else:
                data['services']['other'] = data['services']['runner']
            with self.subTest(effect=effect), self.assertRaisesRegex(LabError, 'Compose isolation check'):
                check_compose(data, 'odoi-proof', 'odoo:19.0')

    def test_remote_docker_is_rejected(self):
        with patch.dict(os.environ, {'DOCKER_HOST': 'tcp://remote.example:2375'}):
            with self.assertRaisesRegex(LabError, 'Unset DOCKER_HOST'):
                docker_prefix()
        replies = [subprocess.CompletedProcess([], 0, 'mock\n'), subprocess.CompletedProcess([], 0, 'ssh://remote.example\n')]
        with patch.dict(os.environ, {'DOCKER_HOST': ''}), patch('odoo_installer.lab.subprocess.run', side_effect=replies):
            with self.assertRaisesRegex(LabError, 'remote/TCP Docker refused'):
                docker_prefix()


if __name__ == '__main__':
    unittest.main()
