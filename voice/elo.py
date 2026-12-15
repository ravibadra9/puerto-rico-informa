#!/usr/bin/env python3
"""ElevenLabsOfficial API client + CLI (single owner, local machine, stdlib only).

The key is read from ELEVENLABSOFFICIAL_API_KEY and is never printed or written.
Paid or state-changing commands (tts, clone) refuse to run without --yes.
"""
import argparse
import contextlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

DEFAULT_BASE = "https://elevenlabsofficial.com"
USER_AGENT = "NoticiaVideo/1.0"
TIMEOUT = 30
GET_ATTEMPTS = 4
EDGE_RETRIES = 2
MAX_ELAPSED = 120
POLL_EVERY = 2.5
ME_TTL = 30
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".opus", ".flac", ".aac"}
MAX_UPLOAD = 100 * 1024 * 1024
ENGINES = ("el", "elpro", "hailuo", "cartesia")

MESSAGES = {
    400: "Invalid or missing input.",
    401: "API key is missing, invalid or revoked. Check ELEVENLABSOFFICIAL_API_KEY.",
    402: "Not enough credits.",
    403: "Not allowed for this plan, account or engine.",
    404: "Resource not found. Refresh the voice list or history.",
    409: "The original clone sample is unavailable.",
    413: "Upload is over the 100 MB limit.",
    429: "Rate, concurrency or clone limit reached.",
    502: "The engine failed.",
    503: "Engine temporarily unavailable.",
}


class ApiError(Exception):
    def __init__(self, status, code, message, retryable=False, retry_after=None):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message
        self.retryable, self.retry_after = retryable, retry_after


class UncertainDelivery(ApiError):
    """A state-changing request may or may not have reached the API."""


class StillProcessing(Exception):
    def __init__(self, kind, task_id):
        super().__init__(f"{kind} {task_id} is still processing. Run: resume {task_id}")
        self.kind, self.task_id = kind, task_id


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def urllib_transport(method, url, headers, body, timeout):
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


class Client:
    def __init__(self, key=None, base=None, transport=urllib_transport,
                 sleep=time.sleep, clock=time.monotonic, log=None):
        self._key = key if key is not None else os.environ.get("ELEVENLABSOFFICIAL_API_KEY", "")
        self.base = base or os.environ.get("ELEVENLABSOFFICIAL_BASE_URL") or DEFAULT_BASE
        if self.base != DEFAULT_BASE:
            raise ApiError(0, "config", f"ELEVENLABSOFFICIAL_BASE_URL must be exactly {DEFAULT_BASE}")
        if not self._key:
            raise ApiError(0, "config", MESSAGES[401])
        self.transport, self.sleep, self.clock = transport, sleep, clock
        self.log = log or (lambda m: print(m, file=sys.stderr))
        self._me = None
        self._me_at = 0

    def __repr__(self):
        return f"<Client {self.base}>"

    def _scrub(self, text):
        return text.replace(self._key, "[redacted]")

    def request(self, method, path, json_body=None, body=None, content_type=None):
        headers = {"Authorization": "Bearer " + self._key,
                   "User-Agent": USER_AGENT, "Accept": "application/json"}
        if json_body is not None:
            body = json.dumps(json_body).encode()
            content_type = "application/json"
        if content_type:
            headers["Content-Type"] = content_type
        idempotent = method == "GET"
        start, attempt = self.clock(), 0
        while True:
            attempt += 1
            try:
                status, rh, raw = self.transport(method, self.base + path, headers, body, TIMEOUT)
            except (OSError, urllib.error.URLError):
                if not idempotent:
                    raise UncertainDelivery(0, "uncertain",
                        "Connection dropped; the request may have gone through. "
                        "Check history / voices before submitting again.")
                err, cap = ApiError(0, "network", "Could not reach the API.", True), GET_ATTEMPTS
            else:
                err, data = self._classify(status, rh, raw)
                if err is None:
                    return data
                cap = EDGE_RETRIES + 1 if err.code == "edge" else GET_ATTEMPTS
            if not (idempotent and err.retryable and attempt < cap):
                raise err
            delay = err.retry_after if err.retry_after is not None \
                else min(20, 2 ** attempt) + random.uniform(0, 1)
            if self.clock() - start + delay > MAX_ELAPSED:
                raise err
            self.sleep(delay)

    def _classify(self, status, rh, raw):
        h = {k.lower(): v for k, v in rh.items()}
        try:
            data = json.loads(raw)
        except ValueError:
            data = None
        if not isinstance(data, dict):
            ray = h.get("cf-ray", "none")
            snippet = self._scrub(raw[:400].decode("utf-8", "replace"))[:200]
            self.log(f"edge response: status={status} content-type={h.get('content-type')} "
                     f"cf-ray={ray} body={snippet!r}")
            return ApiError(status, "edge", "API temporarily unreachable from this server. "
                            f"If it persists, send cf-ray {ray} to support.", True), None
        if 200 <= status < 300:
            return None, data
        msg = MESSAGES.get(status, f"Request failed (HTTP {status}).")
        upstream = data.get("error")
        if isinstance(upstream, str) and status not in (401,):
            msg += " " + self._scrub(upstream)[:300]
        ra = h.get("retry-after", "")
        return ApiError(status, f"http_{status}", msg, status in (429, 502, 503),
                        float(ra) if re.fullmatch(r"\d+(\.\d+)?", ra) else None), None

    # -- account and voices
    def me(self, refresh=False):
        if refresh or self._me is None or self.clock() - self._me_at > ME_TTL:
            self._me, self._me_at = self.request("GET", "/v1/me"), self.clock()
        return self._me

    def my_voices(self):
        return self.request("GET", "/v1/voices?type=my_all").get("voices", [])

    def library(self, page=1, per=20, **filters):
        allowed = {"q", "lang", "gender", "age", "category"}
        q = {k: v for k, v in filters.items() if k in allowed and v}
        q.update(page=page, per=min(per, 100))
        return self.request("GET", "/v1/library?" + urllib.parse.urlencode(q))

    def history(self):
        return self.request("GET", "/v1/history").get("history", [])

    def _check_engine(self, me, engine):
        if not any(e.get("engine") == engine and e.get("unlocked") is True
                   for e in me.get("engines", [])):
            raise ApiError(0, "locked_engine", f"Engine '{engine}' is not unlocked on this account.")

    # -- TTS
    def tts_submit(self, text, voice_id, engine, speed=None):
        me = self.me()
        self._check_engine(me, engine)
        if not text.strip() or not voice_id:
            raise ApiError(0, "validation", "Text and voice_id are required.")
        limit = me.get("chars_per_generation")
        if isinstance(limit, int) and len(text) > limit:
            raise ApiError(0, "validation", f"Text is {len(text)} characters; the plan limit is {limit}.")
        if engine == "cartesia" and re.search(r"[^\u0000-ɏḀ-ỿ -⁯₠-⃏]", text):
            raise ApiError(0, "validation", "Cartesia accepts Latin-script text only.")
        payload = {"input": text, "voice_id": voice_id, "engine": engine, "async": True}
        if speed is not None:
            if not 0.5 <= speed <= 2.0:
                raise ApiError(0, "validation", "Speed must be between 0.5 and 2.0.")
            payload["speed"] = speed
        try:
            res = self.request("POST", "/v1/tts", json_body=payload)
        except ApiError as e:
            if e.status == 402:
                with contextlib.suppress(ApiError):
                    self.me(refresh=True)
            raise
        if not res.get("task_id") and not res.get("direct_url"):
            raise UncertainDelivery(0, "uncertain", "No task id returned. Check history before retrying.")
        return {k: res.get(k) for k in ("task_id", "direct_url", "credits_left")}

    def poll(self, kind, task_id, deadline=600):
        path = {"tts": "/v1/tts/result/", "clone": "/v1/clone/status/"}[kind]
        limit = self.me().get("poll_limit_per_min") or 20
        every = max(POLL_EVERY, 60 / limit)
        start = self.clock()
        while True:
            res = self.request("GET", path + urllib.parse.quote(task_id, safe=""))
            st = str(res.get("status", "")).lower()
            if st == "completed":
                return res
            if st in ("failed", "cancelled"):
                detail = self._scrub(str(res.get("error") or ""))[:300]
                raise ApiError(200, st, f"{kind} {st}. {detail}".strip())
            if self.clock() - start + every > deadline:
                raise StillProcessing(kind, task_id)
            self.sleep(every)

    # -- cloning
    def upload(self, path):
        p = Path(path)
        if p.suffix.lower() not in AUDIO_EXT:
            raise ApiError(0, "validation", "Only MP3, WAV, M4A, OGG, OPUS, FLAC or AAC audio is accepted.")
        if p.stat().st_size > MAX_UPLOAD:
            raise ApiError(413, "validation", MESSAGES[413])
        b = uuid.uuid4().hex
        body = (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="sample{p.suffix.lower()}"\r\n'
                "Content-Type: application/octet-stream\r\n\r\n").encode() \
            + p.read_bytes() + f"\r\n--{b}--\r\n".encode()
        url = self.request("POST", "/v1/upload", body=body,
                           content_type=f"multipart/form-data; boundary={b}").get("r2_url")
        if not url:
            raise UncertainDelivery(0, "uncertain", "Upload returned no r2_url.")
        return url

    def clone_submit(self, r2_url, name, engine):
        self._check_engine(self.me(), engine)
        res = self.request("POST", "/v1/clone",
                           json_body={"source_voice_file": r2_url, "name": name, "engine": engine})
        if not res.get("task_id"):
            raise UncertainDelivery(0, "uncertain", "No task id returned. Check voices before retrying.")
        return res["task_id"]


class Jobs:
    """Persisted task ids (for resume) plus a lock against overlapping submissions."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.file = self.folder / "jobs.json"

    def all(self):
        return json.loads(self.file.read_text("utf-8")) if self.file.exists() else {}

    def save(self, task_id, **info):
        jobs = self.all()
        jobs[task_id] = {**jobs.get(task_id, {}), **info}
        self.folder.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(jobs, indent=1), "utf-8")
        os.replace(tmp, self.file)

    def refuse_duplicate(self, kind):
        for tid, j in self.all().items():
            if j.get("kind") == kind and j.get("state") == "pending":
                raise ApiError(0, "duplicate", f"A {kind} job is already pending: {tid}. Run: resume {tid}")

    @contextlib.contextmanager
    def lock(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / "submit.lock"
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise ApiError(0, "duplicate", f"Another run is in progress (or delete {path} if it crashed).")
        try:
            yield
        finally:
            os.close(fd)
            os.remove(path)


def download_audio(url, out, opener=urllib.request.urlopen):
    if urllib.parse.urlparse(url).scheme != "https":
        raise ApiError(0, "validation", "Refusing a non-https audio URL.")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # no Authorization here
    with opener(req, timeout=120) as r:
        data = r.read()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_bytes(data)


def finish(c, jobs, task_id, deadline=600):
    job = jobs.all()[task_id]
    try:
        res = c.poll(job["kind"], task_id, deadline)
    except ApiError as e:
        if e.code in ("failed", "cancelled"):
            jobs.save(task_id, state=e.code)
        raise
    if job["kind"] == "clone":
        jobs.save(task_id, state="completed", voice_id=res.get("voice_id"))
        print("Clone ready. voice_id:", res.get("voice_id"))
        return
    download_audio(res["audio_url"], job["out"])
    jobs.save(task_id, state="completed")
    recorded = any(h.get("task_id") == task_id for h in c.history())
    print(f"Saved {job['out']}")
    print(f"Credits left: {res.get('credits_left', c.me(refresh=True).get('credits'))} | in history: {recorded}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state", default=str(Path(__file__).parent / ".state"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sub.add_parser("voices")
    sub.add_parser("history")
    p = sub.add_parser("library")
    for f in ("q", "lang", "gender", "age", "category"):
        p.add_argument("--" + f)
    p.add_argument("--page", type=int, default=1)
    p.add_argument("--per", type=int, default=20)
    p = sub.add_parser("tts")
    p.add_argument("text_file")
    p.add_argument("out")
    p.add_argument("--voice", required=True)
    p.add_argument("--engine", choices=ENGINES, required=True)
    p.add_argument("--speed", type=float)
    p.add_argument("--yes", action="store_true")
    p = sub.add_parser("clone")
    p.add_argument("sample")
    p.add_argument("--name", required=True)
    p.add_argument("--engine", choices=ENGINES, required=True)
    p.add_argument("--yes", action="store_true")
    p = sub.add_parser("resume", help="keep polling a saved task; never resubmits")
    p.add_argument("task_id")
    a = ap.parse_args(argv)
    with contextlib.suppress(AttributeError):
        sys.stdout.reconfigure(encoding="utf-8")
    jobs = Jobs(a.state)
    try:
        c = Client()
        if a.cmd == "check":
            m = c.me()
            print(f"Connected. plan={m.get('plan')} shared credits={m.get('credits')} "
                  f"chars/generation={m.get('chars_per_generation')} history kept={m.get('history_kept')}")
            for e in m.get("engines", []):
                print(f"  {e.get('engine')}: {'unlocked' if e.get('unlocked') is True else 'locked'}")
        elif a.cmd == "voices":
            for v in c.my_voices():
                print(f"{v.get('voice_id')} | {v.get('engine')} | {v.get('name')}")
        elif a.cmd == "library":
            r = c.library(a.page, a.per, q=a.q, lang=a.lang, gender=a.gender, age=a.age, category=a.category)
            print(f"page {r.get('page')}/{r.get('pages')} | {r.get('total')} voices")
            for v in r.get("voices", []):
                print(f"{v.get('voice_id')} | {v.get('name')} | {', '.join(v.get('tags') or [])} | {v.get('preview_url')}")
        elif a.cmd == "history":
            for h in c.history():
                print(f"{h.get('ts')} | {h.get('task_id')} | {h.get('voice_name')} | {h.get('char_count')} chars")
        elif a.cmd == "resume":
            if a.task_id not in jobs.all():
                raise ApiError(0, "validation", "Unknown task id; only tasks started here can be resumed.")
            finish(c, jobs, a.task_id)
        elif not a.yes:
            raise ApiError(0, "confirm", f"'{a.cmd}' is a paid or state-changing action. Re-run with --yes.")
        elif a.cmd == "tts":
            with jobs.lock():
                jobs.refuse_duplicate("tts")
                text = Path(a.text_file).read_text("utf-8")
                res = c.tts_submit(text, a.voice, a.engine, a.speed)
                out = str(Path(a.out).resolve())
                if res["task_id"]:
                    jobs.save(res["task_id"], kind="tts", state="pending", out=out)
            if res["direct_url"]:
                download_audio(res["direct_url"], out)
                if res["task_id"]:
                    jobs.save(res["task_id"], state="completed")
                print(f"Saved {out} | credits left: {res['credits_left']}")
            else:
                finish(c, jobs, res["task_id"])
        elif a.cmd == "clone":
            with jobs.lock():
                jobs.refuse_duplicate("clone")
                tid = c.clone_submit(c.upload(a.sample), a.name, a.engine)
                jobs.save(tid, kind="clone", state="pending")
            finish(c, jobs, tid)
    except StillProcessing as e:
        print(e)
        return 3
    except ApiError as e:
        print("Error:", e.message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
