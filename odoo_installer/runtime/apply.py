"""Apply a validated factory blueprint in a fresh disposable database."""


def apply():
    installed_fingerprint = get_plan_marker()
    if installed_fingerprint:
        require(installed_fingerprint == PLAN_DIGEST, 'Different plan already applied; create a fresh sandbox')
        emit({'stage': 'apply', 'effect': 'unchanged', 'plan_sha256': PLAN_DIGEST})
        return
    require(not env['ir.model.data'].search_count([('module', '=', NAMESPACE)]), 'Found partial managed data')
    require(not env['sale.order'].search_count([]) and not env['purchase.order'].search_count([])
            and not env['mrp.production'].search_count([]), 'Refusing a sandbox with prior transactions')
    company = env.company
    company.write({'name': PLAN['company']['name'], 'country_id': env.ref('base.pt').id,
                   'currency_id': env.ref('base.EUR').id})
    env['account.chart.template'].try_loading('pt', company)
    settings = {'group_stock_multi_locations': True, 'group_stock_adv_location': True,
                'group_stock_production_lot': True, 'group_mrp_routings': True}
    # Odoo 20 keeps dependencies on the BoM but removes the global group toggle.
    if release.version_info[0] == 19:
        settings['group_mrp_workorder_dependencies'] = True
    env['res.config.settings'].create(settings).execute()
    wh = warehouse()
    wh.write({'name': PLAN['warehouse']['name'], 'reception_steps': 'two_steps', 'manufacture_steps': 'pbm_sam'})
    wh.wh_input_stock_loc_id.name = 'Incoming Hold'
    wh.pbm_loc_id.name = 'Production Staging'
    wh.sam_loc_id.name = 'Finished Goods Hold'
    wh.store_type_id.name = 'Release Incoming Lots'
    wh.pbm_type_id.name = 'Issue Ingredients'
    wh.sam_type_id.name = 'Release Finished Lots'
    wh.lot_stock_id.removal_strategy_id = env.ref('product_expiry.removal_fefo')

    for p in PLAN['partners']:
        mark(env['res.partner'].create({'name': p['name'], 'is_company': True, 'country_id': company.country_id.id,
                                        'supplier_rank': int(p['role'] == 'supplier'),
                                        'customer_rank': int(p['role'] == 'customer')}), 'partner', p['id'])
    uom = units()
    for p in PLAN['products']:
        values = {'name': p['name'], 'default_code': p['sku'], 'type': 'consu', 'is_storable': True,
                  'tracking': 'lot', 'uom_id': uom[p['unit']].id, 'company_id': company.id,
                  'purchase_ok': p['role'] == 'material', 'sale_ok': p['role'] == 'finished'}
        if p['expiry_days']:
            values.update(use_expiration_date=True, expiration_time=p['expiry_days'], removal_time=p['removal_days'])
        if p['supplier']:
            values.update(standard_price=p['price'], seller_ids=[Command.create({
                'partner_id': ref('partner', p['supplier']).id, 'price': p['price'], 'company_id': company.id,
            })])
        else:
            values['list_price'] = p['price']
        mark(env['product.product'].create(values), 'product', p['sku'])

    for spec in PLAN['recipes']:
        item = ref('product', spec['output'])
        bill = mark(env['mrp.bom'].create({
            'company_id': company.id, 'code': spec['id'], 'product_tmpl_id': item.product_tmpl_id.id,
            'product_id': item.id, 'product_qty': spec['quantity'], transaction_uom_field(): item.uom_id.id,
            'allow_operation_dependencies': True,
            **({'consumption': 'strict'} if release.version_info[0] == 19 else {}),
            'bom_line_ids': [Command.create({'product_id': ref('product', sku).id, 'product_qty': qty,
                                             transaction_uom_field(): ref('product', sku).uom_id.id})
                             for sku, qty in sorted(spec['components'].items())],
        }), 'recipe', spec['id'])
        predecessor = env['mrp.routing.workcenter']
        for i, op in enumerate(spec['operations'], 1):
            center = env['mrp.workcenter'].create({'name': op['name'], 'code': f'{spec["id"]}__{op["id"]}',
                                                  'company_id': company.id})
            predecessor = env['mrp.routing.workcenter'].create({
                'name': op['name'], 'workcenter_id': center.id, 'bom_id': bill.id,
                'time_cycle_manual': op['minutes'], 'sequence': i * 10,
                'blocked_by_operation_ids': [Command.set(predecessor.ids)],
            })
    set_plan_marker(PLAN_DIGEST)
    env.cr.commit()
    emit({'stage': 'apply', 'effect': 'created', 'plan_sha256': PLAN_DIGEST})


guard()
env = silent()
apply()
