import pytest

IMAGE_VIEWER = 'DEFAULT_FITS_VIEWER_ID'
URL = 'https://example.com/image.fits'
HIPS_URL = 'https://irsa.ipac.caltech.edu/data/hips/CDS/2MASS/Color'


def image_payload(**wp_request):
    # No GroupLocked: Firefly's default (locked) applies, as in the UI
    return {'wpRequest': {'plotGroupId': 'groupFromPython', **wp_request},
            'useContextModifications': True, 'viewerId': IMAGE_VIEWER}


@pytest.mark.parametrize('kwargs, expected_payload', [
    ({'file_input': URL, 'plot_id': 'img1'}, image_payload(plotId='img1', url=URL)),
    # A server file reference goes in WebPlotRequest's 'file' key
    ({'file_input': '${upload-dir}/image.fits'}, image_payload(file='${upload-dir}/image.fits')),
    # Additional params are WebPlotRequest options
    ({'file_input': URL, 'Title': 'M51', 'ZoomType': 'TO_WIDTH'},
     image_payload(url=URL, Title='M51', ZoomType='TO_WIDTH')),
    # Deprecated file params
    ({'url': URL}, image_payload(url=URL)),
    ({'file_on_server': '${upload-dir}/image.fits'}, image_payload(file='${upload-dir}/image.fits')),
    # file_input is added last, so its key wins over a deprecated param of the same kind
    ({'file_input': URL, 'url': 'https://example.com/old.fits'}, image_payload(url=URL)),
    ({'file_input': '${upload-dir}/new.fits', 'file_on_server': '${upload-dir}/old.fits'},
     image_payload(file='${upload-dir}/new.fits')),
])
def test_show_fits_image_payload(fc, kwargs, expected_payload):
    assert fc.show_fits_image(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('ImagePlotCntlr.PlotImage', expected_payload)


def test_show_fits_image_local_file_uploaded(fc, local_file):
    fc.show_fits_image(local_file)
    fc.dispatch.assert_called_once_with('ImagePlotCntlr.PlotImage', image_payload(file='${upload-dir}/local.fits'))


@pytest.mark.parametrize('show', [
    lambda fc: fc.show_fits_image(URL, viewer_id='my-viewer'),
    lambda fc: fc.show_fits_3color({'url': URL}, viewer_id='my-viewer'),
    lambda fc: fc.show_hips(hips_root_url=HIPS_URL, viewer_id='my-viewer'),
], ids=['show_fits_image', 'show_fits_3color', 'show_hips'])
def test_image_viewer_id_ignored_in_triview(fc, show):
    assert 'warning' in show(fc)
    assert fc.dispatch.call_args.args[1]['viewerId'] == IMAGE_VIEWER


@pytest.mark.parametrize('kwargs, expected_wp_requests', [
    # A single dict is wrapped in a list, and defaults are filled in
    ({'three_color_params': {'url': 'https://example.com/r.fits'}, 'plot_id': 'rgb'},
     [{'url': 'https://example.com/r.fits', 'plotGroupId': 'groupFromPython', 'Title': '3 Color', 'plotId': 'rgb'}]),
    # Values set per band are kept
    ({'three_color_params': [{'url': 'https://example.com/r.fits', 'Title': 'RGB', 'plotId': 'own'},
                             {'url': 'https://example.com/g.fits'}], 'plot_id': 'rgb'},
     [{'url': 'https://example.com/r.fits', 'plotGroupId': 'groupFromPython', 'Title': 'RGB', 'plotId': 'own'},
      {'url': 'https://example.com/g.fits', 'plotGroupId': 'groupFromPython', 'Title': '3 Color', 'plotId': 'rgb'}]),
])
def test_show_fits_3color_payload(fc, kwargs, expected_wp_requests):
    assert fc.show_fits_3color(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('ImagePlotCntlr.PlotImage', {
        'wpRequest': expected_wp_requests, 'threeColor': True,
        'useContextModifications': True, 'viewerId': IMAGE_VIEWER})



@pytest.mark.parametrize('kwargs, expected_payload', [
    # plot_id is generated when not given
    ({'hips_root_url': HIPS_URL},
     {'wpRequest': {'plotGroupId': 'groupFromPython', 'hipsRootUrl': HIPS_URL, 'plotId': 'Image-1'},
      'plotId': 'Image-1', 'viewerId': IMAGE_VIEWER}),
    ({'hips_root_url': HIPS_URL, 'plot_id': 'hips1', 'Title': '2MASS',
      'hips_image_conversion': {'convertHipsToImage': True}},
     {'wpRequest': {'plotGroupId': 'groupFromPython', 'hipsRootUrl': HIPS_URL, 'Title': '2MASS', 'plotId': 'hips1'},
      'plotId': 'hips1', 'viewerId': IMAGE_VIEWER, 'hipsImageConversion': {'convertHipsToImage': True}}),
])
def test_show_hips_payload(fc, kwargs, expected_payload):
    assert fc.show_hips(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('ImagePlotCntlr.PlotHiPS', expected_payload)


def test_show_hips_without_url_does_nothing(fc):
    assert fc.show_hips(plot_id='hips1') is None
    fc.dispatch.assert_not_called()


@pytest.mark.parametrize('kwargs, expected_payload', [
    ({'plot_id': 'img1'}, {'plotId': 'img1', 'overlayColorLock': True}),
    ({'plot_id': 'img1', 'lock': True}, {'plotId': 'img1', 'overlayColorLock': True}),
    ({'plot_id': 'img2', 'lock': False}, {'plotId': 'img2', 'overlayColorLock': False}),
])
def test_lock_images_color_stretch_payload(fc, kwargs, expected_payload):
    assert fc.lock_images_color_stretch(**kwargs) == {'success': True}
    fc.dispatch.assert_called_once_with('ImagePlotCntlr.OverlayColorLocking', expected_payload)


def test_lock_images_color_stretch_requires_plot_id(fc):
    # Firefly needs a plot to find the group to lock, so plot_id has no default
    with pytest.raises(TypeError):
        fc.lock_images_color_stretch()
    fc.dispatch.assert_not_called()
