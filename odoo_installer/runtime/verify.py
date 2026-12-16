"""Independent readback and transaction probes using live sandbox Odoo records."""

from datetime import timedelta
from decimal import Decimal


def inspect_configuration():
    require(get_plan_marker() == PLAN_DIGEST, 'missing or stale plan marker')
    company, wh = env.company, warehouse()
    require((company.name, company.country_id.code, company.currency_id.name, company.chart_template) ==
            (PLAN['company']['name'], 'PT', 'EUR', 'pt'), 'company, currency, or chart mismatch')
    require((wh.name, wh.reception_steps, wh.manufacture_steps) ==
            (PLAN['warehouse']['name'], 'two_steps', 'pbm_sam'), 'warehouse route mismatch')
    require(wh.lot_stock_id.removal_strategy_id.method == 'fefo', 'FEFO strategy missing')
    holds = wh.wh_input_stock_loc_id | wh.pbm_loc_id | wh.sam_loc_id
    require(len(holds) == 3 and all(str(wh.lot_stock_id.id) not in x.parent_path.split('/') for x in holds),
            'holding and staging locations must not be reserved as ordinary stock')
    require(not env['ir.mail_server'].search_count([]), 'Unexpected outbound mail server')
    for spec in PLAN['partners']:
        partner = ref('partner', spec['id'])
        require(partner.name == spec['name'] and (partner.supplier_rank if spec['role'] == 'supplier' else partner.customer_rank),
                f'partner mismatch: {spec["id"]}')
    uom = units()
    for spec in PLAN['products']:
        product = ref('product', spec['sku'])
        require(product.default_code == spec['sku'] and product.name == spec['name'] and product.tracking == 'lot'
                and product.is_storable and product.uom_id == uom[spec['unit']], f'product mismatch: {spec["sku"]}')
        require(env['product.product'].search_count([('default_code', '=', spec['sku'])]) == 1,
                f'duplicate product: {spec["sku"]}')
        require(product.use_expiration_date == bool(spec['expiry_days']) and product.expiration_time == spec['expiry_days']
                and product.removal_time == spec['removal_days'], f'expiry mismatch: {spec["sku"]}')
        if spec['supplier']:
            seller = product.seller_ids.ensure_one()
            require(seller.partner_id == ref('partner', spec['supplier']) and qty_equal(seller.price, spec['price']),
                    f'supplier mismatch: {spec["sku"]}')
        else:
            require(qty_equal(product.list_price, spec['price']), f'list price mismatch: {spec["sku"]}')
    for spec in PLAN['recipes']:
        recipe = ref('recipe', spec['id'])
        require(recipe.product_id == ref('product', spec['output']) and qty_equal(recipe.product_qty, spec['quantity'])
                and recipe[transaction_uom_field()] == recipe.product_id.uom_id, f'BoM header mismatch: {spec["id"]}')
        if release.version_info[0] == 19:
            require(recipe.consumption == 'strict', f'BoM consumption policy mismatch: {spec["id"]}')
        actual = {line.product_id.default_code: line.product_qty for line in recipe.bom_line_ids}
        require(len(recipe.bom_line_ids) == len(spec['components']) and actual == spec['components']
                and all(line[transaction_uom_field()] == line.product_id.uom_id for line in recipe.bom_line_ids),
                f'BoM components mismatch: {spec["id"]}')
        operations = recipe.operation_ids.sorted('sequence')
        require(operations.mapped('name') == [x['name'] for x in spec['operations']]
                and operations.mapped('time_cycle_manual') == [x['minutes'] for x in spec['operations']],
                f'work order configuration mismatch: {spec["id"]}')
        predecessor = env['mrp.routing.workcenter']
        for op in operations:
            require(op.blocked_by_operation_ids == predecessor, f'work order sequence mismatch: {op.name}')
            predecessor = op
    expected_managed = len(PLAN['partners']) + len(PLAN['products']) + len(PLAN['recipes'])
    managed = env['ir.model.data'].search([('module', '=', NAMESPACE)])
    require(len(managed) == expected_managed, 'managed records missing or duplicated')
    return {'version': release.version, 'managed_records': len(managed), 'stock_removal': 'fefo',
            'chart': 'pt', 'plan_sha256': PLAN_DIGEST}


def physical_qty(lot, location):
    quants = env['stock.quant'].search([('lot_id', '=', lot.id), ('location_id', '=', location.id)])
    return sum(quants.mapped('quantity'))


def new_lot(product, name, days=None):
    vals = {'name': name, 'product_id': product.id, 'company_id': env.company.id}
    if days is not None:
        vals['expiration_date'] = fields.Datetime.now() + timedelta(days=days)
    return env['stock.lot'].create(vals)


def complete(picking):
    picking.action_assign()
    require(picking.state == 'assigned', f'{picking.name} not fully reserved: {picking.state}')
    picking.move_ids.picked = True
    picking.button_validate()
    require(picking.state == 'done', f'{picking.name} did not complete')


def receive(wh, lot, quantity):
    product = lot.product_id
    seller = product.seller_ids.ensure_one()
    order = env['purchase.order'].create({
        'partner_id': seller.partner_id.id,
        'order_line': [Command.create({'product_id': product.id, 'product_qty': quantity, 'price_unit': seller.price})],
    })
    order.button_confirm()
    receipt = order.picking_ids.filtered(lambda p: p.picking_type_id == wh.in_type_id).ensure_one()
    move = receipt.move_ids.ensure_one()
    require(move.location_dest_id == wh.wh_input_stock_loc_id, 'receipt bypasses the incoming hold')
    move.move_line_ids.unlink()
    env['stock.move.line'].create({
        'picking_id': receipt.id, 'move_id': move.id, 'product_id': product.id, transaction_uom_field(): product.uom_id.id,
        'quantity': quantity, 'lot_id': lot.id, 'location_id': move.location_id.id,
        'location_dest_id': move.location_dest_id.id, 'company_id': env.company.id,
    })
    move.picked = True
    action = receipt.button_validate()
    wizard = action.get('res_model', '') if isinstance(action, dict) else ''
    require(receipt.state == 'done', f'supplier receipt not done: {product.default_code}; wizard={wizard or "none"}')
    require(qty_equal(physical_qty(lot, wh.wh_input_stock_loc_id), quantity)
            and qty_equal(physical_qty(lot, wh.lot_stock_id), 0), 'incoming hold has wrong quantities')
    release_pick = move.move_dest_ids.picking_id.filtered(lambda p: p.picking_type_id == wh.store_type_id).ensure_one()
    complete(release_pick)
    require(qty_equal(physical_qty(lot, wh.lot_stock_id), quantity)
            and qty_equal(physical_qty(lot, wh.wh_input_stock_loc_id), 0), 'supplier release did not move exact quantity')
    return receipt


def probe_workflow():
    wh = warehouse()
    case = PLAN['acceptance']
    recipe_spec = next(r for r in PLAN['recipes'] if r['id'] == case['recipe'])
    recipe = ref('recipe', case['recipe'])
    customer = ref('partner', case['customer'])
    selected, receipts = {}, {}
    quantities = {sku: float(Decimal(str(q)) * Decimal(str(case['make'])) / Decimal(str(recipe_spec['quantity'])))
                  for sku, q in recipe_spec['components'].items()}
    fefo_sku = case['fefo_component']
    fefo_item = ref('product', fefo_sku)
    older_receipt_later_expiry = new_lot(fefo_item, 'PROBE-LONG', fefo_item.expiration_time + 2)
    receive(wh, older_receipt_later_expiry, quantities[fefo_sku])
    for sku, qty in sorted(quantities.items()):
        item = ref('product', sku)
        # Pick an earlier removal date that is still in the future. In Odoo 20 a lot at
        # or beyond its removal date prompts for operator confirmation even on receipt.
        lot = new_lot(item, f'PROBE-{sku}', item.removal_time + 2 if sku == fefo_sku else None)
        receipts[sku] = receive(wh, lot, qty)
        selected[sku] = lot
    require(selected[fefo_sku].removal_date < older_receipt_later_expiry.removal_date,
            'FEFO fixture does not distinguish chronological order')

    product = recipe.product_id
    production = env['mrp.production'].create({'product_id': product.id, 'product_qty': case['make'],
                                               'bom_id': recipe.id, 'picking_type_id': wh.manu_type_id.id})
    production.action_confirm()
    issue = production.picking_ids.filtered(lambda p: p.picking_type_id == wh.pbm_type_id).ensure_one()
    complete(issue)
    for sku, qty in quantities.items():
        lines = issue.move_line_ids.filtered(lambda line: line.product_id.default_code == sku)
        require(lines.lot_id == selected[sku] and qty_equal(sum(lines.mapped('quantity')), qty),
                f'ingredient issue reserved wrong lot/quantity: {sku}')
    production.action_assign()
    require(all(move.state == 'assigned' for move in production.move_raw_ids), 'raw moves not fully assigned')
    batch = new_lot(product, 'PROBE-FINISHED')
    production.lot_producing_ids = [Command.set(batch.ids)]
    production.qty_producing = case['make']
    production.move_raw_ids.picked = True
    production.button_mark_done()
    require(production.state == 'done' and bool(production.workorder_ids)
            and all(x.state == 'done' for x in production.workorder_ids), 'manufacturing did not complete')
    require(qty_equal(physical_qty(batch, wh.sam_loc_id), case['make']) and physical_qty(batch, wh.lot_stock_id) == 0,
            'manufacturing did not put output in finished hold')

    opportunity = env['crm.lead'].create({'name': 'Synthetic installer acceptance', 'type': 'opportunity', 'partner_id': customer.id})
    sale = env['sale.order'].create({'partner_id': customer.id, 'opportunity_id': opportunity.id,
                                   'order_line': [Command.create({'product_id': product.id, 'product_uom_qty': case['ship']})]})
    sale.action_confirm()
    opportunity.action_set_won()
    delivery = sale.picking_ids.filtered(lambda p: p.picking_type_id == wh.out_type_id).ensure_one()
    delivery.action_assign()
    require(delivery.state != 'assigned' and not delivery.move_line_ids.lot_id,
            'delivery prematurely reserved an unreleased lot')
    release_pick = production.picking_ids.filtered(lambda p: p.picking_type_id == wh.sam_type_id).ensure_one()
    complete(release_pick)
    complete(delivery)
    require(delivery.move_line_ids.lot_id == batch and qty_equal(sum(delivery.move_line_ids.mapped('quantity')), case['ship']),
            'delivery did not ship exact lot and quantity')
    require(qty_equal(physical_qty(batch, wh.lot_stock_id), case['make'] - case['ship']), 'finished stock does not reconcile')
    require(qty_equal(physical_qty(older_receipt_later_expiry, wh.lot_stock_id), quantities[fefo_sku]),
            'FEFO consumed the earlier receipt instead of earlier-removal lot')
    output = production.move_finished_ids.move_line_ids.filtered(lambda line: line.lot_id == batch).ensure_one()
    require(set(output.consume_line_ids.lot_id.ids) == {lot.id for lot in selected.values()}, 'lot genealogy is incomplete')
    for sku, qty in quantities.items():
        consumed = output.consume_line_ids.filtered(lambda line: line.product_id.default_code == sku)
        require(consumed.lot_id == selected[sku] and qty_equal(sum(consumed.mapped('quantity')), qty),
                f'actual manufacturing consumption differs from the verified BoM: {sku}')
    for sku, receipt in receipts.items():
        require(receipt.move_line_ids.lot_id == selected[sku] and receipt.move_ids.purchase_line_id.order_id.state in ('purchase', 'done'),
                f'genealogy cannot reach supplier purchase: {sku}')
    invoice = sale._create_invoices().ensure_one()
    expected_price = next(p['price'] for p in PLAN['products'] if p['sku'] == product.default_code)
    require(opportunity.stage_id.is_won and invoice.state == 'draft' and invoice.move_type == 'out_invoice'
            and qty_equal(invoice.amount_untaxed, float(Decimal(str(expected_price)) * Decimal(str(case['ship'])))),
            'CRM or draft invoice did not reconcile')
    return {'incoming_hold_excluded_from_stock': True, 'fefo': selected[fefo_sku].name,
            'earlier_receipt_left_in_stock': physical_qty(older_receipt_later_expiry, wh.lot_stock_id),
            'consumed': quantities, 'supplier_receipts': {sku: receipt.name for sku, receipt in receipts.items()},
            'manufacturing': production.name, 'produced': case['make'], 'finished_hold_excluded_from_delivery': True,
            'delivery': delivery.name, 'shipped': case['ship'], 'remaining': physical_qty(batch, wh.lot_stock_id),
            'finished_lot': batch.name, 'traceable': True, 'crm_won': True, 'draft_invoice_subtotal': invoice.amount_untaxed}


class DiscardProbe(Exception):
    """Leave the installation configuration but roll back all acceptance transactions."""


def verify():
    if MODE == 'mutant-fefo':
        warehouse().lot_stock_id.removal_strategy_id = False
    if MODE == 'mutant-bom':
        recipe = ref('recipe', PLAN['acceptance']['recipe'])
        line = recipe.bom_line_ids[:1]
        line.product_qty += 1
    if MODE == 'mutant-hold':
        warehouse().reception_steps = 'one_step'
    readback = inspect_configuration()
    before = {name: env[name].search_count([]) for name in ('stock.lot', 'stock.picking', 'sale.order', 'purchase.order', 'mrp.production', 'account.move')}
    try:
        with env.cr.savepoint():
            proof = probe_workflow()
            raise DiscardProbe
    except DiscardProbe:
        pass
    require(before == {name: env[name].search_count([]) for name in before}, 'acceptance transactions escaped rollback')
    emit({'stage': 'verified', 'configuration': readback, 'workflow': proof, 'probe_transactions_rolled_back': True})


guard()
env = silent()
verify()
