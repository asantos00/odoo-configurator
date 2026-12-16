"""Strict schema and pure plan compiler. Unknown capabilities fail closed."""

import hashlib
import json
import math
import re
from decimal import Decimal
from pathlib import Path


class PlanError(ValueError):
    """The plan is unsafe, ambiguous, or outside this installer's scope."""


KEY = re.compile(r'[a-z][a-z0-9_]{0,39}\Z')
MODULES = ('crm', 'sale_management', 'sale_crm', 'sale_stock', 'purchase_stock', 'mrp', 'product_expiry', 'l10n_pt')
VERSIONS = {19, 20}


def need(ok, path, message):
    if not ok:
        raise PlanError(f'{path}: {message}')


def fields(obj, path, *names):
    need(type(obj) is dict, path, 'expected object')
    missing = set(names) - obj.keys()
    extra = obj.keys() - set(names)
    need(not (missing or extra), path, f'missing={sorted(missing)}; unsupported={sorted(extra)}')


def text(value, path, limit=120):
    need(type(value) is str and 0 < len(value) <= limit and value == value.strip()
         and all(ord(c) >= 32 for c in value) and value.isprintable(), path, 'expected nonblank label')


def key(value, path):
    need(type(value) is str and KEY.fullmatch(value), path, 'use a lower-case stable ID (letters, digits, underscore)')


def number(value, path, *, zero=False, upper=100_000):
    need(type(value) in (int, float) and 0 <= value <= upper and math.isfinite(value)
         and (zero or value > 0) and Decimal(str(value)).as_tuple().exponent >= -2,
         path, f'expected {"nonnegative" if zero else "positive"} finite number ≤ {upper} with at most 2 decimals')


def integer(value, path, low, high):
    need(type(value) is int and low <= value <= high, path, f'expected integer {low}–{high}')


def keyed(rows, path, id_field, *, limit=100):
    need(type(rows) is list and 0 < len(rows) <= limit, path, f'expected 1–{limit} records')
    result = {}
    for i, row in enumerate(rows):
        at = f'{path}[{i}]'
        need(type(row) is dict and id_field in row, at, f'missing {id_field}')
        identifier = row[id_field]
        key(identifier, f'{at}.{id_field}')
        need(identifier not in result, at, f'duplicate {id_field} {identifier}')
        result[identifier] = row
    return result


def validate(plan):
    fields(plan, 'plan', 'schema', 'target', 'company', 'warehouse', 'partners', 'products', 'recipes', 'acceptance')
    integer(plan['schema'], 'schema', 1, 1)
    target = plan['target']
    fields(target, 'target', 'environment', 'edition', 'major')
    need(target['environment'] == 'sandbox' and target['edition'] == 'community', 'target',
         'only disposable Community sandboxes are supported; there is no production adapter')
    need(type(target['major']) is int and target['major'] in VERSIONS, 'target.major', 'supported majors: 19, 20')
    company, warehouse = plan['company'], plan['warehouse']
    fields(company, 'company', 'name', 'country')
    text(company['name'], 'company.name')
    need(company['country'] == 'PT', 'company.country', 'this pack verifies the Portuguese chart only; no fiscal issuance')
    fields(warehouse, 'warehouse', 'name', 'incoming_hold', 'finished_hold', 'removal')
    text(warehouse['name'], 'warehouse.name')
    need(warehouse['incoming_hold'] is True and warehouse['finished_hold'] is True and warehouse['removal'] == 'fefo',
         'warehouse', 'this pack requires two-step receiving, three-step production, and FEFO')

    partners = keyed(plan['partners'], 'partners', 'id')
    for identifier, value in partners.items():
        at = f'partners.{identifier}'
        fields(value, at, 'id', 'name', 'role')
        text(value['name'], f'{at}.name')
        need(value['role'] in ('supplier', 'customer'), at, 'role must be supplier or customer')

    products = keyed(plan['products'], 'products', 'sku')
    for sku, value in products.items():
        at = f'products.{sku}'
        fields(value, at, 'sku', 'name', 'role', 'unit', 'price', 'expiry_days', 'removal_days', 'supplier')
        text(value['name'], f'{at}.name')
        need(value['role'] in ('material', 'finished'), at, 'expected material or finished')
        need(value['unit'] in ('kg', 'unit'), at, 'only kg and unit are implemented')
        number(value['price'], f'{at}.price', zero=value['role'] == 'material')
        integer(value['expiry_days'], f'{at}.expiry_days', 0, 3650)
        integer(value['removal_days'], f'{at}.removal_days', 0, max(0, value['expiry_days'] - 1))
        if value['role'] == 'material':
            key(value['supplier'], f'{at}.supplier')
            need(value['supplier'] in partners and partners[value['supplier']]['role'] == 'supplier', at, 'unknown supplier')
        else:
            need(value['supplier'] is None, at, 'finished item must have a null supplier')

    recipes = keyed(plan['recipes'], 'recipes', 'id', limit=30)
    outputs = set()
    for identifier, recipe in recipes.items():
        at = f'recipes.{identifier}'
        fields(recipe, at, 'id', 'output', 'quantity', 'components', 'operations')
        key(recipe['output'], f'{at}.output')
        item = products.get(recipe['output'])
        need(item and item['role'] == 'finished', at, 'recipe output must be a known finished SKU')
        need(recipe['output'] not in outputs, at, 'multiple active recipes per product are unsupported')
        outputs.add(recipe['output'])
        number(recipe['quantity'], f'{at}.quantity')
        if item['unit'] == 'unit':
            need(int(recipe['quantity']) == recipe['quantity'], at, 'unit output must be whole')
        components = recipe['components']
        need(type(components) is dict and 0 < len(components) <= 25, at, 'components must map 1–25 SKUs to quantities')
        for sku, qty in components.items():
            key(sku, f'{at}.components')
            need(sku in products and products[sku]['role'] == 'material', at, f'{sku}: only known material SKUs can be components')
            number(qty, f'{at}.components.{sku}')
            if products[sku]['unit'] == 'unit':
                need(int(qty) == qty, at, f'{sku}: component unit quantities must be whole')
        for code, op in keyed(recipe['operations'], f'{at}.operations', 'id', limit=15).items():
            fields(op, f'{at}.operations.{code}', 'id', 'name', 'minutes')
            text(op['name'], f'{at}.operations.{code}.name')
            integer(op['minutes'], f'{at}.operations.{code}.minutes', 1, 10080)
    need(outputs == {sku for sku, item in products.items() if item['role'] == 'finished'}, 'recipes', 'each finished product needs one recipe')

    case = plan['acceptance']
    fields(case, 'acceptance', 'recipe', 'customer', 'fefo_component', 'make', 'ship')
    for label in ('recipe', 'customer', 'fefo_component'):
        key(case[label], f'acceptance.{label}')
    need(case['recipe'] in recipes, 'acceptance.recipe', 'unknown recipe')
    need(case['customer'] in partners and partners[case['customer']]['role'] == 'customer', 'acceptance.customer', 'unknown customer')
    recipe = recipes[case['recipe']]
    material = case['fefo_component']
    need(material in recipe['components'] and products[material]['expiry_days'] >= 4, 'acceptance.fefo_component',
         'select a recipe component with at least four days of expiry window')
    number(case['make'], 'acceptance.make')
    number(case['ship'], 'acceptance.ship')
    need(case['ship'] < case['make'], 'acceptance.ship', 'ship less than the manufactured quantity so remaining stock is measurable')
    if products[recipe['output']]['unit'] == 'unit':
        need(all(int(case[name]) == case[name] for name in ('make', 'ship')), 'acceptance', 'pack quantities must be whole')
    # Require exact fixture quantities; don't silently accept unit/rounding changes during verification.
    for sku, qty in recipe['components'].items():
        scaled = Decimal(str(qty)) * Decimal(str(case['make'])) / Decimal(str(recipe['quantity']))
        step = Decimal('1') if products[sku]['unit'] == 'unit' else Decimal('0.01')
        need(scaled % step == 0, 'acceptance.make', f'{sku}: scaled component quantity is not an exact multiple of {step}')
    return plan


def unique_pairs(pairs):
    obj = {}
    for name, value in pairs:
        need(name not in obj, name, 'duplicate JSON key')
        obj[name] = value
    return obj


def load(path):
    raw = Path(path).read_bytes()
    need(len(raw) <= 256 * 1024, 'plan', 'file exceeds the 256 KiB sandbox plan limit')
    return validate(json.loads(raw, object_pairs_hook=unique_pairs))


def canonical(plan):
    return json.dumps(plan, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def digest(plan):
    return hashlib.sha256(canonical(plan).encode()).hexdigest()


def preview(plan):
    return {
        'mode': 'offline_preview', 'target': plan['target'], 'plan_sha256': digest(plan), 'install_modules': MODULES,
        'set_company': plan['company'], 'set_warehouse': plan['warehouse'],
        'create_partners': [{k: row[k] for k in ('id', 'name', 'role')} for row in plan['partners']],
        'create_products': plan['products'], 'create_recipes': plan['recipes'], 'test_case': plan['acceptance'],
        'excluded': ['live Odoo', 'fiscal issuance', 'hardware', 'automated quality approval', 'third-party addons'],
    }
