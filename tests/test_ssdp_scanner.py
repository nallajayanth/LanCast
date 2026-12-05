"""Tests for SSDP / UPnP header and XML description parsing."""

from discovery.ssdp_scanner import parse_ssdp_headers, parse_upnp_description_xml


def test_parse_ssdp_headers():
    raw = (
        "HTTP/1.1 200 OK\r\n"
        "CACHE-CONTROL: max-age=1800\r\n"
        "LOCATION: http://192.168.1.1:5000/rootDesc.xml\r\n"
        "SERVER: Linux/4.14 UPnP/1.0 MiniUPnPd/2.1\r\n"
        "\r\n"
    )
    headers = parse_ssdp_headers(raw)
    assert headers["LOCATION"] == "http://192.168.1.1:5000/rootDesc.xml"
    assert "MiniUPnPd" in headers["SERVER"]


def test_parse_upnp_description_xml():
    xml = """<?xml version="1.0"?>
    <root xmlns="urn:schemas-upnp-org:device-1-0">
      <device>
        <deviceType>urn:schemas-upnp-org:device:MediaRenderer:1</deviceType>
        <friendlyName>Living Room Samsung TV</friendlyName>
        <manufacturer>Samsung Electronics</manufacturer>
        <modelName>QN55Q80</modelName>
      </device>
    </root>"""
    meta = parse_upnp_description_xml(xml)
    assert meta["friendly_name"] == "Living Room Samsung TV"
    assert meta["manufacturer"] == "Samsung Electronics"
    assert meta["model_name"] == "QN55Q80"
    assert "MediaRenderer" in meta["device_type"]
