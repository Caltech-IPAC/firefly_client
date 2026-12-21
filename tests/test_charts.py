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

