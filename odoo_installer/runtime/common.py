"""Shared sandbox wiring, concatenated into an Odoo shell script by the runner."""

import json
from math import isclose

from odoo import Command, fields, release

NAMESPACE = 'odoo_installer_lab'
MARKER = 'odoo_installer.lab_plan_sha256'


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def guard():
    require(env.cr.dbname == NAMESPACE, 'Refusing any database except the installer sandbox')
    require(release.version_info[0] == PLAN['target']['major'], 'Odoo runtime major does not match the plan')
    require(env['res.company'].search_count([]) == 1, 'Expected one disposable company')


def get_plan_marker():
    params = env['ir.config_parameter']
    return params.get_str(MARKER) if release.version_info[0] == 20 else params.get_param(MARKER)


def set_plan_marker(value):
    params = env['ir.config_parameter']
    if release.version_info[0] == 20:
        params.set_str(MARKER, value)
    else:
        params.set_param(MARKER, value)


def ref(kind, key):
    return env.ref(f'{NAMESPACE}.{kind}_{key}')


def mark(record, kind, key):
    env['ir.model.data'].create({'module': NAMESPACE, 'name': f'{kind}_{key}', 'model': record._name,
                                 'res_id': record.id, 'noupdate': True})
    return record


def emit(payload):
    print('INSTALLER_RESULT=' + json.dumps(payload, ensure_ascii=False, default=str), flush=True)


def warehouse():
    return env['stock.warehouse'].search([('company_id', '=', env.company.id)]).ensure_one()


def qty_equal(a, b):
    return isclose(a, b, rel_tol=0, abs_tol=0.000001)


def transaction_uom_field():
    # Odoo 20 normalizes the BoM and stock move line field name to uom_id.
    return 'uom_id' if release.version_info[0] == 20 else 'product_uom_id'


def units():
    return {'kg': env.ref('uom.product_uom_kgm'), 'unit': env.ref('uom.product_uom_unit')}


def silent():
    return env(context=dict(env.context, tracking_disable=True, mail_create_nosubscribe=True))
