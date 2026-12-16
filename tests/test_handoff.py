import copy
import unittest
from pathlib import Path

from odoo_installer.handoff import render_handoff
from odoo_installer.spec import PlanError, digest, load

ROOT = Path(__file__).resolve().parents[1]


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.plan = load(ROOT / 'examples' / 'factory.json')
        plan_hash = digest(self.plan)
        self.report = {'status': 'pass', 'teardown': True, 'isolation_checked': True, 'plan_sha256': plan_hash,
                       'target': self.plan['target'], 'stages': {
                           'verify': {'stage': 'verified', 'probe_transactions_rolled_back': True,
                                      'configuration': {'version': 'unit-test-only', 'plan_sha256': plan_hash},
                                      'workflow': {'produced': 100, 'shipped': 60, 'remaining': 40,
                                                   'incoming_hold_excluded_from_stock': True,
                                                   'finished_hold_excluded_from_delivery': True, 'traceable': True}},
                           'replay': {'effect': 'unchanged'},
                       }, 'controls': {name: {'status': 'rejected'} for name in ('no_apply', 'mutant-fefo', 'mutant-bom', 'mutant-hold')}}

    def test_owner_handoff_includes_only_sandbox_proof_and_human_tasks(self):
        out = render_handoff(self.plan, self.report)
        self.assertIn('shipped **60**', out)
        self.assertIn('Human sign-off still needed', out)
        self.assertIn('not a live install', out)

    def test_reject_stale_failed_or_partial_receipts(self):
        for change in (lambda r: r.update(plan_sha256='different'),
                       lambda r: r.update(teardown=False),
                       lambda r: r.update(status='fail'),
                       lambda r: r['controls'].pop('mutant-fefo'),
                       lambda r: r['stages']['verify']['workflow'].update(shipped=5)):
            record = copy.deepcopy(self.report)
            change(record)
            with self.assertRaises(PlanError):
                render_handoff(self.plan, record)
