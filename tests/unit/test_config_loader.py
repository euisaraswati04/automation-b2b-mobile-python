"""Unit tests for config_loader (no emulator or DB required)."""

from __future__ import annotations

import pytest

from b2b_mobile.base import config_loader


@pytest.mark.unit
def test_build_odbc_connection_string_named_instance() -> None:
    conn = config_loader.build_odbc_connection_string(
        server=r"CBTSVR-B2BDVDB\B2BDEV",
        port=1433,
        database="AOPPORTAL",
        user="portalb2bstg",
        password="secret",
    )
    assert r"SERVER=CBTSVR-B2BDVDB\B2BDEV;" in conn
    assert "1433" not in conn
    assert "DATABASE=AOPPORTAL;" in conn


@pytest.mark.unit
def test_build_odbc_connection_string_host_port() -> None:
    conn = config_loader.build_odbc_connection_string(
        server="10.14.55.189",
        port=1433,
        database="AOPPORTAL",
        user="u",
        password="p",
    )
    assert "SERVER=10.14.55.189,1433;" in conn


@pytest.mark.unit
def test_unescape_properties_backslash() -> None:
    assert config_loader._unescape_properties_value(r"CBTSVR-B2BDVDB\\B2BDEV") == r"CBTSVR-B2BDVDB\B2BDEV"


@pytest.mark.unit
def test_defaults_loaded_from_properties() -> None:
    config_loader.clear_overrides()
    config_loader.reload_config()
    assert config_loader.get_optional("order.top.code") == "C003"
    assert config_loader.get_optional("payment.channel.noFee") == "Permata"
    assert config_loader.get_optional("payment.channel.withFee") == "OVO"
