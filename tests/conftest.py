from unittest.mock import MagicMock

import pytest

from firefly_client import FireflyClient


@pytest.fixture
def fc(monkeypatch):
    """FireflyClient in the default (triview) viewer, without connecting to a server.

    dispatch and uploads are mocked, and generated IDs are fixed to ``<item>-1``
    so expected payloads can be written out in full.
    """
    client = object.__new__(FireflyClient)
    client.firefly_viewer = FireflyClient.TRIVIEW_VIEWER
    # A fresh result per call, since methods add a 'warning' to the returned dict
    client.dispatch = MagicMock(side_effect=lambda *args, **kwargs: {'success': True})
    client.upload_file = MagicMock(return_value='${upload-dir}/local.fits')
    client.upload_data = MagicMock(return_value='${upload-dir}/stream')
    monkeypatch.setattr('firefly_client.firefly_client.gen_item_id', lambda item: f'{item}-1')
    return client


@pytest.fixture
def local_file(tmp_path):
    path = tmp_path / 'local.fits'
    path.write_bytes(b'')
    return str(path)
