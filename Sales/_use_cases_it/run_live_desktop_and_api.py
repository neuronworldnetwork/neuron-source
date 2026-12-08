# -*- coding: utf-8 -*-
"""Live use-case verification: Calendar API + desktop Neury ask bar + evidence."""
from __future__ import annotations

import json
import ssl
import subprocess
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyautogui
from pywinauto import Desktop

ROME = timezone(timedelta(hours=1))
OUT = Path(r"C:\Users\PC\Desktop\Neuron\Sales\_use_cases_it\live_run")
SHOT = OUT / "shots"
OUT.mkdir(parents=True, exist_ok=True)
SHOT.mkdir(parents=True, exist_ok=True)
CTX = ssl._create_unverified_context()
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.25

SUMMARY = {"started": datetime.now(ROME).isoformat(), "steps": []}


def log(step, ok, detail, **extra):
    row = {"step": step, "ok": bool(ok), "detail": str(detail)[:800], **extra}
    SUMMARY["steps"].append(row)
    print(("[%s] %s %s" % ("PASS" if ok else "FAIL", step, str(detail)[:180])).encode("ascii", "replace").decode("ascii"))
    (OUT / "summary_desktop.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")


def shot(name):
    path = SHOT / f"{name}.png"
    pyautogui.screenshot(str(path))
    return path


def http_json(url, method="GET", data=None, headers=None, timeout=30):
    body = None if data is None else (data if isinstance(data, (bytes, bytearray)) else json.dumps(data).encode("utf-8"))
    hdrs = {"Accept": "application/json"}
    if body is not None:
        hdrs["Content-Type"] = "application/json"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX if url.startswith("https") else None) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return resp.status, (json.loads(raw) if raw else {})


def focus_neuron():
    desk = Desktop(backend="uia")
    for w in desk.windows():
        t = w.window_text() or ""
        if t.startswith("NEURON -"):
            try:
                w.set_focus()
            except Exception:
                pass
            try:
                w.maximize()
            except Exception:
                pass
            time.sleep(0.8)
            return w
    return None


def click_text_approx(texts, timeout=3.0):
    """Best-effort: screenshot OCR not available; click known dismissal zones / ask bar."""
    # Prefer coordinate heuristics on 1920x1080 fullscreen Neuron home.
    # Goals dialog "Ho capito" was near lower-center in prior capture.
    return False


def dismiss_overlays_and_focus_ask():
    win = focus_neuron()
    if not win:
        log("focus_neuron", False, "Neuron window not found")
        return False
    rect = win.rectangle()
    # Click "Ho capito" region (lower center of dialog) then ask bar
    cx = (rect.left + rect.right) // 2
    cy = int(rect.top + (rect.bottom - rect.top) * 0.72)
    pyautogui.click(cx, cy)
    time.sleep(0.4)
    # Ask bar near bottom
    ask_x = cx
    ask_y = int(rect.top + (rect.bottom - rect.top) * 0.93)
    pyautogui.click(ask_x, ask_y)
    time.sleep(0.3)
    shot("01_ask_focused")
    log("focus_ask", True, f"clicked ask at {ask_x},{ask_y} window={rect}")
    return True


def neury_type(prompt: str, tag: str, wait_sec: float = 45.0):
    if not dismiss_overlays_and_focus_ask():
        return False
    # Clear field
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.1)
    pyautogui.press("backspace")
    time.sleep(0.1)
    # Use clipboard paste for unicode/Italian reliability
    try:
        import ctypes
        from ctypes import wintypes

        # pyperclip if available
        try:
            import pyperclip
            pyperclip.copy(prompt)
        except Exception:
            subprocess.run(["powershell", "-NoProfile", "-Command", f"Set-Clipboard -Value @'\n{prompt}\n'@"], check=False)
        pyautogui.hotkey("ctrl", "v")
    except Exception as e:
        pyautogui.typewrite(prompt, interval=0.02)
        log(tag + "_type", False, f"clipboard failed, typed ascii: {e}")
    time.sleep(0.3)
    shot(f"{tag}_before_send")
    pyautogui.press("enter")
    time.sleep(wait_sec)
    path = shot(f"{tag}_after")
    log(tag, True, f"sent prompt; waited {wait_sec}s; shot={path.name}", prompt=prompt[:240])
    return True


def calendar_token():
    code, data = http_json("http://127.0.0.1:12359/api/calendar/admin-bootstrap", method="POST", data={})
    tok = (data or {}).get("token") or ""
    log("calendar_bootstrap", bool(tok), data)
    return tok


def calendar_save(token: str, event_id: str, title: str, date_from: int, date_to: int, description: str):
    payload = {
        "event": {
            "id": event_id,
            "title": title,
            "date_from": date_from,
            "date_to": date_to,
            "description": description,
            "alarm": "15",
            "peers": "",
        }
    }
    code, data = http_json(
        "http://127.0.0.1:12359/api/calendar/event/save",
        method="POST",
        data=payload,
        headers={"X-Calendar-Admin-Token": token, "Authorization": f"Bearer {token}"},
    )
    # Some builds expect token query/header differently; retry with token in JSON
    if code >= 400 or (isinstance(data, dict) and data.get("error")):
        payload2 = dict(payload)
        payload2["token"] = token
        payload2["admin_token"] = token
        code, data = http_json(
            "http://127.0.0.1:12359/api/calendar/event/save",
            method="POST",
            data=payload2,
            headers={"X-Calendar-Admin-Token": token},
        )
    ok = code == 200 and not (isinstance(data, dict) and data.get("error"))
    log("calendar_save_" + event_id, ok, {"http": code, "resp": data, "title": title})
    return ok


def calendar_find(substr: str):
    code, data = http_json("http://127.0.0.1:12359/api/calendar/list")
    entries = (data or {}).get("entries") or []
    hits = [e for e in entries if substr.lower() in str(e.get("title") or "").lower()]
    log("calendar_find_" + substr[:24], bool(hits), {"count": len(hits), "titles": [h.get("title") for h in hits[:8]]})
    return hits


def main():
    print("Live verification starting...")
    tok = calendar_token()
    now = datetime.now(ROME)
    biz_start = (now + timedelta(days=1)).replace(hour=10, minute=30, second=0, microsecond=0)
    biz_end = biz_start + timedelta(minutes=45)
    edu_start = (now + timedelta(days=1)).replace(hour=17, minute=30, second=0, microsecond=0)
    edu_end = edu_start + timedelta(minutes=45)

    # --- BUSINESS calendar via API (same Calendar table Neury uses) ---
    if tok:
        calendar_save(
            tok,
            "evt_DEMO_BIZ_SOPRALLUOGO",
            "DEMO USECASE Sopralluogo Bellini",
            int(biz_start.timestamp()),
            int(biz_end.timestamp()),
            "[LIVE VERIFY] Appuntamento business Digital HQ",
        )
        calendar_save(
            tok,
            "evt_DEMO_EDU_TUTOR",
            "DEMO USECASE Lezione Tutor Matematica",
            int(edu_start.timestamp()),
            int(edu_end.timestamp()),
            "[LIVE VERIFY] Slot education tutor",
        )
    calendar_find("DEMO USECASE")

    # --- Desktop Neury prompts (Conductor ask bar) ---
    prompts = [
        (
            "biz_neury_market",
            "Neury, usa market.publish: title 'DEMO USECASE Tavolo Quercia Bellini', "
            "description 'Annuncio live verification business', category 'Furniture', "
            "price '1280', currency 'Neurons (N)', location 'Brianza, Italy', tags 'demo,usecase,business'.",
            55,
        ),
        (
            "biz_neury_room",
            "Neury, crea una community room chiamata 'DEMO USECASE Falegnameria Bellini' "
            "con descrizione 'verifica live business'. Usa rooms.create tipo Community.",
            55,
        ),
        (
            "biz_neury_vault",
            "Neury, apri Vault con vault.store per il caso d'uso business.",
            25,
        ),
        (
            "edu_neury_skill",
            "Neury, pubblica una Human Skill su Market: title 'DEMO USECASE Tutor Matematica Horizon', "
            "description 'Tutor live verification education', category 'Human Skills', "
            "price '35', currency 'Neurons (N)', session_mode 'one_on_one', "
            f"availability [{{'start_ts':{int(edu_start.timestamp())},'end_ts':{int(edu_end.timestamp())}}}].",
            70,
        ),
        (
            "edu_neury_diary",
            "Neury, fai diary.post con messaggio: 'DEMO USECASE riflessione classe 3B - live verification education'.",
            40,
        ),
        (
            "edu_neury_group",
            "Neury, crea un gruppo chat 'DEMO USECASE Classe 3B Horizon' con groups.create. "
            "Se servono peers, usa un peer dalla lista peers.list.",
            55,
        ),
        (
            "ist_neury_vote",
            "Neury, crea un voto con votes.create: topic 'DEMO USECASE Referendum piste ciclabili Rivara', "
            "options ['Si','No','Astenuto'], expiry_seconds 7200, "
            "description 'Consultazione live verification istituzioni'.",
            70,
        ),
        (
            "ist_neury_vote_cast",
            "Neury, con votes.list trova il referendum DEMO USECASE, fai votes.cast choice Si, poi votes.results.",
            70,
        ),
        (
            "ist_neury_public",
            "Neury, esegui public_files.search query 'demo' e apri public_files.manage.open.",
            40,
        ),
        (
            "zz_neury_verify",
            "Neury, verifica con i tool: market.search query 'DEMO USECASE', "
            "rooms.list, votes.list, calendar.list per domani. Riporta solo fatti dai tool.",
            80,
        ),
    ]

    for tag, prompt, wait_sec in prompts:
        try:
            neury_type(prompt, tag, wait_sec=wait_sec)
        except Exception as e:
            log(tag, False, f"exception: {e}")
            shot(f"{tag}_error")

    # Re-check calendar after Neury
    calendar_find("DEMO USECASE")

    # Open calendar/market pages for evidence if projector is up
    try:
        code, _ = http_json("https://127.0.0.1:12358/ping", timeout=5)
        log("projector_up", code == 200, code)
        # screenshot via chrome headless
        chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        for url, name in [
            ("https://127.0.0.1:12358/calendar", "live_calendar_after"),
            ("https://127.0.0.1:12358/market", "live_market_after"),
            ("https://127.0.0.1:12358/vault", "live_vault_after"),
        ]:
            dst = str(SHOT / f"{name}.png")
            subprocess.run(
                [chrome, "--headless=new", "--disable-gpu", "--ignore-certificate-errors",
                 "--window-size=1400,900", f"--screenshot={dst}", url],
                timeout=60,
                check=False,
            )
            log("shot_" + name, Path(dst).exists(), dst)
    except Exception as e:
        log("projector_shots", False, str(e))

    SUMMARY["finished"] = datetime.now(ROME).isoformat()
    SUMMARY["passed"] = sum(1 for s in SUMMARY["steps"] if s.get("ok"))
    SUMMARY["total"] = len(SUMMARY["steps"])
    (OUT / "summary_desktop.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", SUMMARY["passed"], "/", SUMMARY["total"])


if __name__ == "__main__":
    main()
