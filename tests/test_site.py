import pytest

from conftest import OLD_PATHS


@pytest.mark.parametrize("path", OLD_PATHS)
def test_old_path_is_built(built_site, path):
    assert (built_site / path.strip("/") / "index.html").is_file()


def test_no_cart_page(built_site):
    assert not (built_site / "cart").exists()
