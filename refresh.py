#!/usr/bin/env python3
"""Renews the four Instagram keys (each lasts 60 days) and saves them as GitHub secrets."""
import json, os, subprocess, sys, urllib.parse, urllib.request
bad = 0
for acc in ("GENGYMARM", "GENGYMGE", "GENGYMAPP", "GENGYMARABIC"):
    name = f"IG_TOKEN_{acc}"
    try:
        q = urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": os.environ[name]})
        with urllib.request.urlopen(f"https://graph.instagram.com/refresh_access_token?{q}", timeout=60) as r:
            new = json.load(r)["access_token"]
        print(f"::add-mask::{new}")
        subprocess.run(["gh", "secret", "set", name], input=new, text=True, check=True, capture_output=True)
        print(f"OK    {name}")
    except Exception as e:
        bad = 1; print(f"ERROR {name}: {type(e).__name__}")   # never print the key or URL
sys.exit(bad)
