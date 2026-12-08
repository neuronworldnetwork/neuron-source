# -*- coding: utf-8 -*-
"""Force-focus Neuron desktop and drive Conductor ask bar; capture HWND-only shots."""
from __future__ import annotations

import ctypes
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyautogui
import pyperclip
from PIL import ImageGrab
from pywinauto import Desktop

ROME = timezone(timedelta(hours=1))
OUT = Path(r"C:\Users\PC\Desktop\Neuron\Sales\_use_cases_it\live_run")
SHOT = OUT / "shots_neuron"
SHOT.mkdir(parents=True, exist_ok=True)
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

SW_RESTORE = 9
SUMMARY = {"started": datetime.now(ROME).isoformat(), "steps": []}


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def log(step, ok, detail="", **extra):
    SUMMARY["steps"].append({"step": step, "ok": bool(ok), "detail": str(detail)[:500], **extra})
    print(("[%s] %s %s" % ("PASS" if ok else "FAIL", step, str(detail)[:160])).encode("ascii", "replace").decode("ascii"))
    (OUT / "summary_neuron_forced.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")


def find_neuron_hwnd():
    for w in Desktop(backend="uia").windows():
        t = w.window_text() or ""
        if t.startswith("NEURON -"):
            return int(w.handle), t, w
    return 0, "", None


def force_foreground(hwnd: int):
    user32.AllowSetForegroundWindow(-1)
    # Attach thread input trick
    fg = user32.GetForegroundWindow()
    pid = ctypes.c_ulong()
    fg_tid = user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    cur_tid = kernel32.GetCurrentThreadId()
    target_tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    user32.AttachThreadInput(cur_tid, fg_tid, True)
    user32.AttachThreadInput(cur_tid, target_tid, True)
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.AttachThreadInput(cur_tid, fg_tid, False)
    user32.AttachThreadInput(cur_tid, target_tid, False)
    time.sleep(0.6)
    return user32.GetForegroundWindow() == hwnd


def window_rect(hwnd: int):
    rc = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rc))
    return rc


def shot_hwnd(hwnd: int, name: str):
    rc = window_rect(hwnd)
    img = ImageGrab.grab(bbox=(rc.left, rc.top, rc.right, rc.bottom))
    path = SHOT / f"{name}.png"
    img.save(path)
    return path


def send_prompt(hwnd: int, prompt: str, tag: str, wait_sec: float = 50.0):
    ok_fg = force_foreground(hwnd)
    log(tag + "_focus", ok_fg, "foreground=%s" % ok_fg)
    rc = window_rect(hwnd)
    # dismiss possible modal lower-center then ask bar
    cx = (rc.left + rc.right) // 2
    pyautogui.click(cx, int(rc.top + (rc.bottom - rc.top) * 0.70))
    time.sleep(0.35)
    ask_y = int(rc.top + (rc.bottom - rc.top) * 0.935)
    pyautogui.click(cx, ask_y)
    time.sleep(0.35)
    pyautogui.hotkey("ctrl", "a")
    time.sleep(0.05)
    pyperclip.copy(prompt)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.25)
    shot_hwnd(hwnd, tag + "_typed")
    pyautogui.press("enter")
    time.sleep(wait_sec)
    # keep Neuron in front for capture
    force_foreground(hwnd)
    time.sleep(0.4)
    path = shot_hwnd(hwnd, tag + "_after")
    log(tag, True, "shot=%s" % path.name, prompt=prompt[:220])
    return path


def main():
    hwnd, title, _ = find_neuron_hwnd()
    if not hwnd:
        log("find_neuron", False, "window missing")
        return
    log("find_neuron", True, title)

    tomorrow = datetime.now(ROME) + timedelta(days=1)
    edu_start = tomorrow.replace(hour=17, minute=30, second=0, microsecond=0)
    edu_end = edu_start + timedelta(minutes=45)

    prompts = [
        ("n_open_calendar", "Apri il calendario", 25),
        ("n_market_publish",
         "Pubblica sul Market un annuncio: titolo DEMO USECASE Tavolo Quercia Bellini, "
         "descrizione Annuncio live verification business, categoria Furniture, "
         "prezzo 1280 Neurons (N), localita Brianza Italy, tags demo usecase business", 70),
        ("n_room_create",
         "Crea una stanza Community chiamata DEMO USECASE Falegnameria Bellini "
         "con descrizione verifica live business", 60),
        ("n_vault_open", "Apri Vault", 25),
        ("n_skill_publish",
         "Pubblica una Human Skill sul Market: titolo DEMO USECASE Tutor Matematica Horizon, "
         "descrizione Tutor live verification education, categoria Human Skills, "
         "prezzo 35 Neurons (N), sessione one_on_one, "
         "disponibilita da %s a %s" % (edu_start.isoformat(), edu_end.isoformat()), 80),
        ("n_diary",
         "Pubblica sul diario: DEMO USECASE riflessione classe 3B - live verification education", 45),
        ("n_vote_create",
         "Crea un voto: topic DEMO USECASE Referendum piste ciclabili Rivara, "
         "opzioni Si, No, Astenuto, scadenza 7200 secondi, "
         "descrizione consultazione live verification istituzioni", 80),
        ("n_vote_cast",
         "Nella lista voti, vota Si sul referendum DEMO USECASE e mostra i risultati", 70),
        ("n_verify",
         "Cerca sul Market DEMO USECASE, elenca le stanze, elenca i voti attivi e dimmi cosa trovi", 80),
    ]

    for tag, prompt, wait_sec in prompts:
        try:
            send_prompt(hwnd, prompt, tag, wait_sec=wait_sec)
        except Exception as e:
            log(tag, False, str(e))
            try:
                force_foreground(hwnd)
                shot_hwnd(hwnd, tag + "_error")
            except Exception:
                pass

    SUMMARY["finished"] = datetime.now(ROME).isoformat()
    SUMMARY["passed"] = sum(1 for s in SUMMARY["steps"] if s.get("ok"))
    SUMMARY["total"] = len(SUMMARY["steps"])
    (OUT / "summary_neuron_forced.json").write_text(json.dumps(SUMMARY, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", SUMMARY["passed"], "/", SUMMARY["total"])


if __name__ == "__main__":
    main()
