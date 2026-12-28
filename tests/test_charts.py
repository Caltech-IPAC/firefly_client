import pytest

CHART_VIEWER = 'PINNED_CHART_VIEWER_ID'


def chart_payload(chart_id, chart_type, group_id, **params):
    return {'chartId': chart_id, 'chartType': chart_type, 'groupId': group_id, 'viewerId': group_id,
            'activateViewer': True, 'params': {'tbl_id': 't1', **params}}


# Charts always go to the pinned chart viewer (triview)
def test_show_xyplot_payload(fc):
    assert fc.show_xyplot(tbl_id='t1', xCol='ra', yCol='dec') == {'success': True}
    fc.dispatch.assert_called_once_with(
        'charts.data/chartAdd', chart_payload('XYPlot-1', 'scatter', CHART_VIEWER, xCol='ra', yCol='dec'))


def test_show_histogram_payload(fc):
    assert fc.show_histogram(tbl_id='t1', col='mag', numBins=20) == {'success': True}
    fc.dispatch.assert_called_once_with(
        'charts.data/chartAdd', chart_payload('Histogram-1', 'histogram', CHART_VIEWER, col='mag', numBins=20))


@pytest.mark.parametrize('method, kwargs', [
    ('show_xyplot', {'tbl_id': 't1'}),
    ('show_histogram', {'tbl_id': 't1'}),
    ('show_chart', {}),
])
def test_chart_group_id_ignored_in_triview(fc, method, kwargs):
    result = getattr(fc, method)(group_id='g1', **kwargs)
    assert 'warning' in result
    assert fc.dispatch.call_args.args[1]['groupId'] == CHART_VIEWER


@pytest.mark.parametrize('kwargs, expected_payload', [
    ({'data': [{'x': [1, 2], 'y': [3, 4]}], 'layout': {'title': 'Plot'}},
     {'chartId': 'Plotly-1', 'groupId': CHART_VIEWER, 'viewerId': CHART_VIEWER, 'activateViewer': True,
      'chartType': 'plot.ly', 'closable': True,
      'data': [{'x': [1, 2], 'y': [3, 4]}], 'layout': {'title': 'Plot'}}),
    # A given chartId is used; other params are not sent
    ({'chartId': 'my-chart', 'data': [], 'other': 'ignored'},
     {'chartId': 'my-chart', 'groupId': CHART_VIEWER, 'viewerId': CHART_VIEWER, 'activateViewer': True,
      'chartType': 'plot.ly', 'closable': True, 'data': []}),
])
def test_show_chart_payload(fc, kwargs, expected_payload):
    assert fc.show_chart(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('charts.data/chartAdd', expected_payload)


# show_spectrum sends a table search whose META_INFO makes Firefly chart the table as a spectrum
SPECTRUM_URL = 'https://example.com/data/spectrum.tbl'

SPECTRAL_AXIS = {'name': 'SpectralAxis', 'utype': 'spec:Spectrum.Data.SpectralAxis',
                 'columnRefs': [{'ref': 'wave', 'utype': 'spec:Spectrum.Data.SpectralAxis.Value'}]}
FLUX_VALUE = {'ref': 'flux', 'utype': 'spec:Spectrum.Data.FluxAxis.Value'}
FLUX_ERROR = {'ref': 'flux_err', 'utype': 'spec:Spectrum.Data.FluxAxis.Accuracy.StatError'}
FLUX_ERROR_LOW = {'ref': 'err_lo', 'utype': 'spec:Spectrum.Data.FluxAxis.Accuracy.StatErrLow'}
FLUX_ERROR_HIGH = {'ref': 'err_hi', 'utype': 'spec:Spectrum.Data.FluxAxis.Accuracy.StatErrHigh'}
TARGET_REDSHIFT = {'name': 'Target', 'utype': 'spec:Spectrum.Target',
                   'params': [{'name': 'redshift', 'datatype': 'double', 'value': '0.05',
                               'utype': 'spec:Spectrum.Target.Redshift'}]}


def flux_axis(*refs):
    return {'name': 'FluxAxis', 'utype': 'spec:Spectrum.Data.FluxAxis', 'columnRefs': list(refs)}


def spectrum_table_request(spectrum_meta, tbl_id='Table-1', title='spectrum.tbl', **extra_meta):
    return {'startIdx': 0, 'pageSize': 100, 'tbl_id': tbl_id, 'source': SPECTRUM_URL, 'id': 'IpacTableFromSource',
            'META_INFO': {'title': title, 'tbl_id': tbl_id, **extra_meta, **spectrum_meta}}


def spectrum_request(groups, **kwargs):
    """Request for a spectrum whose columns are named, through SpectrumDM groups."""
    return spectrum_table_request({'utype': 'spec:Spectrum', 'tbl.groups': groups}, **kwargs)


def hinted_request(**kwargs):
    """Request for a spectrum without named columns: Firefly uses the table's SpectrumDM or guesses."""
    return spectrum_table_request({'DATA_TYPE_HINT': 'spectrum'}, **kwargs)


@pytest.mark.parametrize('kwargs, expected_request', [
    # No columns named
    ({}, hinted_request()),
    ({'tbl_id': 'spec', 'meta': {'custom': 'x', 'DATA_TYPE_HINT': 'other'}},
     hinted_request(tbl_id='spec', custom='x')),
])
def test_show_spectrum_without_columns_payload(fc, kwargs, expected_request):
    assert fc.show_spectrum(SPECTRUM_URL, **kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('table.search', {
        'request': expected_request,
        'options': {'tbl_ui_id': f"{expected_request['tbl_id']}-ui"}})


@pytest.mark.parametrize('kwargs, expected_request', [
    ({}, spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE)])),
    ({'flux_err_col': 'flux_err'}, spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE, FLUX_ERROR)])),
    ({'flux_err_col': ('err_lo', 'err_hi')},
     spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE, FLUX_ERROR_LOW, FLUX_ERROR_HIGH)])),
    ({'redshift': 0.05}, spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE), TARGET_REDSHIFT])),
    # redshift=0 is a real redshift, not a missing one
    ({'redshift': 0},
     spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE),
                       {**TARGET_REDSHIFT, 'params': [{**TARGET_REDSHIFT['params'][0], 'value': '0.0'}]}])),
    # a value castable to float is sent as that float
    ({'redshift': '0.05'}, spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE), TARGET_REDSHIFT])),
    # show_table parameters pass through, and the user's meta is kept alongside the spectrum's
    ({'tbl_id': 'spec', 'title': 'My spectrum', 'meta': {'custom': 'x'}},
     spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE)], tbl_id='spec', title='My spectrum', custom='x')),
    # the spectrum's entries win over the same keys in the user's meta
    ({'meta': {'utype': 'other', 'tbl.groups': []}}, spectrum_request([SPECTRAL_AXIS, flux_axis(FLUX_VALUE)])),
])
def test_show_spectrum_payload(fc, kwargs, expected_request):
    assert fc.show_spectrum(SPECTRUM_URL, 'wave', 'flux', **kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('table.search', {
        'request': expected_request,
        'options': {'tbl_ui_id': f"{expected_request['tbl_id']}-ui"}})


@pytest.mark.parametrize('redshift', [float('nan'), float('inf'), 'abc', [0.05]])
def test_show_spectrum_invalid_redshift(fc, redshift):
    with pytest.raises(ValueError):
        fc.show_spectrum(SPECTRUM_URL, 'wave', 'flux', redshift=redshift)
    fc.dispatch.assert_not_called()


@pytest.mark.parametrize('kwargs', [
    {'spectral_col': 'wave'},
    {'flux_col': 'flux'},
    {'flux_err_col': 'flux_err'},
    {'redshift': 0.05},
    {'redshift': 0},
])
def test_show_spectrum_invalid_columns(fc, kwargs):
    with pytest.raises(ValueError):
        fc.show_spectrum(SPECTRUM_URL, **kwargs)
    fc.dispatch.assert_not_called()
