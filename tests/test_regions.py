import pytest

REGIONS = ['image;circle 202.48 47.23 10"', 'image;box 202.5 47.2 20" 20" 0']


@pytest.mark.parametrize('kwargs, expected_payload', [
    # drawLayerId is generated when not given
    ({'file_on_server': '${upload-dir}/m51.reg'},
     {'drawLayerId': 'RegionLayer-1', 'fileOnServer': '${upload-dir}/m51.reg'}),
    ({'region_data': REGIONS, 'title': 'Marks', 'region_layer_id': 'layer1', 'plot_id': 'img1'},
     {'drawLayerId': 'layer1', 'layerTitle': 'Marks', 'plotId': 'img1', 'regionAry': REGIONS}),
    # A file takes precedence over region_data
    ({'file_on_server': '${upload-dir}/m51.reg', 'region_data': REGIONS},
     {'drawLayerId': 'RegionLayer-1', 'fileOnServer': '${upload-dir}/m51.reg'}),
])
def test_overlay_region_layer_payload(fc, kwargs, expected_payload):
    assert fc.overlay_region_layer(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('DrawLayerCntlr.RegionPlot.createLayer', expected_payload)
