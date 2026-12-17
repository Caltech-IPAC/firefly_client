from unittest.mock import MagicMock

import pytest

from firefly_client import FireflyClient


@pytest.fixture
def fc():
    """FireflyClient instance without connecting to a server; dispatch is mocked."""
    client = object.__new__(FireflyClient)
    client.dispatch = MagicMock(return_value={'success': True})
    return client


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


@pytest.mark.parametrize('show', [
    lambda fc: fc.show_fits_image(file_input='http://example.com/image.fits', plot_id='img1'),
    lambda fc: fc.show_fits_3color(three_color_params=[{'url': 'http://example.com/r.fits'}], plot_id='img1'),
])
def test_images_start_locked(fc, show):
    # Leave GroupLocked unset so Firefly's default (locked) applies, as in the UI
    fc.is_triview = MagicMock(return_value=False)
    show(fc)
    wp_requests = fc.dispatch.call_args.args[1]['wpRequest']
    for wp_request in (wp_requests if isinstance(wp_requests, list) else [wp_requests]):
        assert 'GroupLocked' not in wp_request
        assert wp_request['plotGroupId'] == 'groupFromPython'
