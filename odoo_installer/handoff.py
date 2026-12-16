"""Translate a matching sandbox receipt into a read-only business handoff."""

import html
import re
from pathlib import Path

from .spec import PlanError, digest


def clean(value):
    return re.sub(r'([\\`*_\[\]#|])', r'\\\1', html.escape(str(value), quote=False))


def render_handoff(plan, evidence):
    if not isinstance(evidence, dict):
        raise PlanError('handoff requires a structured installer report')
    expected = digest(plan)
    if (evidence.get('status') != 'pass' or evidence.get('teardown') is not True
            or evidence.get('isolation_checked') is not True
            or evidence.get('plan_sha256') != expected or evidence.get('target') != plan['target']):
        raise PlanError('handoff requires a passing, isolated report for this exact blueprint, with teardown')
    try:
        verified = evidence['stages']['verify']
        proof = verified['workflow']
        controls = evidence['controls']
        if (verified['stage'] != 'verified' or verified['configuration']['plan_sha256'] != expected
                or verified['probe_transactions_rolled_back'] is not True
                or evidence['stages']['replay']['effect'] != 'unchanged'
                or set(controls) != {'no_apply', 'mutant-fefo', 'mutant-bom', 'mutant-hold'}
                or not all(v['status'] == 'rejected' for v in controls.values())
                or proof['produced'] != plan['acceptance']['make'] or proof['shipped'] != plan['acceptance']['ship']
                or any(proof[key] is not True for key in ('incoming_hold_excluded_from_stock',
                                                        'finished_hold_excluded_from_delivery', 'traceable'))):
            raise PlanError('handoff report lacks required positive, replay or rejection evidence')
        return _format(plan, evidence, proof, verified['configuration']['version'])
    except (KeyError, TypeError, AttributeError) as error:
        raise PlanError('handoff report lacks required positive, replay or rejection evidence') from error


def _format(plan, evidence, proof, version):
    company, warehouse = clean(plan['company']['name']), clean(plan['warehouse']['name'])
    lines = [f'# Sandbox handoff: {company}', '',
             f'Odoo Community **{clean(version)}**, plan `{digest(plan)}`. '
             'This is evidence from a disposable lab, not a live install or approval to deploy.', '',
             '## What passed', '',
             f'- Replay recognized the same plan and skipped writes; separate readback checked persisted settings in {warehouse}.',
             f'- The acceptance batch made **{proof["produced"]}**, shipped **{proof["shipped"]}** and left **{proof["remaining"]}**.',
             '- Incoming and finished hold stock stayed outside ordinary reservations; earliest-removal lot was selected.',
             '- Manufactured lot traced to the supplier purchase receipts; the invoice stayed in draft.',
             '- Missing installation, wrong FEFO, wrong BoM, and wrong hold were rejected; lab was removed.', '',
             '## Settings to review in the real target staging', '',
             '1. Confirm the target version, edition and warehouse. Verify native storage locations, lots/expiry and multistep routes.',
             '2. Buy into a separate incoming hold; approve an internal transfer to release. Require a deliberate separate release for finished stock.',
             '3. Create and reconcile the products, company roles, supplier prices and these recipes. Recheck real quantities, permissions and costing.', '',
             '| SKU | Item | Role | Base unit |', '| --- | --- | --- | --- |']
    lines.extend(f'| {p["sku"]} | {clean(p["name"])} | {p["role"]} | {p["unit"]} |' for p in plan['products'])
    lines += ['', '## Recipes to verify', '']
    for recipe in plan['recipes']:
        components = ', '.join(f'{sku}: {qty}' for sku, qty in sorted(recipe['components'].items()))
        operations = ' → '.join(clean(op['name']) for op in recipe['operations'])
        lines.append(f'- **{recipe["id"]}**: {recipe["quantity"]} × {recipe["output"]}; {components}. {operations}.')
    lines += ['', '## Human sign-off still needed', '',
              '- Site operations: actual devices and routes, rejected lots, bypass permissions, partials and recall drills.',
              '- Finance and provider: valuation, production posting and certified fiscal flow. The lab tests no live connector.',
              '- Cutover owner: reconcile opening balances and stock, rehearse rollback, approve deployment and name an incident responder.', '',
              f'Local evidence project: {clean(evidence.get("project", "not recorded"))}. No live changes were made.', '']
    return '\n'.join(lines)


def write_handoff(path, plan, evidence):
    text = render_handoff(plan, evidence)
    with Path(path).open('x', encoding='utf-8') as file:
        file.write(text)
