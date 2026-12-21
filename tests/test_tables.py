import pytest

URL = 'https://example.com/data/table.tbl'


def table_request(source, tbl_id='Table-1', title='Table-1', page_size=100, **extra):
    return {'startIdx': 0, 'pageSize': page_size, 'tbl_id': tbl_id,
            'source': source, 'id': 'IpacTableFromSource',
            'META_INFO': {'title': title, 'tbl_id': tbl_id}, **extra}


@pytest.mark.parametrize('kwargs, expected_payload', [
    # tbl_id is generated, the title comes from the URL's file name, and
    # tbl_ui_id is derived from tbl_id so set_table_options() can find the table
    ({'file_input': URL},
     {'request': table_request(URL, title='table.tbl'), 'options': {'tbl_ui_id': 'Table-1-ui'}}),
    # Display options go at the top level, next to tbl_ui_id, not in the request (FIREFLY-1631)
    ({'file_input': '${upload-dir}/t.tbl', 'tbl_id': 'wise', 'title': 'WISE', 'page_size': 50,
      'options': {'showFilters': True, 'removable': False}},
     {'request': table_request('${upload-dir}/t.tbl', tbl_id='wise', title='WISE', page_size=50),
      'options': {'tbl_ui_id': 'wise-ui', 'showFilters': True, 'removable': False}}),
    ({'file_input': URL, 'tbl_id': 't1', 'is_catalog': False, 'meta': {'custom': 'x'}, 'table_index': 2,
      'column_spec': 'ra,dec', 'filters': '"ra" > 10'},
     {'request': {**table_request(URL, tbl_id='t1', title='table.tbl', tbl_index=2, inclCols='ra,dec',
                                  filters='"ra" > 10'),
                  'META_INFO': {'title': 'table.tbl', 'tbl_id': 't1', 'CatalogOverlayType': False, 'custom': 'x'}},
      'options': {'tbl_ui_id': 't1-ui'}}),
    # Deprecated file params
    ({'url': URL, 'tbl_id': 't1', 'title': 'T'},
     {'request': table_request(URL, tbl_id='t1', title='T'), 'options': {'tbl_ui_id': 't1-ui'}}),
    ({'file_on_server': '${upload-dir}/t.tbl', 'tbl_id': 't1', 'title': 'T'},
     {'request': table_request('${upload-dir}/t.tbl', tbl_id='t1', title='T'), 'options': {'tbl_ui_id': 't1-ui'}}),
])
def test_show_table_payload(fc, kwargs, expected_payload):
    assert fc.show_table(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('table.search', expected_payload)


def test_show_table_local_file_uploaded(fc, local_file):
    fc.show_table(local_file)
    fc.dispatch.assert_called_once_with('table.search', {
        'request': table_request('${upload-dir}/local.fits', title='local.fits'),
        'options': {'tbl_ui_id': 'Table-1-ui'}})


def test_show_table_not_visible_fetches(fc):
    fc.show_table(URL, visible=False)
    fc.dispatch.assert_called_once_with('table.fetch', {
        'request': table_request(URL, title='table.tbl'), 'options': {'tbl_ui_id': 'Table-1-ui'}})


def test_show_table_target_search(fc):
    fc.show_table(target_search_info={'catalogProject': 'WISE', 'catalog': 'allwise_p3as_psd',
                                      'position': '10.68;41.27;EQ_J2000', 'SearchMethod': 'Cone',
                                      'radius': 300})
    fc.dispatch.assert_called_once_with('table.search', {
        'request': {'startIdx': 0, 'pageSize': 100, 'tbl_id': 'Table-1',
                    'id': 'GatorQuery', 'UserTargetWorldPt': '10.68;41.27;EQ_J2000',
                    'catalogProject': 'WISE', 'catalog': 'allwise_p3as_psd', 'SearchMethod': 'Cone',
                    'radius': 300, 'use': 'catalog_overlay',
                    'META_INFO': {'title': 'allwise_p3as_psd', 'tbl_id': 'Table-1'}},
        'options': {'tbl_ui_id': 'Table-1-ui'}})


def test_show_table_requires_input(fc):
    with pytest.raises(ValueError):
        fc.show_table(title='No input')
    fc.dispatch.assert_not_called()


@pytest.mark.parametrize('kwargs, expected_request', [
    ({'file_on_server': '${upload-dir}/t.tbl'}, table_request('${upload-dir}/t.tbl', page_size=1)),
    ({'file_on_server': '${upload-dir}/t.tbl', 'tbl_id': 't1', 'title': 'T', 'page_size': 10,
      'table_index': 2, 'meta': {'custom': 'x'}},
     {**table_request('${upload-dir}/t.tbl', tbl_id='t1', page_size=10, tbl_index=2),
      'META_INFO': {'title': 'T', 'tbl_id': 't1', 'custom': 'x'}}),
])
def test_fetch_table_payload(fc, kwargs, expected_request):
    assert fc.fetch_table(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('table.fetch', {'request': expected_request, 'hlRowIdx': 0})
