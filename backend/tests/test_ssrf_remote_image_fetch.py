"""Regression tests for the SSRF-hardened remote-image fetcher in
services/storage.py (SECURITY_CHECKLIST.md Category 4).

fetch_remote_image_sync is the only place in the backend that fetches a
user-influenced URL (e.g. routes/garage.py's vehicle_blurb, for a legacy
http(s) original_image). Its safety rests on three properties:
  1. only a host that resolves EXCLUSIVELY to public IPs is fetched;
  2. the TCP connection is PINNED to the vetted resolved IP, never re-resolved,
     so a DNS-rebinding attacker can't swap in an internal address between the
     check and the fetch;
  3. redirects are disabled, so a public host can't bounce the request to an
     internal one.

These are pure unit tests against the module's functions directly (no live
backend, DB, or network access required) so a future edit that weakens any of
these three properties (e.g. dropping the IPv4-mapped-IPv6 unwrap, or
re-enabling redirects) fails here immediately instead of only being caught by
a manual audit.
"""
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.storage import _ip_is_public, _resolve_public_ip, fetch_remote_image_sync  # noqa: E402


class TestIpIsPublic:
    def test_public_ip_allowed(self):
        assert _ip_is_public("8.8.8.8") is True
        assert _ip_is_public("1.1.1.1") is True

    def test_loopback_blocked(self):
        assert _ip_is_public("127.0.0.1") is False
        assert _ip_is_public("::1") is False

    def test_private_ranges_blocked(self):
        for ip in ("10.0.0.1", "172.16.0.1", "172.31.255.255", "192.168.1.1"):
            assert _ip_is_public(ip) is False, ip

    def test_cloud_metadata_ip_blocked(self):
        assert _ip_is_public("169.254.169.254") is False

    def test_ipv4_mapped_metadata_ip_blocked(self):
        # A DNS-rebinding-style response that maps back to the metadata IP via
        # an IPv6 wrapper must still be caught, not just the bare IPv4 form.
        assert _ip_is_public("::ffff:169.254.169.254") is False

    def test_ipv4_mapped_public_ip_allowed(self):
        assert _ip_is_public("::ffff:8.8.8.8") is True

    def test_reserved_multicast_unspecified_blocked(self):
        assert _ip_is_public("240.0.0.1") is False  # reserved
        assert _ip_is_public("224.0.0.1") is False  # multicast
        assert _ip_is_public("0.0.0.0") is False    # unspecified

    def test_garbage_input_blocked(self):
        assert _ip_is_public("not-an-ip") is False
        assert _ip_is_public("") is False


class TestResolvePublicIp:
    def test_empty_host_returns_none(self):
        assert _resolve_public_ip("") is None
        assert _resolve_public_ip(None) is None

    def test_unresolvable_host_returns_none(self):
        with patch("services.storage.socket.getaddrinfo", side_effect=OSError("no such host")):
            assert _resolve_public_ip("nonexistent.invalid") is None

    def test_public_host_resolves_to_its_ip(self):
        fake = [(2, 1, 6, "", ("93.184.216.34", 0))]
        with patch("services.storage.socket.getaddrinfo", return_value=fake):
            assert _resolve_public_ip("example.com") == "93.184.216.34"

    def test_purely_private_host_refused(self):
        fake = [(2, 1, 6, "", ("10.0.0.5", 0))]
        with patch("services.storage.socket.getaddrinfo", return_value=fake):
            assert _resolve_public_ip("internal.example") is None

    def test_mixed_public_and_private_records_refuse_whole_host(self):
        # Multi-A-record attack: a host that resolves to BOTH a public address
        # (to pass a naive check) and a private/metadata address must be
        # refused entirely, not just have the bad address silently dropped.
        fake = [
            (2, 1, 6, "", ("93.184.216.34", 0)),
            (2, 1, 6, "", ("169.254.169.254", 0)),
        ]
        with patch("services.storage.socket.getaddrinfo", return_value=fake):
            assert _resolve_public_ip("attacker-controlled.example") is None


class TestFetchRemoteImageSyncGuards:
    def test_non_http_schemes_refused(self):
        assert fetch_remote_image_sync("file:///etc/passwd") is None
        assert fetch_remote_image_sync("ftp://example.com/x.png") is None
        assert fetch_remote_image_sync("gopher://internal:70/") is None

    def test_missing_host_refused(self):
        assert fetch_remote_image_sync("http:///x.png") is None

    def test_unresolvable_or_private_host_never_opens_a_connection(self):
        # The pinned fetch now resolves every public IP of the host (CHANGELOG "News: pinned fetch tries
        # every public IP of the host") and streams a size-capped body.
        with patch("services.storage._resolve_public_ips", return_value=[]) as mock_resolve, \
                patch("services.storage.urllib3.HTTPSConnectionPool") as mock_pool, \
                patch("services.storage.urllib3.HTTPConnectionPool") as mock_http_pool:
            result = fetch_remote_image_sync("https://169.254.169.254/latest/meta-data/")
        assert result is None
        mock_resolve.assert_called_once()
        mock_pool.assert_not_called()
        mock_http_pool.assert_not_called()

    def test_connection_is_pinned_to_the_resolved_ip_not_the_hostname(self):
        # The pool must be opened against the VETTED IP, not the hostname — a
        # second DNS lookup at connect time would reopen the DNS-rebinding hole
        # this whole design exists to close. TLS verification must still target
        # the real hostname (SNI + cert hostname check).
        mock_pool_instance = MagicMock()
        resp = MagicMock(status=200, headers={"Content-Type": "image/png"})
        resp.read.return_value = b"\x89PNG\r\n\x1a\n"
        mock_pool_instance.urlopen.return_value = resp
        with patch("services.storage._resolve_public_ips", return_value=["93.184.216.34"]), \
                patch("services.storage.urllib3.HTTPSConnectionPool", return_value=mock_pool_instance) as mock_pool_cls:
            result = fetch_remote_image_sync("https://example.com/car.png")

        assert result == (b"\x89PNG\r\n\x1a\n", "image/png")
        args, kwargs = mock_pool_cls.call_args
        assert args[0] == "93.184.216.34", "connection pool must be opened against the resolved IP"
        assert kwargs.get("server_hostname") == "example.com"
        assert kwargs.get("assert_hostname") == "example.com"
        assert kwargs.get("cert_reqs") == "CERT_REQUIRED"

    def test_redirects_are_disabled(self):
        mock_pool_instance = MagicMock()
        mock_pool_instance.urlopen.return_value = MagicMock(status=200, data=b"data", headers={})
        with patch("services.storage._resolve_public_ip", return_value="93.184.216.34"), \
                patch("services.storage.urllib3.HTTPSConnectionPool", return_value=mock_pool_instance):
            fetch_remote_image_sync("https://example.com/car.png")
        _, call_kwargs = mock_pool_instance.urlopen.call_args
        assert call_kwargs.get("redirect") is False, "redirects must stay disabled — a public host could otherwise bounce to an internal one"

    def test_non_200_response_refused(self):
        mock_pool_instance = MagicMock()
        mock_pool_instance.urlopen.return_value = MagicMock(status=302, data=b"", headers={})
        with patch("services.storage._resolve_public_ip", return_value="93.184.216.34"), \
                patch("services.storage.urllib3.HTTPSConnectionPool", return_value=mock_pool_instance):
            assert fetch_remote_image_sync("https://example.com/car.png") is None

    def test_connection_error_returns_none_not_an_exception(self):
        with patch("services.storage._resolve_public_ip", return_value="93.184.216.34"), \
                patch("services.storage.urllib3.HTTPSConnectionPool", side_effect=OSError("connection refused")):
            assert fetch_remote_image_sync("https://example.com/car.png") is None
