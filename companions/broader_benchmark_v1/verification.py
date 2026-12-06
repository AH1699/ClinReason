"""Reproduce the writer's report construction order without changing saved reports."""
def check_report(module, closeout, saved_report, saved_readout):
    rebuilt = module.build(closeout)
    if rebuilt != saved_report:
        raise ValueError('Saved report differs from rebuilt report')
    # runner renders this fresh object before JSON serialization sorts its keys.
    if module.render(rebuilt, closeout) != saved_readout:
        raise ValueError('Original writer readout differs')
    return {'report_equal': True, 'original_readout_equal': True,
            'readout_order_source': 'fresh report.build(closeout), identical to original runner'}
