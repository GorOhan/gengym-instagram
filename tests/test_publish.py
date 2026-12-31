import datetime as dt, http.server, importlib, json, os, pathlib, shutil, sys, tempfile, threading, unittest, urllib.parse
SRC = pathlib.Path(__file__).parent.parent; sys.path.insert(0, str(SRC))
CALLS, BAD = [], {}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, o, code=200):
        b = json.dumps(o).encode(); self.send_response(code); self.end_headers(); self.wfile.write(b)
    def do_HEAD(self): self.send_response(200); self.end_headers()
    def do_GET(self):
        acc = self.headers["Authorization"].split()[-1]; p = self.path.split("?")[0]
        if p == "/me/assigned_instagram_accounts":
            names = ["gengymarm", "gengymge", "gengymapp", "gengymarabic"] if acc == "shared" else [BAD.get(acc, acc)]
            return self.out({"data": [{"id": "id_" + n, "username": n} for n in names]})
        if p.endswith("/media"): return self.out({"data": [{"caption": c} for c in BAD.get("live", [])]})
        self.out({"status_code": "FINISHED"})
    def do_POST(self):
        q = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
        CALLS.append((self.path, q))
        if BAD.get("fail") and BAD["fail"] in q.get("image_url", ""): return self.out({"error": {"message": "nope"}}, 400)
        self.out({"id": "x1"})
class T(unittest.TestCase):
    def setUp(self):
        CALLS.clear(); BAD.clear()
        self.d = pathlib.Path(tempfile.mkdtemp()); shutil.copytree(SRC / "tests/sample", self.d / "weeks/2027-01-04")
        self.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=self.s.serve_forever, daemon=True).start()
        u = f"http://127.0.0.1:{self.s.server_port}"
        os.environ.update(POSTER_ROOT=str(self.d), IG_API=u, PUBLIC_BASE_URL=u, POLL_SECONDS="0")
        for a in ("gengymarm", "gengymge", "gengymapp", "gengymarabic"): os.environ["IG_TOKEN_" + a.upper()] = a
        import publish; self.p = importlib.reload(publish); self.approve(True)
    def tearDown(self): self.s.shutdown(); self.s.server_close()
    def approve(self, v):
        f = self.d / "weeks/2027-01-04/plan.json"; j = json.loads(f.read_text()); j["approved"] = v; f.write_text(json.dumps(j))
    def run_at(self, day, h=15, m=5): return self.p.main("publish", dt.datetime(2027, 1, day, h, m, tzinfo=dt.timezone.utc))
    def published(self): return [c for c in CALLS if c[0].endswith("media_publish")]
    def test_not_approved(self): self.approve(False); self.run_at(4); self.assertEqual(CALLS, [])
    def test_too_early(self): self.run_at(4, 14); self.assertEqual(CALLS, [])
    def test_once_only(self): self.run_at(4); self.assertEqual(len(self.published()), 8); self.run_at(4, 15, 35); self.assertEqual(len(self.published()), 8)
    def test_reel(self): self.run_at(6); self.assertEqual(sum(q.get("media_type") == "REELS" and "video_url" in q for _, q in CALLS), 4)
    def test_stale_skipped(self): self.run_at(5, 10); self.assertEqual(CALLS, [])
    def test_wrong_key(self): BAD["gengymge"] = "someoneelse"; self.assertEqual(self.run_at(4), 2); self.assertEqual(len(self.published()), 6)
    def test_failure_isolated(self): BAD["fail"] = "gengymarm/1-mon-post"; self.assertEqual(self.run_at(4), 1); self.assertEqual(len(self.published()), 7)
    def test_no_duplicate(self):
        BAD["live"] = [i["caption"] for i in self.p.items() if i.get("caption")]; self.run_at(4); self.assertEqual(len(self.published()), 4)
    def test_one_shared_key(self):
        for a in ("GENGYMARM", "GENGYMGE", "GENGYMAPP", "GENGYMARABIC"): os.environ.pop("IG_TOKEN_" + a)
        os.environ["IG_TOKEN"] = "shared"
        try: self.run_at(4)
        finally: del os.environ["IG_TOKEN"]
        self.assertEqual(sorted(c[0].split("/")[1] for c in self.published()), sorted(["id_gengymarm", "id_gengymge", "id_gengymapp", "id_gengymarabic"] * 2))
    def test_carousel(self):
        shutil.copytree(SRC / "weeks/2027-01-01", self.d / "weeks/2027-01-01")
        f = self.d / "weeks/2027-01-01/plan.json"; j = json.loads(f.read_text()); j["approved"] = True; f.write_text(json.dumps(j))
        self.assertEqual(self.run_at(1), 0); self.assertEqual(len(self.published()), 4)
        self.assertEqual(sum(q.get("is_carousel_item") == "true" for _, q in CALLS), 12)
        self.assertEqual([len(q["children"].split(",")) for _, q in CALLS if q.get("media_type") == "CAROUSEL"], [3] * 4)
    def test_check_posts_nothing(self): self.assertEqual(self.p.main("check"), 0); self.assertEqual(CALLS, [])
if __name__ == "__main__": unittest.main()
