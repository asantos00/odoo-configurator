#!/usr/bin/env python3
"""Opt-in synthetic Claude design → validator → real Odoo acceptance smoke."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from odoo_installer.lab import run_lab
from odoo_installer.spec import PlanError, load

ROOT = Path(__file__).resolve().parents[1]

BRIEF = '''The owner has approved a synthetic Odoo 20 Community disposable lab, Portugal/EUR only.
Company: Quinta de Ensaio. Only one warehouse: Câmara de treino. Incoming and finished goods
require separate releases; use FEFO and track all materials and finished goods by lot. Supplier
vendor_ria named Fornecedor da Ria and buyer_loja named Loja de Ensaio are fictional.
Material farin in kg, supplier cost 3.65, expires after 10 days, removal 2 days before expiry.
Material carton in units, supplier cost 0.21, does not expire. Both from vendor_ria.
Sell lot-tracked product box_ria named Caixa da Ria in units at EUR 6.50 before tax, expires
after 30 days and is removed 2 days earlier. Recipe ria_v2 makes 40 boxes from 13 kg of farin
and 40 units of carton. The approved operations in order: prep (Pesar, 11 minutes) then seal
(Fechar, 9 minutes). Acceptance: make 40, ship 21 to buyer_loja, select farin to exercise FEFO.
Product display names for materials may be short synthetic names. All other requirements above
are authoritative. Return one JSON blueprint, not code fences or commentary.'''


def require(condition, label):
    if not condition:
        raise PlanError(f'Blueprint differs from the owner brief: {label}')


def grade_blueprint(plan):
    """Independent expected answers for this fixed brief, not used by the installer."""
    require(plan['target'] == {'environment': 'sandbox', 'edition': 'community', 'major': 20}, 'target')
    require(plan['company'] == {'name': 'Quinta de Ensaio', 'country': 'PT'}, 'company')
    require(plan['warehouse'] == {'name': 'Câmara de treino', 'incoming_hold': True,
                                  'finished_hold': True, 'removal': 'fefo'}, 'warehouse')
    require({p['id']: (p['name'], p['role']) for p in plan['partners']} ==
            {'vendor_ria': ('Fornecedor da Ria', 'supplier'), 'buyer_loja': ('Loja de Ensaio', 'customer')}, 'parties')
    require({p['sku']: (p['role'], p['unit'], p['price'], p['expiry_days'], p['removal_days'], p['supplier'])
             for p in plan['products']} == {'farin': ('material', 'kg', 3.65, 10, 2, 'vendor_ria'),
                                           'carton': ('material', 'unit', 0.21, 0, 0, 'vendor_ria'),
                                           'box_ria': ('finished', 'unit', 6.5, 30, 2, None)}, 'catalog')
    require(plan['recipes'] == [{'id': 'ria_v2', 'output': 'box_ria', 'quantity': 40,
                                 'components': {'farin': 13, 'carton': 40},
                                 'operations': [{'id': 'prep', 'name': 'Pesar', 'minutes': 11},
                                                {'id': 'seal', 'name': 'Fechar', 'minutes': 9}]}], 'recipe and operations')
    require(plan['acceptance'] == {'recipe': 'ria_v2', 'customer': 'buyer_loja', 'fefo_component': 'farin',
                                   'make': 40, 'ship': 21}, 'acceptance quantities')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', required=True, type=Path)
    cli.add_argument('--model', default='haiku')
    args = cli.parse_args()
    root = args.out.resolve()
    root.mkdir(parents=True, mode=0o700, exist_ok=False)
    transcript = (ROOT / '.claude/skills/odoo-design/SKILL.md').read_text(encoding='utf-8') + '\n' + (
        ROOT / 'docs/blueprint.md').read_text(encoding='utf-8')
    example = (ROOT / 'examples/factory.json').read_text(encoding='utf-8')
    system = transcript + '\n\nUse this for JSON shape only; the user brief controls all values:\n' + example
    report = {'status': 'inconclusive', 'claim': 'synthetic design to real sandbox Odoo',
              'prompt_sha256': hashlib.sha256((system + '\n' + BRIEF).encode()).hexdigest()}
    try:
        with tempfile.TemporaryDirectory(prefix='odoo-blueprint-model-') as tmp:
            result = subprocess.run(['claude', '-p', '--model', args.model, '--tools', '', '--strict-mcp-config',
                                     '--setting-sources', '', '--no-session-persistence', '--max-budget-usd', '0.40',
                                     '--system-prompt', system, '--output-format', 'json'], input=BRIEF, cwd=tmp,
                                    capture_output=True, text=True, timeout=120, check=False)
        (root / 'model.stdout.json').write_text(result.stdout, encoding='utf-8')
        (root / 'model.stderr.log').write_text(result.stderr, encoding='utf-8')
        if result.returncode:
            raise RuntimeError(f'model exited {result.returncode}')
        response = json.loads(result.stdout)
        if response.get('is_error'):
            raise RuntimeError('model reported a provider error')
        report['model_usage'] = response.get('modelUsage', {})
        report['status'] = 'fail'
        blueprint = root / 'candidate.json'
        blueprint.write_text(response['result'], encoding='utf-8')
        plan = load(blueprint)
        grade_blueprint(plan)
        report['blueprint_matches_brief'] = True
        proof = run_lab(plan, root / 'docker')
        if proof['status'] != 'pass':
            raise RuntimeError('Docker acceptance failed; see docker/report.json')
        workflow = proof['stages']['verify']['workflow']
        require((workflow['produced'], workflow['shipped'], workflow['remaining'], workflow['draft_invoice_subtotal']) ==
                (40, 21, 19, 136.5), 'independent post-run expected quantities and draft invoice')
        report['status'] = 'pass'
        report['docker_evidence'] = 'docker/report.json'
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, KeyError) as error:
        report['reason'] = str(error)
    (root / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{report["status"]}: {root / "report.json"}', flush=True)
    return int(report['status'] != 'pass')


if __name__ == '__main__':
    raise SystemExit(main())
