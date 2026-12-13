#!/usr/bin/env python3
"""Focused, network-free regression tests for upload_to_stitch.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch


sys.dont_write_bytecode = True
SCRIPT = pathlib.Path(__file__).with_name("upload_to_stitch.py")
SPEC = importlib.util.spec_from_file_location("upload_to_stitch", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {SCRIPT}")
UPLOAD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UPLOAD)


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200) -> None:
        self.body = body
        self.status = status

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def getcode(self) -> int:
        return self.status

    def read(self) -> bytes:
        return self.body


class UploadValidationTests(unittest.TestCase):
    def assert_rejected(self, operation) -> None:
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            operation()

    def test_project_id_accepts_resource_prefix_and_blocks_path_injection(self) -> None:
        self.assertEqual(UPLOAD._normalize_project_id("projects/team_42-prod"), "team_42-prod")
        self.assert_rejected(lambda: UPLOAD._normalize_project_id("projects/../attacker"))
        self.assert_rejected(lambda: UPLOAD._normalize_project_id("project?x=1"))
        self.assert_rejected(lambda: UPLOAD._normalize_project_id(""))

    def test_api_url_accepts_supported_endpoints_and_rejects_credential_leaks(self) -> None:
        self.assertEqual(
            UPLOAD._normalize_api_url("https://stitch.googleapis.com/mcp/v2/"),
            "https://stitch.googleapis.com",
        )
        self.assertEqual(
            UPLOAD._normalize_api_url("https://staging-stitch.sandbox.googleapis.com"),
            "https://staging-stitch.sandbox.googleapis.com",
        )
        for url in (
            "http://stitch.googleapis.com",
            "https://attacker.example",
            "https://user:password@stitch.googleapis.com",
            "https://stitch.googleapis.com/?token=secret",
            "https://stitch.googleapis.com/other/path",
            "https://stitch.googleapis.com:444",
            "https://[::1",
        ):
            with self.subTest(url=url):
                self.assert_rejected(lambda url=url: UPLOAD._normalize_api_url(url))

    def test_invalid_api_url_errors_do_not_echo_credentials_or_query_values(self) -> None:
        for url, secret in (
            ("http://user:password@stitch.googleapis.com/?token=private", "password"),
            ("https://stitch.googleapis.com/private-token", "private-token"),
        ):
            with self.subTest(url=url):
                output = io.StringIO()
                with contextlib.redirect_stdout(output), self.assertRaises(SystemExit):
                    UPLOAD._normalize_api_url(url)
                self.assertNotIn(secret, output.getvalue())

    def test_environment_key_is_supported_without_command_line_secret(self) -> None:
        args = ["--project-id", "p1", "--file-path", "design.md"]
        with patch.dict(os.environ, {"STITCH_API_KEY": "environment-key"}):
            self.assertEqual(UPLOAD.parse_args(args).api_key, "environment-key")
            self.assertTrue(UPLOAD.parse_args(args).create_screen_instances)
            self.assertFalse(
                UPLOAD.parse_args([*args, "--no-create-screen-instances"]).create_screen_instances
            )
            self.assertTrue(
                UPLOAD.parse_args([*args, "--no-create-screen-instances", "--create-screen-instances"])
                .create_screen_instances
            )
        with patch.dict(os.environ, {"STITCH_API_KEY": "environment-key"}):
            self.assertEqual(
                UPLOAD.parse_args([*args, "--api-key", "explicit-key"]).api_key,
                "explicit-key",
            )

    def test_missing_key_fails_before_network_or_file_access(self) -> None:
        args = ["--project-id", "p1", "--file-path", "does-not-exist.md"]
        with patch.dict(os.environ, {}, clear=True):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                UPLOAD.parse_args(args)

    def test_upload_payload_and_project_resource_are_normalized(self) -> None:
        captured: dict[str, object] = {}

        def fake_urlopen(request, **_kwargs):
            captured["request"] = request
            return FakeResponse(b'{"screens":[{"name":"screens/1"}]}')

        with contextlib.redirect_stdout(io.StringIO()):
            result = UPLOAD.call_batch_create_screens(
                api_url="https://stitch.googleapis.com/mcp/v2",
                api_key="test-only-secret",
                project_id="projects/p1",
                requests=[{"screen": {"title": "Test"}}],
                create_screen_instances=False,
                urlopen=fake_urlopen,
            )

        request = captured["request"]
        self.assertIsInstance(request, urllib.request.Request)
        self.assertEqual(request.full_url, "https://stitch.googleapis.com/v1/projects/p1/screens:batchCreate")
        self.assertEqual(request.get_header("X-goog-api-key"), "test-only-secret")
        self.assertFalse(json.loads(request.data)["createScreenInstances"])
        self.assertEqual(result["screens"][0]["name"], "screens/1")

    def test_api_key_redirect_is_rejected(self) -> None:
        request = urllib.request.Request(
            "https://stitch.googleapis.com/v1/projects/p1/screens:batchCreate",
            headers={"X-Goog-Api-Key": "test-only-secret"},
        )
        handler = UPLOAD._NoRedirectHandler()
        with self.assertRaises(urllib.error.HTTPError) as raised:
            handler.redirect_request(
                request,
                None,
                302,
                "Found",
                {},
                "https://attacker.example/collect",
            )
        self.assertIn("Refusing to follow redirect", raised.exception.reason)
        self.assertIn("attacker.example", raised.exception.reason)
        raised.exception.close()

    def test_non_json_response_fails_closed(self) -> None:
        def fake_urlopen(_request, **_kwargs):
            return FakeResponse(b"not-json")

        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            UPLOAD.call_batch_create_screens(
                api_url="https://stitch.googleapis.com",
                api_key="test-only-secret",
                project_id="p1",
                requests=[],
                urlopen=fake_urlopen,
            )


if __name__ == "__main__":
    unittest.main()
