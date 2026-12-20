"""Run against an isolated, newly seeded SQLite file. Requires Playwright."""

from playwright.sync_api import sync_playwright
import os, tempfile, subprocess, sys, time, urllib.request
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    env = {**os.environ, "ZD_TEST_DB": str(Path(tmp) / "browser.sqlite3"), "HTTPS": "0"}
    import secrets

    pw = secrets.token_urlsafe(18)
    subprocess.run(
        [sys.executable, "setup_live.py"],
        env=env,
        text=True,
        input=pw + "\n" + pw + "\n",
        check=True,
        stdout=subprocess.DEVNULL,
    )
    url = "http://127.0.0.1:8092"
    process = subprocess.Popen(
        [sys.executable, "manage.py", "runserver", "127.0.0.1:8092", "--noreload"],
        env=env,
    )
    try:
        for _ in range(60):
            if process.poll() is not None:
                raise RuntimeError("Server failed")
            try:
                with urllib.request.urlopen(url, timeout=1):
                    break
            except OSError:
                time.sleep(0.25)
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
            page = b.new_page()
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.set_default_timeout(10000)
            page.goto(url)

            def button(label):
                page.get_by_role("button", name=label, exact=True).first.click()

            page.fill("[name=username]", "admin")
            page.fill("[name=password]", pw)
            button("Sign in")
            page.wait_for_selector("nav")
            button("Start Monitoring")
            page.locator(".device").wait_for()
            page.wait_for_timeout(4000)
            before = page.evaluate("fetch('/api/state').then(x=>x.json())")
            assert len(before["monitor"]["samples"]) >= 2 and not before["files"]
            assert before["monitor"]["samples"][-1]["rx"] is not None
            for w in [390, 820, 1440]:
                page.set_viewport_size({"width": w, "height": 900})
                for i in range(12):
                    if w < 1000:
                        button("Toggle menu")
                    item = page.locator("nav button").nth(i)
                    title = item.get_attribute("title")
                    item.click()
                    page.wait_for_timeout(320)
                    assert page.locator("h1").inner_text() == (
                        title if i else "Security overview"
                    )
                    assert page.evaluate("document.body.scrollWidth") <= w
                    if os.getenv("SCREEN_DIR") and i == 0:
                        page.screenshot(
                            path=str(Path(os.environ["SCREEN_DIR"]) / f"home{w}.png")
                        )
                print(w, "12 screens passed", flush=True)
            button("Stop Monitoring")
            page.get_by_text("Start Monitoring").wait_for()

            def count():
                return page.evaluate(
                    "fetch('/api/state').then(x=>x.json()).then(x=>x.monitor.samples.length)"
                )

            n = count()
            page.wait_for_timeout(3900)
            assert count() == n
            button("Data Protection")
            page.locator("input[type=file]").set_input_files(
                {"name": "local.txt", "mimeType": "text/plain", "buffer": b"private"}
            )
            button("Encrypt and store")
            with page.expect_download() as download:
                button("Request download")
            assert Path(download.value.path()).read_bytes() == b"private"
            assert not errors, errors
            print("Host start, live rates, stop, vault round trip passed")
            b.close()
    finally:
        process.terminate()
        process.wait()
