"""Offline tests. No network, no credits. Run: python -m unittest -v (from this folder).
Live /v1/me smoke test only with ELO_LIVE_TESTS=1."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import elo

KEY = "fake-test-key"
ME = {"plan": "Pro", "credits": 1000, "chars_per_generation": 50, "poll_limit_per_min": 60,
      "engines": [{"engine": "el", "unlocked": True}, {"engine": "cartesia", "unlocked": True},
                  {"engine": "hailuo", "unlocked": False}]}


def r(body, status=200, headers=None):
    return status, headers or {}, json.dumps(body).encode()


class Fake:
    def __init__(self, *responses):
        self.queue, self.calls, self.sleeps, self.now, self.logs = list(responses), [], [], 0.0, []

    def transport(self, method, url, headers, body, timeout):
        self.calls.append((method, url, headers, body))
        x = self.queue.pop(0)
        if isinstance(x, Exception):
            raise x
        return x

    def sleep(self, s):
        self.sleeps.append(s)
        self.now += s

    def client(self):
        return elo.Client(KEY, elo.DEFAULT_BASE, self.transport, self.sleep,
                          lambda: self.now, self.logs.append)


class ClientTests(unittest.TestCase):
    def test_headers(self):
        f = Fake(r(ME))
        c = f.client()
        c.me()
        h = f.calls[0][2]
        self.assertEqual(h["Authorization"], "Bearer " + KEY)
        self.assertEqual(h["Accept"], "application/json")
        self.assertEqual(h["User-Agent"], elo.USER_AGENT)
        self.assertNotIn(KEY, repr(c))
        self.assertNotIn(KEY, f.calls[0][1])

    def test_wrong_base_refused(self):
        with self.assertRaises(elo.ApiError):
            elo.Client(KEY, "https://www.elevenlabsofficial.com")

    def test_credit_shapes(self):
        for credits in (1000, "unlimited", "Unlimited"):
            f = Fake(r({**ME, "credits": credits}), r({"task_id": "t", "credits_left": credits}))
            c = f.client()
            self.assertEqual(c.me()["credits"], credits)
            self.assertEqual(c.tts_submit("hola", "v", "el")["credits_left"], credits)

    def test_me_cache(self):
        f = Fake(r(ME), r(ME))
        c = f.client()
        c.me(), c.me()
        self.assertEqual(len(f.calls), 1)
        f.now += elo.ME_TTL + 1
        c.me()
        self.assertEqual(len(f.calls), 2)

    def test_library_and_voice_id_bytes(self):
        vid = "  ELP:Ab/c+d= "
        f = Fake(r({"page": 2, "pages": 3, "voices": [{"voice_id": vid}]}), r(ME), r({"task_id": "t"}))
        c = f.client()
        got = c.library(2, 500, lang="es")["voices"][0]["voice_id"]
        self.assertIn("per=100", f.calls[0][1])
        c.tts_submit("hola", got, "el")
        self.assertEqual(json.loads(f.calls[2][3])["voice_id"], vid)


class ValidationTests(unittest.TestCase):
    def check(self, text, engine, **kw):
        f = Fake(r(ME))
        with self.assertRaises(elo.ApiError):
            f.client().tts_submit(text, "v", engine, **kw)
        self.assertFalse([c for c in f.calls if c[0] == "POST"])

    def test_locked(self): self.check("hola", "hailuo")
    def test_missing_engine(self): self.check("hola", "elpro")
    def test_too_long(self): self.check("x" * 51, "el")
    def test_cartesia_script(self): self.check("नमस्ते", "cartesia")
    def test_speed(self): self.check("hola", "el", speed=3.0)


class ErrorTests(unittest.TestCase):
    def test_non_retryable(self):
        for s in (400, 401, 402, 403, 404, 409, 413):
            f = Fake(r({"error": "nope"}, s))
            with self.assertRaises(elo.ApiError) as e:
                f.client().request("GET", "/v1/history")
            self.assertEqual((e.exception.status, e.exception.retryable, len(f.calls)), (s, False, 1))

    def test_402_refreshes_balance(self):
        f = Fake(r(ME), r({"error": "no credits"}, 402), r(ME))
        with self.assertRaises(elo.ApiError):
            f.client().tts_submit("hola", "v", "el")
        self.assertTrue(f.calls[-1][1].endswith("/v1/me"))

    def test_429_retry_after(self):
        f = Fake(r({"error": "slow"}, 429, {"Retry-After": "7"}), r({"history": []}))
        f.client().history()
        self.assertEqual(f.sleeps, [7.0])

    def test_502_503_capped_with_jitter(self):
        for s in (502, 503):
            f = Fake(*[r({"error": "down"}, s)] * 10)
            with mock.patch("random.uniform", return_value=0.5), self.assertRaises(elo.ApiError):
                f.client().history()
            self.assertEqual(len(f.calls), elo.GET_ATTEMPTS)
            self.assertEqual(f.sleeps, [2.5, 4.5, 8.5])

    def test_json_403_is_account(self):
        f = Fake(r({"error": "suspended"}, 403))
        with self.assertRaises(elo.ApiError) as e:
            f.client().history()
        self.assertEqual(e.exception.code, "http_403")

    def test_edge_403(self):
        page = (403, {"cf-ray": "abc123", "Content-Type": "text/plain"}, b"error code: 1010")
        f = Fake(*[page] * 5)
        with self.assertRaises(elo.ApiError) as e:
            f.client().history()
        self.assertEqual(e.exception.code, "edge")
        self.assertIn("abc123", e.exception.message)
        self.assertNotIn("plan", e.exception.message)
        self.assertEqual(len(f.calls), 1 + elo.EDGE_RETRIES)

    def test_key_scrubbed(self):
        f = Fake(r({"error": "bad " + KEY}, 400))
        with self.assertRaises(elo.ApiError) as e:
            f.client().history()
        self.assertNotIn(KEY, e.exception.message)

    def test_uncertain_post_not_retried(self):
        f = Fake(r(ME), TimeoutError())
        with self.assertRaises(elo.UncertainDelivery):
            f.client().tts_submit("hola", "v", "el")
        self.assertEqual([c[0] for c in f.calls].count("POST"), 1)

    def test_post_502_not_retried(self):
        f = Fake(r(ME), r({"error": "engine"}, 502))
        with self.assertRaises(elo.ApiError):
            f.client().tts_submit("hola", "v", "el")
        self.assertEqual([c[0] for c in f.calls].count("POST"), 1)


class PollTests(unittest.TestCase):
    def test_processing_then_completed(self):
        f = Fake(r(ME), r({"status": "queued"}), r({"status": "processing"}), r({"status": "completed"}))
        self.assertEqual(f.client().poll("clone", "t")["status"], "completed")

    def test_terminal(self):
        for st in ("failed", "cancelled"):
            f = Fake(r(ME), r({"status": st}))
            with self.assertRaises(elo.ApiError) as e:
                f.client().poll("clone", "t")
            self.assertEqual(e.exception.code, st)

    def test_unknown_is_not_success(self):
        f = Fake(r(ME), *[r({"status": "weird"})] * 50)
        with self.assertRaises(elo.StillProcessing):
            f.client().poll("tts", "t", deadline=20)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        (self.d / "t.txt").write_text("hola", "utf-8")

    def run_cli(self, f, *args):
        out = io.StringIO()
        with mock.patch.object(elo, "Client", return_value=f.client()), \
                mock.patch.object(elo, "download_audio") as dl, \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = elo.main(["--state", str(self.d / "state"), *args])
        return code, out.getvalue(), dl

    def tts(self, f, *extra):
        return self.run_cli(f, "tts", str(self.d / "t.txt"), str(self.d / "o.mp3"),
                            "--voice", "v", "--engine", "el", *extra)

    def test_paid_needs_yes(self):
        f = Fake()
        code, out, _ = self.tts(f)
        self.assertEqual((code, f.calls), (1, []))

    def test_sync_result(self):
        f = Fake(r(ME), r({"direct_url": "https://x/a.mp3", "credits_left": 9}))
        code, _, dl = self.tts(f, "--yes")
        self.assertEqual(code, 0)
        dl.assert_called_once()

    def test_async_completed_and_history_reconciled(self):
        f = Fake(r(ME), r({"task_id": "T1", "queued": True}),
                 r({"status": "completed", "audio_url": "https://x/a.mp3", "credits_left": 5}),
                 r(ME), r({"history": [{"task_id": "T1"}]}))
        f.queue = f.queue[:3] + [r({"history": [{"task_id": "T1"}]}), r(ME)]
        code, out, _ = self.tts(f, "--yes")
        self.assertEqual(code, 0, out)
        self.assertIn("in history: True", out)

    def test_pending_blocks_duplicate(self):
        elo.Jobs(self.d / "state").save("T1", kind="tts", state="pending")
        f = Fake()
        code, out, _ = self.tts(f, "--yes")
        self.assertEqual(code, 1)
        self.assertIn("already pending", out)
        self.assertEqual(f.calls, [])

    def test_resume_never_posts(self):
        elo.Jobs(self.d / "state").save("T1", kind="tts", state="pending", out=str(self.d / "o.mp3"))
        f = Fake(r(ME), r({"status": "completed", "audio_url": "https://x/a.mp3", "credits_left": 5}),
                 r({"history": []}), r(ME))
        code, out, _ = self.run_cli(f, "resume", "T1")
        self.assertEqual(code, 0, out)
        self.assertNotIn("POST", [c[0] for c in f.calls])

    def test_upload_to_clone(self):
        (self.d / "s.mp3").write_bytes(b"audio")
        f = Fake(r({"r2_url": "https://r2/s"}), r(ME), r({"task_id": "C1"}, 202),
                 r({"status": "completed", "voice_id": "EL:new"}))
        code, out, _ = self.run_cli(f, "clone", str(self.d / "s.mp3"), "--name", "n", "--engine", "el", "--yes")
        self.assertEqual(code, 0, out)
        clone_call = next(c for c in f.calls if c[1].endswith("/v1/clone"))
        self.assertEqual(json.loads(clone_call[3])["source_voice_file"], "https://r2/s")
        self.assertIn("EL:new", out)


class UploadTests(unittest.TestCase):
    def test_type_rejected(self):
        with self.assertRaises(elo.ApiError):
            Fake().client().upload("notes.txt")

    def test_size_rejected(self):
        with mock.patch.object(Path, "stat", return_value=mock.Mock(st_size=elo.MAX_UPLOAD + 1)), \
                self.assertRaises(elo.ApiError) as e:
            Fake().client().upload("big.wav")
        self.assertEqual(e.exception.status, 413)

    def test_multipart_field(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.wav"
            p.write_bytes(b"audio")
            f = Fake(r({"r2_url": "https://r2/s"}))
            self.assertEqual(f.client().upload(p), "https://r2/s")
            self.assertIn(b'name="file"', f.calls[0][3])


class ContractTest(unittest.TestCase):
    def test_paths_exist_in_pinned_spec(self):
        spec = json.loads((Path(__file__).parent / "openapi.fixture.json").read_text("utf-8"))
        for method, path in [("get", "/v1/me"), ("get", "/v1/voices"), ("get", "/v1/library"),
                             ("get", "/v1/history"), ("post", "/v1/tts"), ("get", "/v1/tts/result/{task_id}"),
                             ("post", "/v1/upload"), ("post", "/v1/clone"), ("get", "/v1/clone/status/{task_id}")]:
            self.assertIn(method, spec["paths"][path])


@unittest.skipUnless(os.environ.get("ELO_LIVE_TESTS") == "1" and os.environ.get("ELEVENLABSOFFICIAL_API_KEY"),
                     "live smoke test disabled")
class LiveSmoke(unittest.TestCase):
    def test_me(self):
        self.assertIn("plan", elo.Client().me())


if __name__ == "__main__":
    unittest.main()
