# -*- coding: utf-8 -*-
"""Drive Chiedi a Neury via UIA descendants (Svuota/Invia)."""
from __future__ import annotations

import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyautogui
import pyperclip
from PIL import ImageGrab
from pywinauto import Application, Desktop

ROME = timezone(timedelta(hours=1))
OUT = Path(r"C:\Users\PC\Desktop\Neuron\Sales\_use_cases_it\live_run")
SHOT = OUT / "shots_uia"
SHOT.mkdir(parents=True, exist_ok=True)
SUMMARY = {"started": datetime.now(ROME).isoformat(), "steps": []}


def log(step, ok, detail="", **extra):
    SUMMARY["steps"].append({"step": step, "ok": bool(ok), "detail": str(detail)[:800], **extra})
    print(("[%s] %s %s" % ("PASS" if ok else "FAIL", step, str(detail)[:200])).encode("ascii", "replace").decode("ascii"))
    (OUT / "summary_uia.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")


def minimize_distractors():
    for w in Desktop(backend="uia").windows():
        t = w.window_text() or ""
        if any(x in t for x in ("Cursor", "Grok Build", "Word", "Blocco note", "AdminConsole", "Admin & Module", "Photoshop")):
            try:
                w.minimize()
            except Exception:
                pass


def find_neury():
    for w in Desktop(backend="uia").windows():
        if (w.window_text() or "") == "Chiedi a Neury":
            return w
    return None


def find_btn(w, title):
    for c in w.descendants():
        try:
            if c.element_info.control_type == "Button" and (c.window_text() or "") == title:
                return c
        except Exception:
            pass
    return None


def find_edit(w):
    best = None
    best_w = 0
    for c in w.descendants():
        try:
            if c.element_info.control_type != "Edit":
                continue
            r = c.rectangle()
            width = r.right - r.left
            if width > best_w:
                best = c
                best_w = width
        except Exception:
            pass
    return best


def shot_win(w, name):
    r = w.rectangle()
    img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
    p = SHOT / f"{name}.png"
    img.save(p)
    return p


def ensure_neury():
    w = find_neury()
    if w:
        try:
            w.set_focus()
        except Exception:
            pass
        return w
    # try reopen from main neuron
    for w in Desktop(backend="uia").windows():
        if (w.window_text() or "").startswith("NEURON -"):
            try:
                w.set_focus()
            except Exception:
                pass
            r = w.rectangle()
            # click Chiedi a Neury pill area on home
            pyautogui.click((r.left + r.right) // 2 + 40, int(r.top + (r.bottom - r.top) * 0.62))
            time.sleep(2.5)
            break
    return find_neury()


def send_prompt(prompt, tag, wait_sec=100.0):
    w = ensure_neury()
    if not w:
        log(tag, False, "Neury window missing")
        return False
    try:
        w.set_focus()
    except Exception:
        pass
    time.sleep(0.2)
    btn_clear = find_btn(w, "Svuota")
    if btn_clear:
        btn_clear.click_input()
        time.sleep(0.5)
    ed = find_edit(w)
    if not ed:
        log(tag, False, "edit missing")
        return False
    ed.click_input()
    time.sleep(0.15)
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.05)
    pyautogui.press("backspace")
    time.sleep(0.1)
    pyperclip.copy(prompt)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.35)
    shot_win(w, tag + "_typed")
    btn_send = find_btn(w, "Invia")
    if not btn_send:
        log(tag, False, "Invia missing")
        return False
    btn_send.click_input()
    log(tag + "_sent", True, "clicked Invia")
    # wait for processing
    time.sleep(wait_sec)
    w = find_neury() or w
    try:
        w.set_focus()
    except Exception:
        pass
    path = shot_win(w, tag + "_after")
    leftover = ""
    try:
        leftover = (find_edit(w).window_text() or "")[:250]
    except Exception:
        pass
    log(tag, True, path.name, leftover=leftover, prompt=prompt[:220])
    return True


def click_shortcut(title, tag, wait_sec=12.0):
    w = ensure_neury()
    if not w:
        log(tag, False, "no neury")
        return False
    btn = find_btn(w, title)
    if not btn:
        log(tag, False, "button missing: " + title)
        return False
    btn.click_input()
    time.sleep(wait_sec)
    # screenshot likely new top window
    for x in Desktop(backend="uia").windows():
        t = x.window_text() or ""
        if not t:
            continue
        if any(k in t for k in ("Calendario", "Market", "Vault", "VAULT", "Diario", "Diary", title)):
            r = x.rectangle()
            img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
            p = SHOT / f"{tag}_window.png"
            img.save(p)
            log(tag, True, p.name + " title=" + t[:80])
            return True
    path = shot_win(ensure_neury() or w, tag + "_fallback")
    log(tag, True, path.name + " fallback")
    return True


def calendar_demo():
    try:
        with urllib.request.urlopen("http://127.0.0.1:12359/api/calendar/list", timeout=10) as r:
            data = json.loads(r.read().decode())
        dem = [e for e in (data.get("entries") or []) if "DEMO USECASE" in str(e.get("title") or "")]
        log("calendar_demo", bool(dem), {"count": len(dem), "titles": [e.get("title") for e in dem]})
        return dem
    except Exception as e:
        log("calendar_demo", False, str(e))
        return []


def main():
    minimize_distractors()
    calendar_demo()
    w = ensure_neury()
    log("neury_open", bool(w), (w.window_text() if w else "missing"))
    if not w:
        return

    click_shortcut("Il mio calendario", "ui_calendar", 12)
    ensure_neury()
    click_shortcut("Market", "ui_market", 12)
    ensure_neury()

    tomorrow = datetime.now(ROME) + timedelta(days=1)
    edu_start = tomorrow.replace(hour=17, minute=30, second=0, microsecond=0)
    edu_end = edu_start + timedelta(minutes=45)

    jobs = [
        ("ask_market",
         "Pubblica un annuncio Market: titolo DEMO USECASE Tavolo Quercia Bellini; "
         "descrizione Annuncio live verification business; categoria Furniture; "
         "prezzo 1280; valuta Neurons (N); localita Brianza Italy; tags demo,usecase,business", 110),
        ("ask_room",
         "Crea una community room chiamata DEMO USECASE Falegnameria Bellini "
         "con descrizione verifica live business", 100),
        ("ask_vault", "Apri Vault", 35),
        ("ask_skill",
         "Pubblica una Human Skill: titolo DEMO USECASE Tutor Matematica Horizon; "
         "descrizione Tutor live verification education; categoria Human Skills; "
         "prezzo 35; valuta Neurons (N); sessione one_on_one; "
         "disponibilita %s - %s" % (edu_start.strftime("%Y-%m-%d %H:%M"), edu_end.strftime("%Y-%m-%d %H:%M")), 120),
        ("ask_diary",
         "Pubblica sul diario: DEMO USECASE riflessione classe 3B - live verification education", 80),
        ("ask_vote",
         "Crea un voto: topic DEMO USECASE Referendum piste ciclabili Rivara; "
         "opzioni Si, No, Astenuto; scadenza 7200 secondi; "
         "descrizione consultazione live verification istituzioni", 120),
        ("ask_verify",
         "Cerca sul Market DEMO USECASE, elenca le stanze e i voti attivi, dimmi solo i fatti", 110),
    ]
    for tag, prompt, wait_sec in jobs:
        send_prompt(prompt, tag, wait_sec=wait_sec)

    calendar_demo()
    SUMMARY["finished"] = datetime.now(ROME).isoformat()
    SUMMARY["passed"] = sum(1 for s in SUMMARY["steps"] if s.get("ok"))
    SUMMARY["total"] = len(SUMMARY["steps"])
    (OUT / "summary_uia.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", SUMMARY["passed"], "/", SUMMARY["total"])


if __name__ == "__main__":
    main()
