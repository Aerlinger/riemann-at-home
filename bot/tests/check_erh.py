"""The third proof, ERH (OpenAI's Lean 4.34.1 proof in openai/math, lean/), CONTRACT "Tool 1.5.0 and the ERH proof".
  - bot/modules-erh.txt is the pinned 1,081-module import closure of FormalConjectures + Main
  - bot and CLI pin identical ERH constants (commit, toolchain, Mathlib, modules_sha256, export_sha256, export_bytes)
  - ERH records are checked strictly: pinned commit, toolchain, Mathlib, folder, 1,081-bit bitmap, popcount,
    three standard axioms, schema (unknown fields, 17M-only fields), proof switching, bitmap shrinking
  - ERH exports: matching export earns ERH EXPORT REPRODUCED; non-matching hash is still accepted (no badge);
    ERH-only builders appear cleanly in signatures (no crash) with ERH BUILT badge
  - leaderboard ranking weights: strict lexicographic 17m > 300k > erh so 300k+erh NEVER beats 17m
    (17m+300k+erh > 17m+300k > 17m+erh > 17m > 300k+erh > 300k > erh > partial)
  - existing real submissions/ rankings are 100% unchanged
  - re-submitting a finished ERH build keeps its finish time, build hours and rank (ledger key whole_erh)
  - a poll round over fake PRs accepts an ERH build and publishes data.json, modules-erh.txt, and index.md

Run from bot/: python3 -I tests/check_erh.py"""
import base64, contextlib, copy, gzip, hashlib, importlib.machinery, importlib.util, io, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BOT = Path(os.environ.get("RAHBOT") or (HERE.parent / "rahbot")).resolve()


def _load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        loader.exec_module(mod)
    return mod


rb = _load("rahbot_erh", BOT)
FIX = HERE / "fixtures" / "sample"
fails = 0


def check(ok, what):
    global fails
    print(("  ok    " if ok else "  FAIL  ") + what)
    fails += not ok


def run(what, fn):
    """One case; an exception (an old bot without ERH) counts as a failure, not a crash of the whole file."""
    try:
        fn()
    except Exception as e:
        check(False, f"{what}: {type(e).__name__}: {e}")


# ---- ERH constants, verified against openai/math and Drew Sutherland's page ----------------------------------------
NERH = 1081
COMMIT = "0a7d702ba75db81ba09de7600adeefcd637588c1"
TREE = "3c4f656aec8dc5163e2d477d5c5267c50b92ab56"
TOOLCHAIN = "leanprover/lean4:v4.34.1"
MATHLIB = "d13f23b723b8a846827a245b89c10fc7d3f11612"
FOLDER = "/Users/Shared/riemann-at-home/erh"
MODS_SHA = "fbf0f7ca239ae389c2bd8be1782b328f7299c6dd21be9b0aa4e4b4314c9df725"
EXP_SHA = "496f3f5c8d6c1e6eabbbbdccc66b1eeece90d519477a00db25fe74515adb46ea"
EXP_BYTES = 1_409_299_652
AX = ["propext", "Classical.choice", "Quot.sound"]

N300 = 803
COMMIT300 = "72fead102f663d5c7a407964a13dc0cf9d977207"
TOOLCHAIN300 = "leanprover/lean4:v4.35.0"
MATHLIB300 = "56a005855ea17e0b0958f73ec801ae140b0a1679"
FOLDER300 = "/Users/Shared/riemann-at-home/grh"

mod_file = BOT.parent / "modules-erh.txt"
check(mod_file.exists() and hashlib.sha256(mod_file.read_bytes()).hexdigest() == MODS_SHA
      and len(mod_file.read_text().splitlines()) == NERH,
      "bot/modules-erh.txt is the pinned 1,081-module list")


def bitmap(idx, n):
    b = bytearray((n + 7) // 8)
    for i in idx:
        b[i >> 3] |= 1 << (i & 7)
    return base64.b64encode(gzip.compress(bytes(b), mtime=0)).decode()


def bid(tag):
    return hashlib.sha256(tag.encode()).hexdigest()[:16]


def rec_erh(started, recorded, idx, build, cores=18, **over):
    t0, t1 = rb.parse_ts(started), rb.parse_ts(recorded)
    idx = sorted(set(idx))
    r = {"format": "rah/build/1", "tool": "riemann-at-home 1.5.0", "proof": "erh", "source_commit": COMMIT,
         "toolchain": TOOLCHAIN, "mathlib_rev": MATHLIB, "build_folder": FOLDER, "build_id": bid(build),
         "machine": {"os": "Darwin 25.4.0", "arch": "arm64", "cpu": "Apple M5 Max", "cores": cores},
         "started": started, "recorded": recorded, "busy_seconds": int((t1 - t0).total_seconds() * 0.9),
         "modules_compiled": len(idx), "bitmap_b64": bitmap(idx, NERH),
         "olean_digest": hashlib.sha256(build.encode()).hexdigest(), "whole_proof": False, "axioms": None, "final": False}
    r.update(over)
    return r


def rec_300(started, recorded, idx, build, cores=12, **over):
    t0, t1 = rb.parse_ts(started), rb.parse_ts(recorded)
    idx = sorted(set(idx))
    r = {"format": "rah/build/1", "tool": "riemann-at-home 1.5.0", "proof": "300k", "source_commit": COMMIT300,
         "toolchain": TOOLCHAIN300, "mathlib_rev": MATHLIB300, "build_folder": FOLDER300, "build_id": bid(build),
         "machine": {"os": "Darwin 25.4.0", "arch": "arm64", "cpu": "Apple M3 Pro", "cores": cores},
         "started": started, "recorded": recorded, "busy_seconds": int((t1 - t0).total_seconds() * 0.9),
         "modules_compiled": len(idx), "bitmap_b64": bitmap(idx, N300),
         "olean_digest": hashlib.sha256(build.encode()).hexdigest(), "whole_proof": False, "axioms": None, "final": False}
    r.update(over)
    return r


def rec_17m(started, recorded, build, **over):
    sample = json.loads((FIX / "main/frank/3495d649921f8b53.json").read_text())
    r = copy.deepcopy(sample)
    r.update({"build_id": bid(build), "started": started, "recorded": recorded,
              "busy_seconds": int((rb.parse_ts(recorded) - rb.parse_ts(started)).total_seconds() * 0.9),
              "final": False})
    r.pop("export_sha256", None); r.pop("export_bytes", None); r.pop("sign_statement", None)
    r.update(over)
    return r


ALL_ERH = range(NERH)
ALL_300 = range(N300)
WHOLE = rec_erh("2026-12-14T10:00:00Z", "2026-12-14T10:20:00Z", ALL_ERH, "zoe-erh", whole_proof=True, axioms=AX)
PART = rec_erh("2026-12-14T10:00:00Z", "2026-12-14T10:10:00Z", range(500), "zoe-erh")
path = lambda login, r: f"submissions/{login}/{r['build_id']}.json"


def rejects(rec, login="zoe", prev=None, **kw):
    with contextlib.redirect_stdout(io.StringIO()):
        return rb.check_record(rec, login, path(login, rec), prev, now=rb.parse_ts("2026-12-15T00:00:00Z"), **kw)[0]


def says(rec, text, **kw):
    r = rejects(rec, **kw)
    return bool(r) and any(text in x for x in r), r


# ---- pinned constants in bot and CLI -------------------------------------------------------------------------------
print("ERH constants in bot and CLI")
def pinned():
    check("riemann-at-home 1.5.0" in rb.KNOWN_TOOLS, "bot KNOWN_TOOLS includes 1.5.0")
    check("erh" in rb.PROOFS, "bot PROOFS has 'erh'")
    check(list(rb.PROOFS) == ["17m", "300k", "erh"], f"PROOFS order is 17m, 300k, erh: {list(rb.PROOFS)}")
    pe = rb.PROOFS["erh"]
    check(pe["n"] == NERH and pe["source"] == COMMIT and pe["toolchain"] == TOOLCHAIN and pe["mathlib_rev"] == MATHLIB,
          "bot PROOFS['erh'] core constants match")
    check(pe["modules_sha256"] == MODS_SHA and pe["export_sha256"] == EXP_SHA and pe["export_bytes"] == EXP_BYTES,
          "bot PROOFS['erh'] module and export pins match")
    cli = _load("rah_cli_erh", ROOT / "cli" / "riemann-at-home")
    check(cli.VERSION == "1.5.0", f"CLI VERSION is 1.5.0: {cli.VERSION}")
    for v in ("1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0", "1.4.1", "1.5.0"):
        check(f"riemann-at-home {v}" in cli.KNOWN_TOOLS, f"CLI KNOWN_TOOLS includes {v}")
    ce = cli.PROOFS["erh"]
    check(ce["n"] == NERH and ce["source"] == COMMIT and ce["tree"] == TREE and ce["toolchain"] == TOOLCHAIN
          and ce["mathlib_rev"] == MATHLIB and ce["modules_sha256"] == MODS_SHA
          and ce["export_sha256"] == EXP_SHA and ce["export_bytes"] == EXP_BYTES,
          "CLI PROOFS['erh'] matches bot and verified constants")
run("pinned constants", pinned)


# ---- acceptance rules ----------------------------------------------------------------------------------------------
print("ERH records")
def acceptance():
    check(rejects(PART) == [], f"partial ERH build accepted: {rejects(PART)}")
    check(rejects(WHOLE, prev=PART) == [], f"whole ERH build accepted after partial: {rejects(WHOLE, prev=PART)}")
    check(rejects(WHOLE) == [], "whole ERH build as first version accepted")
    check(rejects({**WHOLE, "export_sha256": EXP_SHA, "export_bytes": EXP_BYTES}) == [],
          "whole ERH build with matching export accepted")
    check(rejects({**WHOLE, "export_sha256": "2" * 64, "export_bytes": EXP_BYTES}) == [],
          "whole ERH build with different export hash still accepted (no badge)")
    with contextlib.redirect_stdout(io.StringIO()):
        rj, fl, _ = rb.check_record(WHOLE, "zoe", path("zoe", WHOLE), None, check_digest=True,
                                    now=rb.parse_ts("2026-12-15T00:00:00Z"))
    check(rj == [] and not any(f.startswith("PENDING") for f in fl),
          f"--check-digest: no ERH reference digest, so not pending: {rj} {fl}")
run("acceptance", acceptance)

def strict():
    for what, rec, text in [
        ("wrong toolchain", {**WHOLE, "toolchain": "leanprover/lean4:v4.35.0"}, "toolchain"),
        ("wrong Mathlib", {**WHOLE, "mathlib_rev": MATHLIB300}, "mathlib_rev"),
        ("wrong commit", {**WHOLE, "source_commit": COMMIT300}, "source_commit"),
        ("300K build folder", {**WHOLE, "build_folder": FOLDER300}, "build_folder"),
        ("17M build folder", {**WHOLE, "build_folder": "/Users/Shared/riemann-at-home/lean"}, "build_folder"),
        ("modules_compiled != popcount", {**PART, "modules_compiled": 501}, "popcount"),
        ("bitmap sized for 300K", {**PART, "bitmap_b64": bitmap(range(500), N300)}, "bitmap"),
        ("whole claimed, 1080 of 1081", {**WHOLE, "bitmap_b64": bitmap(range(1080), NERH), "modules_compiled": 1080}, "1,080 of 1,081"),
        ("whole with sorryAx", {**WHOLE, "axioms": AX + ["sorryAx"]}, "sorryAx"),
        ("whole, axiom check not run", {**WHOLE, "axioms": None}, "axiom check did not run"),
        ("whole, only two axioms", {**WHOLE, "axioms": AX[:2]}, "not exactly"),
        ("17M archive field on ERH", {**WHOLE, "archive_sha256": rb.ARCHIVE_SHA256}, "unknown fields"),
        ("no source_commit", {k: v for k, v in WHOLE.items() if k != "source_commit"}, "missing fields"),
        ("checkers (17M only)", {**WHOLE, "checkers": [{"name": "nanoda", "version": "1", "result": "accept", "seconds": 1}]}, "17M only"),
        ("ERH export on partial", {**PART, "export_sha256": EXP_SHA, "export_bytes": EXP_BYTES}, "whole_proof"),
        ("malformed ERH export hash", {**WHOLE, "export_sha256": "XYZ", "export_bytes": EXP_BYTES}, "64 lowercase hex"),
        ("signing partial ERH", {**PART, "sign_statement": True}, "three standard axioms"),
    ]:
        ok, got = says(rec, text)
        check(ok, f"{what}: rejected ({'; '.join(got or [])[:110]})")
    ok, got = says(WHOLE, "switch proofs", prev={**PART, "proof": "300k"})
    check(ok, f"a build cannot switch proofs (300k -> erh): {got}")
    ok, got = says(PART, "shrank", prev=WHOLE)
    check(ok, "ERH bitmap may not shrink")
run("strict", strict)


# ---- ranking weights across ALL 8 tiers + signatures/badges + real-data non-regression -----------------------------
print("leaderboard ranking weights (all 8 tiers) and badges")
tmp = Path(tempfile.mkdtemp())
try:
    def all_tiers_and_badges():
        d_main = tmp / "t_main"; d_open = tmp / "t_open"
        d_main.mkdir(); d_open.mkdir()
        def put(login, r):
            p = d_open / login / f"{r['build_id']}.json"; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(r)); return p

        # Build one person in each of the 8 tiers:
        # p1: 17m+300k+erh (weight 7)
        put("u1-all3", rec_17m("2026-12-01T00:00:00Z", "2026-12-02T00:00:00Z", "u1-17"))
        put("u1-all3", rec_300("2026-12-02T01:00:00Z", "2026-12-02T02:00:00Z", ALL_300, "u1-300", whole_proof=True, axioms=AX))
        put("u1-all3", rec_erh("2026-12-02T03:00:00Z", "2026-12-02T03:20:00Z", ALL_ERH, "u1-erh", whole_proof=True, axioms=AX))
        # p2: 17m+300k (weight 6)
        put("u2-17-300", rec_17m("2026-12-01T00:00:00Z", "2026-12-02T01:00:00Z", "u2-17"))
        put("u2-17-300", rec_300("2026-12-02T01:00:00Z", "2026-12-02T02:10:00Z", ALL_300, "u2-300", whole_proof=True, axioms=AX))
        # p3: 17m+erh (weight 5)
        put("u3-17-erh", rec_17m("2026-12-01T00:00:00Z", "2026-12-02T02:00:00Z", "u3-17"))
        put("u3-17-erh", rec_erh("2026-12-02T03:00:00Z", "2026-12-02T03:30:00Z", ALL_ERH, "u3-erh", whole_proof=True, axioms=AX))
        # p4: 17m only (weight 4) - MUST rank ABOVE u5 (300k+erh, weight 3)!
        put("u4-17", rec_17m("2026-12-01T00:00:00Z", "2026-12-02T03:00:00Z", "u4-17"))
        # p5: 300k+erh (weight 3) - MUST rank BELOW u4 (17m only)!
        put("u5-300-erh", rec_300("2026-12-01T01:00:00Z", "2026-12-01T02:00:00Z", ALL_300, "u5-300", whole_proof=True, axioms=AX))
        put("u5-300-erh", rec_erh("2026-12-01T03:00:00Z", "2026-12-01T03:20:00Z", ALL_ERH, "u5-erh", whole_proof=True, axioms=AX))
        # p6: 300k only (weight 2)
        put("u6-300", rec_300("2026-12-01T01:00:00Z", "2026-12-01T02:10:00Z", ALL_300, "u6-300", whole_proof=True, axioms=AX))
        # p7: erh only with matching export (weight 1)
        p7f = put("u7-erh-exp", rec_erh("2026-12-14T10:00:00Z", "2026-12-14T10:20:00Z", ALL_ERH, "u7-erh",
                                        whole_proof=True, axioms=AX, export_sha256=EXP_SHA, export_bytes=EXP_BYTES))
        # p7b: erh only with wrong export hash (weight 1, finished later)
        put("u7b-erh-diff", rec_erh("2026-12-14T10:00:00Z", "2026-12-14T10:25:00Z", ALL_ERH, "u7b-erh",
                                    whole_proof=True, axioms=AX, export_sha256="2" * 64, export_bytes=EXP_BYTES))
        # p7c: erh only with matching hash but wrong bytes
        put("u7c-erh-badb", rec_erh("2026-12-14T10:00:00Z", "2026-12-14T10:30:00Z", ALL_ERH, "u7c-erh",
                                    whole_proof=True, axioms=AX, export_sha256=EXP_SHA, export_bytes=EXP_BYTES + 1))
        # p8: partial erh (weight 0)
        put("u8-part", rec_erh("2026-12-14T10:00:00Z", "2026-12-14T10:10:00Z", range(300), "u8-erh"))

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            d = rb.build_data([d_main, d_open], now=rb.parse_ts("2026-12-15T00:00:00Z"))
        who = [r["who"] or r["name"] for r in d["leaderboard"]]
        tiers = [r["tier"] for r in d["leaderboard"]]
        expected_who = ["u1-all3", "u2-17-300", "u3-17-erh", "u4-17", "u5-300-erh", "u6-300",
                        "u7-erh-exp", "u7b-erh-diff", "u7c-erh-badb", "u8-part"]
        expected_tiers = ["17m+300k+erh", "17m+300k", "17m+erh", "17m", "300k+erh", "300k",
                          "erh", "erh", "erh", "partial"]
        check(who == expected_who, f"strict 8-tier order (17m > 300k+erh): got {who}")
        check(tiers == expected_tiers, f"exact tier names: got {tiers}")
        check(who.index("u4-17") < who.index("u5-300-erh"), "CRITICAL: 17m-only ranks strictly above 300k+erh")

        # Signatures and badges (including ERH-only builder not crashing!)
        by_sig = {g["who"]: [b["label"] for b in g["badges"]] for g in d["signatures"]}
        by_kind = {g["who"]: [b["kind"] for b in g["badges"]] for g in d["signatures"]}
        check("ERH BUILT" in by_sig.get("u7-erh-exp", []) and "ERH EXPORT REPRODUCED" in by_sig.get("u7-erh-exp", []),
              f"matching ERH export earns ERH BUILT + ERH EXPORT REPRODUCED: {by_sig.get('u7-erh-exp')}")
        check("erh" in by_kind.get("u7-erh-exp", []) and "exporterh" in by_kind.get("u7-erh-exp", []),
              f"ERH badge kinds are erh + exporterh: {by_kind.get('u7-erh-exp')}")
        check("ERH BUILT" in by_sig.get("u7b-erh-diff", []) and "ERH EXPORT REPRODUCED" not in by_sig.get("u7b-erh-diff", []),
              "different ERH export hash: ERH BUILT only, no export badge")
        check("ERH EXPORT REPRODUCED" not in by_sig.get("u7c-erh-badb", []),
              "right ERH hash with wrong size: no export badge")
        check((d.get("export_erh") or {}).get("reference") == EXP_SHA and (d.get("export_erh") or {}).get("builders") == 3,
              f"data.json export_erh tracks reference and builders: {d.get('export_erh')}")
        check(d["proofs"]["erh"]["n"] == NERH and d["proofs"]["erh"]["whole_proofs"] == 6,
              f"data.json proofs.erh: {d['proofs'].get('erh')}")

        # index.md renders all tiers cleanly with honest disclaimer and clean badge-key bullets
        md = rb.homepage_markdown(d, (ROOT / "docs/index.html").read_text())
        check("### All three proofs built" in md and "### Both proofs built" in md and "### ERH proof built" in md,
              "index.md lists All three, Both, and ERH tiers")
        check("challenge statements" in md.lower(), "index.md carries the honest ERH disclaimer")
        md_lines = md.splitlines()
        check(any(ln.startswith("- **300K EXPORT REPRODUCED**") and "`baf221c8\u20266fc1`" in ln for ln in md_lines),
              "index.md renders 300K EXPORT REPRODUCED as a '- **...' bullet with backticked hash")
        check(any(ln.startswith("- **ERH EXPORT REPRODUCED**") and "`496f3f5c\u202646ea`" in ln for ln in md_lines),
              "index.md renders ERH EXPORT REPRODUCED as a '- **...' bullet with backticked hash")
        check("(sha256 )" not in md, "index.md has no empty '(sha256 )'")

        # Re-submit keeps finish time, hours, rank, and ledger key whole_erh
        ledger = {}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            before = {r["who"]: r for r in rb.build_data([d_main, d_open], now=rb.parse_ts("2026-12-15T00:00:00Z"),
                                                         firsts=ledger)["leaderboard"]}["u7-erh-exp"]["proofs"]["erh"]
        r = json.loads(p7f.read_text()); r["recorded"] = "2026-12-14T23:00:00Z"; r["busy_seconds"] += 3600
        p7f.write_text(json.dumps(r))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            after = {r["who"]: r for r in rb.build_data([d_main, d_open], now=rb.parse_ts("2026-12-15T00:00:00Z"),
                                                        firsts=ledger)["leaderboard"]}["u7-erh-exp"]["proofs"]["erh"]
        check(after["finished"] == before["finished"] == "2026-12-14T10:20:00Z"
              and after["build_hours"] == before["build_hours"] and after["rank"] == before["rank"],
              "re-submit keeps ERH finish time, build hours, and rank")
        check(ledger.get("u7-erh-exp", {}).get("whole_erh") == "2026-12-14T10:20:00Z",
              f"ledger key whole_erh recorded: {ledger.get('u7-erh-exp')}")
    run("all tiers and badges", all_tiers_and_badges)

    def real_submissions_unchanged():
        """Existing builders on real submissions/ keep the exact same relative order and tiers."""
        sub_dir = ROOT / "submissions"
        if not sub_dir.exists():
            return
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            d_new = rb.build_data([sub_dir], now=rb.parse_ts("2026-12-15T00:00:00Z"))
        # Verify order matches the old 2-proof ranking rule for every 17m/300k builder
        order2 = ["17m", "300k"]
        def old_place(x):
            fin = [order2.index(pk) for pk in order2 if (x["proofs"].get(pk) or {}).get("whole")]
            if fin:
                return (0, -len(fin), fin, x["proofs"][order2[fin[0]]]["rank"], (), x["since"], x["who"] or x["name"])
            return (1, 0, [], 0, tuple(-(x["proofs"].get(pk) or {}).get("modules", 0) for pk in order2), x["since"], x["who"] or x["name"])
        lb = d_new["leaderboard"]
        got_keys = [r["who"] or r["name"] for r in lb]
        want_keys = [r["who"] or r["name"] for r in sorted(lb, key=old_place)]
        check(got_keys == want_keys, f"real submissions/ ({len(lb)} people) ranking 100% unchanged")
        check(all(r["tier"] in ("17m+300k", "17m", "300k", "partial") for r in lb), "real submissions/ tiers unchanged")
    run("real submissions unchanged", real_submissions_unchanged)
finally:
    shutil.rmtree(tmp, ignore_errors=True)


# ---- poll over fake PRs --------------------------------------------------------------------------------------------
print("poll")
def poll():
    fx = Path(tempfile.mkdtemp()); wd = fx / "work"
    try:
        (fx / "versions").mkdir()
        for k, r in (("part", PART), ("whole", {**WHOLE, "export_sha256": EXP_SHA, "export_bytes": EXP_BYTES}),
                     ("bad", {**WHOLE, "recorded": "2026-12-14T10:30:00Z", "axioms": AX + ["sorryAx"]})):
            (fx / "versions" / f"{k}.json").write_text(json.dumps(r))
        pr = lambda k, head: {"number": 1, "author": "zoe", "branch": f"rah/{PART['build_id']}", "head": head,
                              "files": [{"path": path("zoe", PART), "changeType": "ADDED"}], "content_file": f"versions/{k}.json"}
        rounds = [{"now": "2026-12-14T10:15:00Z", "prs": [pr("part", "h1")]},
                  {"now": "2026-12-14T10:25:00Z", "prs": [pr("whole", "h2")]},
                  {"now": "2026-12-14T10:35:00Z", "prs": [pr("bad", "h3")]}]
        (fx / "rounds.json").write_text(json.dumps(rounds))
        outs = []
        for k in (1, 2, 3):
            r = subprocess.run([sys.executable, "-I", str(BOT), "poll", "--fixtures", str(fx), "--round", str(k),
                                "--workdir", str(wd)], capture_output=True, text=True,
                               env={**os.environ, "RAHBOT_PUBLISH_MINUTES": "0"})
            outs.append(r.stdout + r.stderr)
        check("#1 zoe: ACCEPT version h1 (500 modules)" in outs[0], "round 1: partial ERH accepted")
        check("#1 zoe: ACCEPT version h2 (1,081 modules)" in outs[1], "round 2: whole ERH accepted")
        check("#1 zoe: REJECT version h3" in outs[2] and "sorryAx" in outs[2], "round 3: sorryAx rejected")
        d = json.loads((wd / "repo/docs/data.json").read_text())
        row = d["leaderboard"][0]
        check(row["who"] == "zoe" and row.get("tier") == "erh" and row["proofs"]["erh"]["finished"] == WHOLE["recorded"],
              f"published: zoe in tier erh: {row.get('tier')}")
        check((wd / "repo/docs/modules-erh.txt").exists(), "poll publishes docs/modules-erh.txt")
    finally:
        shutil.rmtree(fx, ignore_errors=True)
run("poll", poll)

print("CONTRACT.md")
def contract():
    c = (ROOT / "CONTRACT.md").read_text()
    check("1.5.0" in c and COMMIT in c and EXP_SHA in c and MODS_SHA in c, "CONTRACT.md documents 1.5.0 and ERH constants")
    check("challenge statements" in c.lower(), "CONTRACT.md includes the honest ERH disclaimer")
run("CONTRACT.md", contract)

print(f"ERH checks: {'all ok' if not fails else f'{fails} FAILED'}")
sys.exit(1 if fails else 0)
