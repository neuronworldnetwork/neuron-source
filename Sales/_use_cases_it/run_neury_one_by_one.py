# -*- coding: utf-8 -*-
"""Send one Neury prompt at a time via Invia button; capture Neuron HWND shots."""
from __future__ import annotations

import ctypes
import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyautogui
import pyperclip
from PIL import ImageGrab
from pywinauto import Desktop

ROME = timezone(timedelta(hours=1))
OUT = Path(r"C:\Users\PC\Desktop\Neuron\Sales\_use_cases_it\live_run")
SHOT = OUT / "shots_neury_ok"
SHOT.mkdir(parents=True, exist_ok=True)
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
SUMMARY = {"started": datetime.now(ROME).isoformat(), "steps": []}


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def log(step, ok, detail="", **extra):
    SUMMARY["steps"].append({"step": step, "ok": bool(ok), "detail": str(detail)[:600], **extra})
    print(("[%s] %s %s" % ("PASS" if ok else "FAIL", step, str(detail)[:180])).encode("ascii", "replace").decode("ascii"))
    (OUT / "summary_one_by_one.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")


def find_neuron_hwnd():
    for w in Desktop(backend="uia").windows():
        t = w.window_text() or ""
        if t.startswith("NEURON -"):
            return int(w.handle), t
    return 0, ""


def force_fg(hwnd):
    user32.AllowSetForegroundWindow(-1)
    fg = user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    fg_tid = user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    cur = kernel32.GetCurrentThreadId()
    tgt = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    user32.AttachThreadInput(cur, fg_tid, True)
    user32.AttachThreadInput(cur, tgt, True)
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.AttachThreadInput(cur, fg_tid, False)
    user32.AttachThreadInput(cur, tgt, False)
    time.sleep(0.5)
    return user32.GetForegroundWindow() == hwnd


def rect(hwnd):
    rc = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rc))
    return rc


def shot(hwnd, name):
    rc = rect(hwnd)
    img = ImageGrab.grab(bbox=(rc.left, rc.top, rc.right, rc.bottom))
    p = SHOT / f"{name}.png"
    img.save(p)
    return p


def minimize_distractors():
    for w in Desktop(backend="uia").windows():
        t = w.window_text() or ""
        if any(x in t for x in ("Cursor", "Grok Build", "Word", "Blocco note", "AdminConsole", "Admin & Module", "Photoshop")):
            try:
                w.minimize()
            except Exception:
                pass


def open_neury_overlay(hwnd):
    force_fg(hwnd)
    rc = rect(hwnd)
    # Bottom ask / Chiedi a Neury region then maybe already open
    # Click taskbar-ish "Neury" area is unreliable; use home CTA approx
    cx = (rc.left + rc.right) // 2
    # Click lower home "Chiedi a Neury" pill (~0.62 vertical on prior home shot) then ask bar
    pyautogui.click(cx - 80, int(rc.top + (rc.bottom - rc.top) * 0.62))
    time.sleep(0.8)
    # If overlay already open, click its text area center-lower
    # Neury dialog roughly centered; text box ~ 55% down of dialog
    # From screenshots dialog fills a lot of center; click text area then Svuota then type
    pyautogui.click(cx, int(rc.top + (rc.bottom - rc.top) * 0.72))
    time.sleep(0.3)
    shot(hwnd, "00_neury_open")


def click_svuota(hwnd):
    rc = rect(hwnd)
    # Svuota button near bottom of Neury dialog - approx left of center row
    # From UI: Allega, Fermati/Formati, Svuota, Insegna, Discuti, Invia
    # Rough: Svuota around x= cx-80, y=0.82 of screen when dialog centered
    cx = (rc.left + rc.right) // 2
    y = int(rc.top + (rc.bottom - rc.top) * 0.82)
    for dx in (-120, -60, 0):
        force_fg(hwnd)
        pyautogui.click(cx + dx, y)
        time.sleep(0.15)


def click_invia(hwnd):
    rc = rect(hwnd)
    cx = (rc.left + rc.right) // 2
    y = int(rc.top + (rc.bottom - rc.top) * 0.82)
    # Invia is rightmost action before mic - try several x
    for dx in (220, 260, 180, 300):
        force_fg(hwnd)
        pyautogui.click(cx + dx, y)
        time.sleep(0.1)


def send_one(hwnd, prompt, tag, wait_sec=90.0):
    force_fg(hwnd)
    open_neury_overlay(hwnd)
    click_svuota(hwnd)
    time.sleep(0.3)
    # Focus text box
    rc = rect(hwnd)
    cx = (rc.left + rc.right) // 2
    pyautogui.click(cx, int(rc.top + (rc.bottom - rc.top) * 0.70))
    time.sleep(0.2)
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.05)
    pyperclip.copy(prompt)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.4)
    shot(hwnd, tag + "_typed")
    click_invia(hwnd)
    # also press enter as backup
    pyautogui.press("enter")
    time.sleep(wait_sec)
    force_fg(hwnd)
    p = shot(hwnd, tag + "_after")
    log(tag, True, p.name, prompt=prompt[:240])
    return p


def calendar_check():
    try:
        with urllib.request.urlopen("http://127.0.0.1:12359/api/calendar/list", timeout=10) as r:
            data = json.loads(r.read().decode())
        dem = [e for e in (data.get("entries") or []) if "DEMO USECASE" in str(e.get("title") or "")]
        log("calendar_demo_events", bool(dem), {"count": len(dem), "titles": [e.get("title") for e in dem]})
        return dem
    except Exception as e:
        log("calendar_demo_events", False, str(e))
        return []


def main():
    minimize_distractors()
    hwnd, title = find_neuron_hwnd()
    if not hwnd:
        log("find", False, "no neuron")
        return
    log("find", True, title)
    calendar_check()

    tomorrow = datetime.now(ROME) + timedelta(days=1)
    edu_start = tomorrow.replace(hour=17, minute=30, second=0, microsecond=0)
    edu_end = edu_start + timedelta(minutes=45)

    jobs = [
        ("cal_open", "Apri il mio calendario", 40),
        ("mkt_publish",
         "Pubblica un annuncio sul Market con titolo DEMO USECASE Tavolo Quercia Bellini, "
         "descrizione Annuncio live verification business, categoria Furniture, "
         "prezzo 1280, valuta Neurons (N), localita Brianza Italy, tags demo usecase business", 100),
        ("room_create",
         "Crea una community room chiamata DEMO USECASE Falegnameria Bellini "
         "con descrizione verifica live business", 90),
        ("vault_open", "Apri Vault", 35),
        ("skill_publish",
         "Pubblica una Human Skill: titolo DEMO USECASE Tutor Matematica Horizon, "
         "descrizione Tutor live verification education, categoria Human Skills, "
         "prezzo 35, valuta Neurons (N), modalita one_on_one, "
         "slot disponibili dal %s al %s" % (edu_start.strftime("%Y-%m-%d %H:%M"), edu_end.strftime("%Y-%m-%d %H:%M")), 110),
        ("diary_post",
         "Pubblica sul diario questo testo: DEMO USECASE riflessione classe 3B - live verification education", 70),
        ("vote_create",
         "Crea un voto con topic DEMO USECASE Referendum piste ciclabili Rivara, "
         "opzioni Si; No; Astenuto, scadenza 7200 secondi, "
         "descrizione consultazione live verification istituzioni", 110),
        ("verify_all",
         "Cerca sul Market la query DEMO USECASE, elenca le stanze, elenca i voti e riassumi cosa esiste davvero", 100),
    ]

    for tag, prompt, wait_sec in jobs:
        try:
            send_one(hwnd, prompt, tag, wait_sec=wait_sec)
        except Exception as e:
            log(tag, False, str(e))
            try:
                force_fg(hwnd)
                shot(hwnd, tag + "_err")
            except Exception:
                pass

    calendar_check()
    SUMMARY["finished"] = datetime.now(ROME).isoformat()
    SUMMARY["passed"] = sum(1 for s in SUMMARY["steps"] if s.get("ok"))
    SUMMARY["total"] = len(SUMMARY["steps"])
    (OUT / "summary_one_by_one.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", SUMMARY["passed"], "/", SUMMARY["total"])


if __name__ == "__main__":
    main()
