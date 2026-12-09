import io
from unittest.mock import MagicMock

import pytest

from firefly_client import FireflyClient


@pytest.fixture
def fc():
    """FireflyClient instance without connecting to a server; uploads are mocked."""
    client = object.__new__(FireflyClient)
    client.upload_file = MagicMock(return_value='${upload-dir}/local.fits')
    client.upload_data = MagicMock(return_value='${upload-dir}/stream')
    return client


@pytest.fixture
def local_file(tmp_path):
    path = tmp_path / 'local.fits'
    path.write_bytes(b'')
    return str(path)


@pytest.mark.parametrize('url', [
    'http://example.com/data/image.fits',
    'https://example.com/data/table.tbl?format=ipac',
    'HTTPS://example.com/data/image.fits',
    's3://nasa-irsa-spitzer/spitzer/seip/image.fits',
    'S3://nasa-irsa-spitzer/spitzer/seip/image.fits',
])
def test_payload_remote_url_passed_through(fc, url):
    assert fc.get_payload_from_file(url) == {'url': url}
    fc.upload_file.assert_not_called()


def test_payload_local_file_uploaded(fc, local_file):
    assert fc.get_payload_from_file(local_file) == {'fileOnServer': '${upload-dir}/local.fits'}
    fc.upload_file.assert_called_once_with(local_file)


def test_payload_server_file_reference(fc):
    ref = '${upload-dir}/already-uploaded.fits'
    assert fc.get_payload_from_file(ref) == {'fileOnServer': ref}


def test_payload_file_like_object_uploaded(fc):
    stream = io.BytesIO(b'data')
    assert fc.get_payload_from_file(stream) == {'fileOnServer': '${upload-dir}/stream'}
    fc.upload_data.assert_called_once_with(stream, 'UNKNOWN')


@pytest.mark.parametrize('bad_input', [
    'ftp://example.com/image.fits',  # unsupported scheme
    's3:/bucket/key.fits',           # malformed s3 url
    'not/an/existing/file.fits',     # nonexistent local path
    123,                             # not a str or file-like object
])
def test_payload_invalid_input(fc, bad_input):
    with pytest.raises(ValueError):
        fc.get_payload_from_file(bad_input)


@pytest.mark.parametrize('file_input, expected', [
    ('https://example.com/data/table.tbl?format=ipac', 'table.tbl'),  # query params removed
    ('https://example.com/cgi-bin/query', None),                      # no extension -> no title
    ('s3://nasa-irsa-spitzer/spitzer/seip/image.fits', 'image.fits'),
    ('S3://nasa-irsa-spitzer/spitzer/seip/image.fits', 'image.fits'),
    ('${upload-dir}/already-uploaded.fits', None),
    (io.BytesIO(b'data'), None),
])
def test_title_from_file(fc, file_input, expected):
    assert fc.get_title_from_file(file_input) == expected


def test_title_from_local_file(fc, local_file):
    assert fc.get_title_from_file(local_file) == 'local.fits'
