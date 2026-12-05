# LocalThirdPartyTools.py - Run Hive batch tools on this PC from the Tools panel.
#
# Reuses HiveToolPrep install + HiveJobCatalog runners. Neuron does not ship or
# sell these apps; the user consents to download them for local work. Credits:
# System/THIRD_PARTY_LICENSES/_HIVE_PEER_TOOLS/
import os
import shutil
import threading

from PySide6.QtCore import Qt, QObject, Signal, QThread, QTimer, QSize
from PySide6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QBrush, QLinearGradient
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QTextEdit, QFileDialog, QComboBox, QWidget, QMessageBox,
    QProgressBar, QApplication, QAbstractItemView,
)

import Support.Header as init

# Curated local catalog: Hive TOOL_SPECS keys with allowed licenses + catalog jobs.
# icon = Tools_*.webp under User/Media/Images/Support (optional).
LOCAL_TOOL_ENTRIES = (
    {'key': 'ffmpeg', 'blurb': 'Convert, compress, and extract audio from video', 'hue': 200, 'icon': 'Tools_Ffmpeg.webp'},
    {'key': 'blender', 'blurb': 'Render 3D scenes and stills in the background', 'hue': 28, 'icon': 'Tools_Blender.webp'},
    {'key': 'whisper-cli', 'blurb': 'Transcribe speech into text or subtitles', 'hue': 265, 'icon': 'Tools_Whisper.webp'},
    {'key': 'piper', 'blurb': 'Turn written words into spoken voiceovers', 'hue': 145, 'icon': 'Tools_Piper.webp'},
    {'key': 'tesseract', 'blurb': 'Make scanned pages searchable with OCR', 'hue': 340, 'icon': 'Tools_Tesseract.webp'},
    {'key': 'soffice', 'blurb': 'Convert documents and ebooks headlessly', 'hue': 18, 'icon': 'Tools_LibreOffice.webp'},
    {'key': 'realesrgan-ncnn-vulkan', 'blurb': 'Enlarge and restore photos', 'hue': 310, 'icon': 'Tools_ESRGAN.webp'},
    {'key': 'waifu2x-ncnn-vulkan', 'blurb': 'Upscale anime-style and soft art images', 'hue': 300, 'icon': 'Tools_Waifu.webp'},
    {'key': 'darktable-cli', 'blurb': 'Develop camera RAW photos in batch', 'hue': 55, 'icon': 'Tools_Darktable.webp'},
    {'key': 'rawtherapee-cli', 'blurb': 'Develop RAW photos with RawTherapee CLI', 'hue': 40, 'icon': 'Tools_RawTherapee.webp'},
    {'key': 'demucs', 'blurb': 'Split songs into vocals and instrument stems', 'hue': 175, 'icon': 'Tools_Demucs.webp'},
    {'key': 'meshroom', 'blurb': 'Build 3D models from photo sets', 'hue': 190, 'icon': 'Tools_Meshroom.webp'},
    {'key': 'colmap', 'blurb': 'Structure-from-motion 3D reconstruction', 'hue': 210, 'icon': 'Tools_COLMAP.webp'},
    {'key': 'gdal_translate', 'blurb': 'Convert maps and geospatial layers', 'hue': 130, 'icon': 'Tools_GDAL.webp'},
    {'key': 'natron', 'blurb': 'Composite film shots with NatronRenderer', 'hue': 250, 'icon': 'Tools_Natron.webp'},
    {'key': 'opentoonz', 'blurb': 'Render 2D animation scenes', 'hue': 20, 'icon': 'Tools_Opentoonz.webp'},
    {'key': 'synfig', 'blurb': 'Render Synfig 2D animation projects', 'hue': 330, 'icon': 'Tools_Synfig.webp'},
    {'key': 'krita', 'blurb': 'Batch-export Krita illustrations', 'hue': 280, 'icon': 'Tools_Krita.webp'},
    {'key': 'freecad', 'blurb': 'Bake technical and product stills', 'hue': 160, 'icon': 'Tools_FreeCAD.webp'},
    {'key': 'godot', 'blurb': 'Bake Godot game scenes headlessly', 'hue': 220, 'icon': 'Tools_Godot.webp'},
    {'key': 'blastn', 'blurb': 'Search DNA and protein sequences', 'hue': 100, 'icon': 'Tools_NCBI_Blast.webp'},
    {'key': 'vina', 'blurb': 'Test how molecules fit (docking)', 'hue': 80, 'icon': 'Tools_AutoDock_Vina.webp'},
)

_CREDIT_DIR_BY_LABEL = {
    'Blender': 'blender',
    'LibreOffice': 'libreoffice',
    'darktable': 'darktable',
    'RawTherapee': 'rawtherapee',
    'Meshroom': 'meshroom',
    'COLMAP': 'colmap',
    'OpenDroneMap': 'opendronemap',
    'NATRON': 'natron',
    'Natron': 'natron',
    'Synfig': 'synfig',
    'synfig': 'synfig',
    'Krita': 'krita',
}

_BTN_ICON_FILES = {
    'add': ('Attach.webp', 'Open.png', 'Import.png'),
    'clear': ('Clear.png', 'Empty.png'),
    # Run / Close in the local-tool workspace (user-requested assets)
    'run': ('Play.png', 'Play.webp', 'Start.webp'),
    'close': ('RemovePeer.png', 'close.png', 'Cancel.png'),
    'save': ('Save.png', 'Save1.png'),
    'neuronize': ('Neuronize.png', 'Neuron.webp'),
    'done': ('Accept.webp', 'Ok.png'),
    'install': ('Start.webp', 'Import.png'),
    'decline': ('Cancel.png', 'close.png'),
}


def _tool_specs():
    from Support.HiveToolPrep import TOOL_SPECS
    return TOOL_SPECS


def _jobs_catalog():
    try:
        from Support.ConductorPower import _hive_mod
        mod = _hive_mod()
        jobs = getattr(mod, 'JOBS', None)
        if jobs:
            return list(jobs)
    except Exception:
        pass
    try:
        import importlib
        mod = importlib.import_module('Apps.SSDFGGHXCVBDFGDDFU12.HiveJobCatalog')
        return list(getattr(mod, 'JOBS', []) or [])
    except Exception:
        return []


def _spec_for_key(tool_key):
    specs = _tool_specs()
    return specs.get(tool_key) or {}


def _label_for_key(tool_key):
    spec = _spec_for_key(tool_key)
    return str(spec.get('label') or tool_key)


def _alias_keys_for_tool(tool_key):
    """All TOOL_SPECS keys that share this tool's display label (OR-group)."""
    specs = _tool_specs()
    label = _label_for_key(tool_key)
    out = []
    for name, spec in specs.items():
        if (spec.get('label') or name) == label:
            out.append(name)
    if tool_key not in out:
        out.insert(0, tool_key)
    return out


def _support_images_dirs():
    roots = []
    try:
        main = getattr(init, 'MAIN_PATH', '') or ''
        if main:
            roots.append(os.path.join(main, 'User', 'Media', 'Images', 'Support'))
            roots.append(os.path.join(main, 'User', 'Media', 'Images', 'support'))
    except Exception:
        pass
    here = os.path.dirname(os.path.abspath(__file__))
    roots.append(os.path.normpath(os.path.join(here, '..', 'User', 'Media', 'Images', 'Support')))
    out = []
    seen = set()
    for root in roots:
        key = os.path.normcase(os.path.abspath(root))
        if key in seen:
            continue
        seen.add(key)
        if os.path.isdir(root):
            out.append(root)
    return out


def _resolve_media_file(*names):
    for root in _support_images_dirs():
        for name in names:
            if not name:
                continue
            path = os.path.join(root, name)
            if os.path.isfile(path):
                return path
    return ''


def _button_icon(kind):
    names = _BTN_ICON_FILES.get(str(kind or ''), ())
    path = _resolve_media_file(*names)
    if not path:
        return QIcon()
    return QIcon(path)


def _entry_for_key(tool_key):
    for entry in LOCAL_TOOL_ENTRIES:
        if entry.get('key') == tool_key:
            return entry
    return {}


# Install-status cache so Tools reopen stays snappy (seconds).
_INSTALL_STATUS_CACHE = {}
_INSTALL_STATUS_TTL_SEC = 90.0


def _now_sec():
    import time
    return time.time()


def invalidate_install_status_cache(tool_key=None):
    """Drop cached ready/not-ready flags (after install or force refresh)."""
    if tool_key is None:
        _INSTALL_STATUS_CACHE.clear()
        return
    _INSTALL_STATUS_CACHE.pop(str(tool_key or ''), None)


def tool_install_status(tool_key, use_cache=True):
    """True if any OR-group alias for this tool is installed on this PC."""
    key = str(tool_key or '').strip()
    if not key:
        return False
    if use_cache:
        hit = _INSTALL_STATUS_CACHE.get(key)
        if hit is not None:
            installed, stamp = hit
            if (_now_sec() - float(stamp or 0)) <= _INSTALL_STATUS_TTL_SEC:
                return bool(installed)
    from Support.HiveToolPrep import tool_is_installed
    spec = _spec_for_key(key)
    installed = False
    for alias in _alias_keys_for_tool(key):
        if tool_is_installed(alias, _spec_for_key(alias) or spec):
            installed = True
            break
    _INSTALL_STATUS_CACHE[key] = (installed, _now_sec())
    return installed


def scan_install_statuses(tool_keys=None):
    """
    Blocking scan for ready/not-ready (call from a worker thread).
    Returns {tool_key: bool}.
    """
    keys = list(tool_keys or [e['key'] for e in LOCAL_TOOL_ENTRIES])
    out = {}
    for key in keys:
        out[key] = tool_install_status(key, use_cache=False)
    return out


def local_tool_entries(check_installed=True):
    """
    Catalog rows for the Tools panel.
    check_installed=False skips PATH/disk probes (fast open); installed is None.
    """
    rows = []
    for entry in LOCAL_TOOL_ENTRIES:
        key = entry['key']
        spec = _spec_for_key(key)
        if not spec:
            continue
        label = str(spec.get('label') or key)
        if check_installed:
            installed = tool_install_status(key, use_cache=True)
        else:
            # Prefer stale cache for instant dots; else unknown until async scan
            hit = _INSTALL_STATUS_CACHE.get(key)
            installed = bool(hit[0]) if hit is not None else None
        rows.append({
            'key': key,
            'label': label,
            'blurb': entry.get('blurb') or '',
            'license': str(spec.get('license') or ''),
            'hue': int(entry.get('hue') or 200),
            'icon': entry.get('icon') or '',
            'installed': installed,
            # Short tip only — full PACKAGE_INFO is loaded in the workspace dialog
            'credits': short_credits_for_tool(key),
        })
    return rows


def jobs_for_tool(tool_key):
    aliases = set(_alias_keys_for_tool(tool_key))
    out = []
    for job in _jobs_catalog():
        tools = [str(t or '').strip() for t in (job.get('tools') or [])]
        if any(t in aliases for t in tools):
            out.append(job)
    return out


def _licenses_root():
    try:
        root = getattr(init, 'MAIN_PATH', '') or ''
        return os.path.join(root, 'System', 'THIRD_PARTY_LICENSES', '_HIVE_PEER_TOOLS')
    except Exception:
        return ''


def short_credits_for_tool(tool_key):
    """Fast tip text (no PACKAGE_INFO disk reads)."""
    spec = _spec_for_key(tool_key)
    label = str(spec.get('label') or tool_key)
    license_name = str(spec.get('license') or '')
    lines = [
        '%s is a third-party open-source project.' % label,
        'Neuron does not ship or sell this tool.',
    ]
    if license_name:
        lines.append('License: %s' % license_name)
    if spec.get('github'):
        lines.append('Source: github.com/%s' % spec.get('github'))
    elif spec.get('winget_id'):
        lines.append('Install channel: winget (%s)' % spec.get('winget_id'))
    elif spec.get('bundled'):
        lines.append('Already included with Neuron for Hive and local work.')
    return '\n'.join(lines)


def credits_text_for_tool(tool_key):
    lines = [short_credits_for_tool(tool_key)]
    label = _label_for_key(tool_key)
    credit_dir = _CREDIT_DIR_BY_LABEL.get(label)
    root = _licenses_root()
    if credit_dir and root:
        pkg = os.path.join(root, credit_dir, 'PACKAGE_INFO.txt')
        readme = os.path.join(root, credit_dir, 'README.txt')
        for path in (pkg, readme):
            if os.path.isfile(path):
                try:
                    with open(path, 'r', encoding='utf-8', errors='replace') as fh:
                        body = fh.read().strip()
                    if body:
                        lines.append('')
                        lines.append(body[:900])
                    break
                except Exception:
                    pass
    lines.append('')
    lines.append('Attribution: System/THIRD_PARTY_LICENSES/_HIVE_PEER_TOOLS/')
    return '\n'.join(lines)


def _status_colors(installed):
    """Return (fill, rim) for ready / needs download / checking."""
    if installed is None:
        return QColor(148, 163, 184), QColor(255, 255, 255, 210)  # slate = checking
    if installed:
        return QColor(34, 197, 94), QColor(255, 255, 255, 230)  # green ready
    return QColor(239, 68, 68), QColor(255, 255, 255, 230)  # red needs download


def _paint_status_badge(painter, w, h, installed):
    """
    Modern status cue that stays readable on real Tools_*.webp logos:
    - full-width accent bar under the art
    - large corner orb with light rim (not a tiny scaled-away dot)
    """
    fill, rim = _status_colors(installed)
    bar_h = max(4, h // 10)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(QColor(10, 14, 22, 160)))
    painter.drawRoundedRect(2, h - bar_h - 2, w - 4, bar_h, 2, 2)
    painter.setBrush(QBrush(fill))
    painter.drawRoundedRect(2, h - bar_h - 2, w - 4, bar_h, 2, 2)

    # Corner orb — size relative to icon so list scaling cannot erase it
    orb = max(14, int(min(w, h) * 0.28))
    margin = max(3, orb // 6)
    cx = w - margin - orb // 2
    cy = h - bar_h - margin - orb // 2
    # Dark pad behind orb so it pops on bright logos
    painter.setBrush(QBrush(QColor(15, 18, 28, 230)))
    painter.drawEllipse(cx - orb // 2 - 2, cy - orb // 2 - 2, orb + 4, orb + 4)
    painter.setBrush(QBrush(fill))
    painter.drawEllipse(cx - orb // 2, cy - orb // 2, orb, orb)
    from PySide6.QtGui import QPen
    pen = QPen(rim)
    pen.setWidth(max(2, orb // 8))
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(cx - orb // 2, cy - orb // 2, orb, orb)


def make_tool_icon(label, hue=200, size=(96, 72), installed=None, icon_file='', tool_key=''):
    """Load Tools_*.webp when present; else initials tile. Status bar + orb overlay."""
    w, h = max(48, int(size[0])), max(40, int(size[1]))
    entry = _entry_for_key(tool_key) if tool_key else {}
    file_name = icon_file or entry.get('icon') or ''
    path = _resolve_media_file(file_name) if file_name else ''
    pm = QPixmap(w, h)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        # Reserve bottom strip for the status bar so logos are not clipped badly
        bar_h = max(4, h // 10)
        art_h = max(24, h - bar_h - 4)
        src = QPixmap(path) if path else QPixmap()
        if not src.isNull():
            scaled = src.scaled(
                w - 6, art_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            x = (w - scaled.width()) // 2
            y = max(2, (art_h - scaled.height()) // 2 + 2)
            painter.drawPixmap(x, y, scaled)
        else:
            grad = QLinearGradient(0, 0, w, art_h)
            c1 = QColor.fromHsv(int(hue) % 360, 90, 70)
            c2 = QColor.fromHsv((int(hue) + 40) % 360, 110, 45)
            grad.setColorAt(0.0, c1)
            grad.setColorAt(1.0, c2)
            painter.setBrush(QBrush(grad))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(2, 2, w - 4, art_h - 2, 10, 10)
            words = [p for p in str(label or '?').replace('-', ' ').split() if p]
            initials = ''.join(p[0] for p in words[:2]).upper() or '?'
            painter.setPen(QColor(245, 245, 245))
            font = QFont('Segoe UI', max(11, h // 4), QFont.Weight.Bold)
            painter.setFont(font)
            painter.drawText(2, 2, w - 4, art_h - 2, Qt.AlignmentFlag.AlignCenter, initials)
        # Always paint a cue (gray while checking; green/red after scan)
        _paint_status_badge(painter, w, h, installed)
    finally:
        painter.end()
    return QIcon(pm)


def _status_tip(installed, license_name='', credits=''):
    if installed is None:
        status = 'Checking install status...'
    elif installed:
        status = 'Ready on this PC'
    else:
        status = 'Not downloaded yet'
    tip_bits = [status]
    if license_name:
        tip_bits.append('License: %s' % license_name)
    tooltip = '\n'.join(tip_bits)
    if credits:
        tooltip = tooltip + '\n\n' + credits
    return tooltip


def _list_icon_pixel_size(lst):
    """Render badges at list icon size (or a readable minimum)."""
    try:
        isz = lst.iconSize()
        w = max(72, int(isz.width() or 0))
        h = max(56, int(isz.height() or 0))
        return (w, h)
    except Exception:
        return (72, 56)


def populate_third_party_list(lst, kind_role, key_role, kind_value, check_installed=True):
    """
    Fill a dedicated third-party QListWidget.
    Visible text is Label - blurb only; license/status live in tooltip + icon badge.
    check_installed=False is for fast Tools open (no PATH probes).
    """
    if lst is None:
        return
    lst.setSortingEnabled(False)
    try:
        lst.setUniformItemSizes(False)
    except Exception:
        pass
    icon_size = _list_icon_pixel_size(lst)
    lst.clear()
    for row in local_tool_entries(check_installed=check_installed):
        label = row.get('label') or row.get('key')
        blurb = row.get('blurb') or 'Open-source tool for local work'
        text = '%s - %s' % (label, blurb)
        installed = row.get('installed')
        item = QListWidgetItem(text)
        item.setData(kind_role, kind_value)
        item.setData(key_role, row.get('key'))
        item.setData(Qt.ItemDataRole.UserRole + 3, row.get('hue') or 200)
        item.setData(Qt.ItemDataRole.UserRole + 4, row.get('icon') or '')
        item.setData(Qt.ItemDataRole.UserRole + 5, row.get('license') or '')
        item.setData(Qt.ItemDataRole.UserRole + 6, row.get('credits') or '')
        item.setToolTip(_status_tip(installed, row.get('license') or '', row.get('credits') or ''))
        try:
            item.setIcon(make_tool_icon(
                label,
                row.get('hue') or 200,
                size=icon_size,
                installed=installed,
                icon_file=row.get('icon') or '',
                tool_key=row.get('key') or '',
            ))
        except Exception:
            pass
        lst.addItem(item)


def apply_install_statuses_to_list(lst, status_map, key_role):
    """Update ready/not-ready badges after a background scan (GUI thread)."""
    if lst is None or not isinstance(status_map, dict):
        return
    icon_size = _list_icon_pixel_size(lst)
    for i in range(lst.count()):
        item = lst.item(i)
        if item is None:
            continue
        key = item.data(key_role)
        if key not in status_map:
            continue
        installed = bool(status_map.get(key))
        label = _title_from_item_text(item.text())
        hue = item.data(Qt.ItemDataRole.UserRole + 3) or 200
        icon_file = item.data(Qt.ItemDataRole.UserRole + 4) or ''
        license_name = item.data(Qt.ItemDataRole.UserRole + 5) or ''
        credits = item.data(Qt.ItemDataRole.UserRole + 6) or ''
        item.setToolTip(_status_tip(installed, license_name, credits))
        try:
            item.setIcon(make_tool_icon(
                label,
                hue,
                size=icon_size,
                installed=installed,
                icon_file=icon_file,
                tool_key=key,
            ))
        except Exception:
            pass


def _title_from_item_text(text):
    raw = (text or '').strip()
    if ' - ' in raw:
        return raw.split(' - ', 1)[0].strip()
    return raw or '?'


def refresh_third_party_list(lst, kind_role, key_role, kind_value, check_installed=True):
    """Rebuild third-party tiles so ready dots update after install."""
    populate_third_party_list(
        lst, kind_role, key_role, kind_value, check_installed=check_installed,
    )


def _invitation_for_tool(tool_key):
    aliases = _alias_keys_for_tool(tool_key)
    return {
        'job_type': 'local_tool',
        'mesh_job_type': 'local_tool',
        'tools': list(aliases),
        'job_data': {
            'mesh_job_type': 'local_tool',
            'job_type': 'local_tool',
            'tools': list(aliases),
        },
    }


def tool_is_ready(tool_key):
    from Support.HiveToolPrep import tool_is_installed, missing_tools
    invite = _invitation_for_tool(tool_key)
    return not missing_tools(invite)


def show_local_install_prompt(tool_labels, warning='', parent=None):
    """Consent dialog for installing tools for local (non-hive) use."""
    labels = [str(x) for x in (tool_labels or []) if x]
    if not labels:
        return True
    app = QApplication.instance()
    if app is None:
        return False

    dialog = QDialog(parent)
    dialog.setWindowTitle('Install tool on this PC')
    dialog.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
    dialog.setModal(True)
    dialog.setMinimumWidth(460)
    try:
        from Support.GlobalStyle import get_main_dialog_style
        dialog.setStyleSheet(get_main_dialog_style())
    except Exception:
        pass

    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(12)

    title = QLabel('Install this tool for local use?')
    title.setFont(QFont('Segoe UI', 14, QFont.Weight.Bold))
    layout.addWidget(title)

    body = QLabel(
        'To run work on this machine, Neuron can download:\n\n  - %s\n\n'
        'These are third-party open-source apps. Neuron does not sell them. '
        'You can decline if you do not want them on this PC.'
        % '\n  - '.join(labels)
    )
    body.setWordWrap(True)
    layout.addWidget(body)

    if warning:
        warn = QLabel(str(warning))
        warn.setWordWrap(True)
        warn.setStyleSheet('color: #c9a227; font-weight: bold;')
        layout.addWidget(warn)

    row = QHBoxLayout()
    install_button = QPushButton('Download and install')
    install_button.setIcon(_button_icon('install'))
    decline_button = QPushButton('Not now')
    decline_button.setIcon(_button_icon('decline'))
    row.addWidget(install_button)
    row.addWidget(decline_button)
    layout.addLayout(row)

    choice = [False]
    install_button.clicked.connect(lambda: (choice.__setitem__(0, True), dialog.accept()))
    decline_button.clicked.connect(dialog.reject)
    dialog.raise_()
    dialog.activateWindow()
    dialog.exec()
    return bool(choice[0])


def ensure_local_tool_ready(tool_key, parent=None):
    """
    Prompt and install if missing. Returns {'ok': bool, 'message': str}.
    """
    from Support.HiveToolPrep import (
        missing_tools, machine_compatible, ensure_hive_tools_ready,
    )
    from Support.HiveInvitationUI import HiveTransferDialog

    invite = _invitation_for_tool(tool_key)
    missing = missing_tools(invite)
    if not missing:
        return {'ok': True, 'message': ''}

    labels = [(spec.get('label') or name) for name, spec in missing]
    compatible, reason = machine_compatible(invite)
    warning = ''
    if not compatible:
        warning = reason or 'This PC may not meet the recommended hardware.'

    if not show_local_install_prompt(labels, warning=warning, parent=parent):
        return {
            'ok': False,
            'message': 'Install declined. Install %s to use this tool locally.' % ', '.join(labels),
        }

    app = QApplication.instance()
    if app is None:
        return {'ok': False, 'message': 'No UI available for install.'}

    result = {'ok': False, 'message': ''}

    class _Worker(QObject):
        status = Signal(str)
        progress = Signal(int, str)
        finished = Signal(bool, str)

        def run(self):
            steps = {'n': 0}

            def progress_fn(text):
                steps['n'] += 1
                pct = min(95, 8 + steps['n'] * 12)
                msg = str(text or '')
                self.status.emit(msg)
                self.progress.emit(pct, msg)

            try:
                outcome = ensure_hive_tools_ready(
                    invite, progress_fn=progress_fn, dry_run=False, skip_compat=True,
                )
                self.progress.emit(100, 'Ready' if outcome.get('ok') else 'Failed')
                self.finished.emit(bool(outcome.get('ok')), outcome.get('reason') or '')
            except Exception as exc:
                self.finished.emit(False, str(exc))

    dialog = HiveTransferDialog(title='Preparing tool on this PC', parent=parent)
    dialog.title_label.setText('Setting up %s' % (_label_for_key(tool_key)))
    dialog.set_status('Starting...')
    dialog.raise_()
    dialog.activateWindow()
    dialog.show()

    from PySide6.QtCore import QEventLoop

    thread = QThread(dialog)
    worker = _Worker()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.status.connect(lambda t: dialog.set_status(t))
    worker.progress.connect(lambda p, t: dialog.set_progress(p, t))

    loop = QEventLoop()

    def _done(ok, reason):
        result['ok'] = bool(ok)
        result['message'] = '' if ok else (reason or 'Install failed.')
        try:
            dialog.close()
        except Exception:
            pass
        thread.quit()
        loop.quit()

    worker.finished.connect(_done)
    thread.start()
    loop.exec()
    thread.wait(2000)
    return result


def _neuronize_paths(paths, parent=None):
    room = getattr(init, 'selected_room_info', None) or {}
    room_id = room.get('room_id')
    if not room_id:
        QMessageBox.information(
            parent,
            'Neuronize',
            'Open a room first, then try Neuronize again.',
        )
        return False
    files = [p for p in (paths or []) if p and os.path.isfile(p)]
    if not files:
        QMessageBox.information(parent, 'Neuronize', 'No output files to neuronize.')
        return False
    try:
        from Support.Files import import_files
        app = getattr(init, 'main_app', None) or getattr(init, 'Neuron', None) or parent
        allowed = room.get('allowed_peers') or ''
        rtype = room.get('type') or ''
        ok = import_files(app, files, 120, 120, room_id, allowed, rtype)
        if ok:
            QMessageBox.information(
                parent,
                'Neuronize',
                'Added %s file(s) to the current room.' % len(files),
            )
        return bool(ok)
    except Exception as exc:
        QMessageBox.warning(parent, 'Neuronize', 'Could not neuronize: %s' % exc)
        return False


def _save_paths_to_disk(paths, parent=None):
    files = [p for p in (paths or []) if p and os.path.exists(p)]
    if not files:
        QMessageBox.information(parent, 'Save', 'No output files to save.')
        return False
    dest = QFileDialog.getExistingDirectory(parent, 'Save results to folder')
    if not dest:
        return False
    copied = []
    for src in files:
        try:
            name = os.path.basename(src)
            target = os.path.join(dest, name)
            base, ext = os.path.splitext(name)
            n = 1
            while os.path.exists(target):
                target = os.path.join(dest, '%s_%s%s' % (base, n, ext))
                n += 1
            if os.path.isdir(src):
                shutil.copytree(src, target)
            else:
                shutil.copy2(src, target)
            copied.append(target)
        except Exception:
            pass
    if copied:
        QMessageBox.information(
            parent,
            'Saved',
            'Copied %s item(s) to:\n%s' % (len(copied), dest),
        )
        return True
    QMessageBox.warning(parent, 'Save', 'Could not copy results.')
    return False


def show_output_disposition(paths, parent=None):
    """After a local run: save to disk, neuronize, or dismiss (sell is Phase C)."""
    files = [p for p in (paths or []) if p and os.path.exists(p)]
    dialog = QDialog(parent)
    dialog.setWindowTitle('Local tool results')
    dialog.setModal(True)
    dialog.setMinimumWidth(480)
    try:
        from Support.GlobalStyle import get_main_dialog_style
        dialog.setStyleSheet(get_main_dialog_style())
    except Exception:
        pass

    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(12)

    title = QLabel('What should we do with the output?')
    title.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
    layout.addWidget(title)

    if files:
        listing = QLabel(
            'Produced %s item(s):\n%s'
            % (len(files), '\n'.join('  - %s' % os.path.basename(p) for p in files[:12]))
        )
    else:
        listing = QLabel('No output files were produced.')
    listing.setWordWrap(True)
    layout.addWidget(listing)

    hint = QLabel(
        'Offer for sale in Promotions will arrive in a later update. '
        'For now you can save on disk or neuronize into the open room.'
    )
    hint.setWordWrap(True)
    hint.setStyleSheet('color: #9aa3b5;')
    layout.addWidget(hint)

    row = QHBoxLayout()
    btn_save = QPushButton('Save to disk')
    btn_save.setIcon(_button_icon('save'))
    btn_neuronize = QPushButton('Neuronize')
    btn_neuronize.setIcon(_button_icon('neuronize'))
    btn_done = QPushButton('Done')
    btn_done.setIcon(_button_icon('done'))
    btn_save.setEnabled(bool(files))
    btn_neuronize.setEnabled(bool(files))
    row.addWidget(btn_save)
    row.addWidget(btn_neuronize)
    row.addWidget(btn_done)
    layout.addLayout(row)

    btn_save.clicked.connect(lambda: (_save_paths_to_disk(files, dialog), None))
    btn_neuronize.clicked.connect(lambda: (_neuronize_paths(files, dialog), None))
    btn_done.clicked.connect(dialog.accept)
    dialog.exec()


class LocalToolWorkspaceDialog(QDialog):
    """Pick a catalog capability for a third-party tool and run it locally."""

    job_finished = Signal(dict)

    def __init__(self, tool_key, parent=None):
        super().__init__(parent)
        self.tool_key = str(tool_key or '').strip()
        self.label = _label_for_key(self.tool_key)
        self._jobs = []
        self._pending_files = []
        self._selected_job = None
        self._busy = False
        self._install_checked = False

        self.setWindowTitle('%s - local tool' % self.label)
        self.setMinimumSize(960, 680)
        self.resize(1100, 760)
        self.setModal(False)
        # Maximizable / resizable so list boxes can grow
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        try:
            from Support.GlobalStyle import get_main_dialog_style
            self.setStyleSheet(get_main_dialog_style())
        except Exception:
            pass

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)

        header = QHBoxLayout()
        self._icon_lbl = QLabel()
        self._icon_lbl.setFixedSize(72, 48)
        header.addWidget(self._icon_lbl)
        head_text = QVBoxLayout()
        title = QLabel(self.label)
        title.setFont(QFont('Segoe UI', 16, QFont.Weight.Bold))
        head_text.addWidget(title)
        blurb = (_entry_for_key(self.tool_key) or {}).get('blurb') or ''
        sub = QLabel(blurb or 'Run Hive capabilities for this tool on your own machine.')
        sub.setWordWrap(True)
        head_text.addWidget(sub)
        header.addLayout(head_text, 1)
        root.addLayout(header)

        # Compact scrollable credits — keep list boxes tall
        self.txt_credits = QTextEdit()
        self.txt_credits.setReadOnly(True)
        self.txt_credits.setMaximumHeight(88)
        self.txt_credits.setPlaceholderText('Loading credits...')
        self.txt_credits.setStyleSheet(
            'QTextEdit { background: rgba(0,0,0,40); border-radius: 6px; color: #c5c9d3; padding: 4px; }'
        )
        root.addWidget(self.txt_credits)

        body = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(QLabel('What you can do'))
        self.lst_jobs = QListWidget()
        self.lst_jobs.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.lst_jobs.currentItemChanged.connect(self._on_job_selected)
        left.addWidget(self.lst_jobs, 1)
        body.addLayout(left, 1)

        right = QVBoxLayout()
        self.lbl_job_title = QLabel('Select a capability')
        self.lbl_job_title.setFont(QFont('Segoe UI', 12, QFont.Weight.Bold))
        right.addWidget(self.lbl_job_title)
        self.lbl_job_blurb = QLabel('')
        self.lbl_job_blurb.setWordWrap(True)
        right.addWidget(self.lbl_job_blurb)

        right.addWidget(QLabel('Examples (click to use)'))
        self.lst_examples = QListWidget()
        self.lst_examples.itemClicked.connect(self._on_example_clicked)
        right.addWidget(self.lst_examples, 1)

        file_row = QHBoxLayout()
        self.lbl_files = QLabel('No files selected')
        file_row.addWidget(self.lbl_files, 1)
        self.btn_add = QPushButton('Add files...')
        self.btn_add.setIcon(_button_icon('add'))
        self.btn_add.clicked.connect(self._add_files)
        self.btn_clear = QPushButton('Clear')
        self.btn_clear.setIcon(_button_icon('clear'))
        self.btn_clear.clicked.connect(self._clear_files)
        file_row.addWidget(self.btn_add)
        file_row.addWidget(self.btn_clear)
        right.addLayout(file_row)

        right.addWidget(QLabel('Instruction'))
        self.txt_instruction = QTextEdit()
        self.txt_instruction.setPlaceholderText('Describe what you want...')
        self.txt_instruction.setMaximumHeight(100)
        right.addWidget(self.txt_instruction)

        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel('Output format'))
        self.cmb_format = QComboBox()
        fmt_row.addWidget(self.cmb_format, 1)
        right.addLayout(fmt_row)

        self.lbl_stage = QLabel('Opening...')
        self.lbl_stage.setStyleSheet('color: #9aa3b5;')
        right.addWidget(self.lbl_stage)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.hide()
        right.addWidget(self.bar)

        run_row = QHBoxLayout()
        self.btn_run = QPushButton('Run on this PC')
        self.btn_run.setIcon(_button_icon('run'))
        self.btn_run.clicked.connect(self._run_selected)
        self.btn_close = QPushButton('Close')
        self.btn_close.setIcon(_button_icon('close'))
        self.btn_close.clicked.connect(self.reject)
        run_row.addWidget(self.btn_run)
        run_row.addWidget(self.btn_close)
        right.addLayout(run_row)

        body.addLayout(right, 2)
        root.addLayout(body, 1)

        self.job_finished.connect(self._on_job_finished)
        # Defer heavy catalog / credits / install probe so the shell paints first
        QTimer.singleShot(0, self._populate_deferred)

    def _hue_for_key(self):
        return int((_entry_for_key(self.tool_key) or {}).get('hue') or 200)

    def _populate_deferred(self):
        """Fill jobs/credits after the window is visible (keeps UI responsive)."""
        try:
            entry = _entry_for_key(self.tool_key) or {}
            icon = make_tool_icon(
                self.label,
                self._hue_for_key(),
                size=(72, 48),
                installed=None,
                icon_file=entry.get('icon') or '',
                tool_key=self.tool_key,
            )
            self._icon_lbl.setPixmap(icon.pixmap(QSize(72, 48)))
        except Exception:
            pass
        try:
            self.txt_credits.setPlainText(credits_text_for_tool(self.tool_key))
        except Exception:
            self.txt_credits.setPlainText(short_credits_for_tool(self.tool_key))

        self._jobs = jobs_for_tool(self.tool_key)
        self.lst_jobs.clear()
        for job in self._jobs:
            item = QListWidgetItem(str(job.get('title') or job.get('id') or ''))
            item.setData(Qt.ItemDataRole.UserRole, job)
            self.lst_jobs.addItem(item)
        if not self._jobs:
            empty = QListWidgetItem('(No catalog jobs wired to this tool yet)')
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.lst_jobs.addItem(empty)
        else:
            self.lst_jobs.setCurrentRow(0)
        self.lbl_stage.setText('')
        QTimer.singleShot(50, self.check_and_offer_install)

    def check_and_offer_install(self):
        """After the window is up, prompt install if this PC still needs the app."""
        if self._install_checked:
            return
        self._install_checked = True

        class _ReadyWorker(QObject):
            finished = Signal(bool)

            def __init__(self, key):
                super().__init__()
                self.key = key

            def run(self):
                try:
                    self.finished.emit(bool(tool_is_ready(self.key)))
                except Exception:
                    self.finished.emit(True)

        thread = QThread(self)
        worker = _ReadyWorker(self.tool_key)
        worker.moveToThread(thread)
        self._ready_thread = thread
        self._ready_worker = worker
        thread.started.connect(worker.run)

        def _done(ready):
            try:
                thread.quit()
            except Exception:
                pass
            if ready:
                return
            self.lbl_stage.setText('This tool is not installed yet...')
            prep = ensure_local_tool_ready(self.tool_key, parent=self)
            if prep.get('ok'):
                self.lbl_stage.setText('Tool ready on this PC')
                invalidate_install_status_cache(self.tool_key)
                _notify_tools_list_refresh()
            else:
                self.lbl_stage.setText(prep.get('message') or 'Install declined or failed.')

        worker.finished.connect(_done)
        thread.finished.connect(thread.deleteLater)
        thread.start()

    def _on_job_selected(self, current, _previous):
        job = current.data(Qt.ItemDataRole.UserRole) if current else None
        self._selected_job = job if isinstance(job, dict) else None
        self.lst_examples.clear()
        self.cmb_format.clear()
        if not self._selected_job:
            self.lbl_job_title.setText('Select a capability')
            self.lbl_job_blurb.setText('')
            return
        self.lbl_job_title.setText(str(self._selected_job.get('title') or ''))
        self.lbl_job_blurb.setText(str(self._selected_job.get('blurb') or ''))
        for ex in list(self._selected_job.get('examples') or []):
            self.lst_examples.addItem(str(ex))
        outputs = list(self._selected_job.get('outputs') or ['txt'])
        for fmt in outputs:
            self.cmb_format.addItem(str(fmt))
        placeholder = str(self._selected_job.get('placeholder') or '')
        if placeholder and not self.txt_instruction.toPlainText().strip():
            self.txt_instruction.setPlaceholderText(placeholder)

    def _on_example_clicked(self, item):
        if item is None:
            return
        self.txt_instruction.setPlainText(item.text())

    def _add_files(self):
        job = self._selected_job or {}
        filt = str(job.get('file_filter') or 'All files (*)')
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            str(job.get('file_label') or 'Select files'),
            '',
            filt,
        )
        for path in paths:
            if path and path not in self._pending_files:
                self._pending_files.append(path)
        self._refresh_files_label()

    def _clear_files(self):
        self._pending_files = []
        self._refresh_files_label()

    def _refresh_files_label(self):
        if not self._pending_files:
            self.lbl_files.setText('No files selected')
            return
        names = [os.path.basename(p) for p in self._pending_files[:4]]
        more = '' if len(self._pending_files) <= 4 else ' (+%s)' % (len(self._pending_files) - 4)
        self.lbl_files.setText('%s file(s): %s%s' % (len(self._pending_files), ', '.join(names), more))

    def _run_selected(self):
        if self._busy:
            return
        job = self._selected_job
        if not job:
            QMessageBox.information(self, self.label, 'Select a capability first.')
            return
        jid = str(job.get('id') or '').strip()
        if not jid:
            return
        instruction = self.txt_instruction.toPlainText().strip()
        if job.get('needs_files') and not self._pending_files:
            QMessageBox.information(
                self,
                self.label,
                str(job.get('file_label') or 'Add at least one file first.'),
            )
            return
        needs_words = jid in ('translate', 'pictures', 'databases')
        if jid == 'voiceover' and not instruction and not self._pending_files:
            needs_words = True
        if needs_words and not instruction:
            QMessageBox.information(
                self,
                self.label,
                str(job.get('placeholder') or 'Describe what you want first.'),
            )
            return

        from Support import ConductorPower as cpower

        self.lbl_stage.setText('Checking required apps...')
        prep = cpower.ensure_job_tools_ready(jid, parent=self)
        if not prep.get('ok'):
            QMessageBox.warning(
                self,
                self.label,
                str(prep.get('message') or 'Required apps are not installed yet.'),
            )
            return

        fmt = self.cmb_format.currentText().strip() or ''
        self._busy = True
        self.btn_run.setEnabled(False)
        self.bar.show()
        self.bar.setValue(0)
        self.lbl_stage.setText('Working on this machine...')
        files = list(self._pending_files)
        instr = instruction

        def work():
            def prog(pct, msg=''):
                QTimer.singleShot(0, lambda: self._set_progress(int(pct or 0), str(msg or '')))

            result = cpower.run_hive_job_local(
                jid,
                files,
                instr,
                export_format=fmt,
                progress_fn=prog,
            )
            self.job_finished.emit(result if isinstance(result, dict) else {'ok': False, 'message': 'No result'})

        threading.Thread(target=work, name='local_tp_tool', daemon=True).start()

    def _set_progress(self, pct, msg):
        self.bar.setValue(max(0, min(100, int(pct))))
        line = 'Progress: %s%%' % int(pct)
        if msg:
            line += ' - %s' % msg
        self.lbl_stage.setText(line)

    def _on_job_finished(self, result):
        self._busy = False
        self.btn_run.setEnabled(True)
        self.bar.hide()
        produced = list((result or {}).get('produced') or [])
        ok = bool((result or {}).get('ok'))
        try:
            from Support import ConductorPower as cpower
            body = cpower.format_hive_result(result or {})
        except Exception:
            body = str((result or {}).get('message') or '')
        self.lbl_stage.setText('Completed' if ok else 'Could not finish')
        if ok:
            QMessageBox.information(self, self.label, body or 'Finished.')
            show_output_disposition(produced, parent=self)
        else:
            QMessageBox.warning(self, self.label, body or 'Could not finish this job.')


def _notify_tools_list_refresh():
    cb = getattr(init, '_refresh_third_party_tools_list', None)
    if callable(cb):
        # Defer so we never block the click that opened a tool
        QTimer.singleShot(0, cb)


def launch_local_tool(tool_key, parent=None):
    """
    Entry point from Tools.py double-click.
    Qt windows must be created on the GUI thread — we return immediately and
    open the workspace on the next event-loop tick so Tools does not freeze.
    """
    key = str(tool_key or '').strip()
    if not key:
        return

    def _open():
        dlg = LocalToolWorkspaceDialog(key, parent=parent)
        try:
            from Support.Misc import focus_for_user_open
            focus_for_user_open(dlg)
        except Exception:
            pass
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        bucket = getattr(init, '_local_tp_tool_dialogs', None)
        if bucket is None:
            bucket = []
            init._local_tp_tool_dialogs = bucket
        bucket.append(dlg)

        def _cleanup():
            try:
                if dlg in bucket:
                    bucket.remove(dlg)
            except Exception:
                pass

        dlg.finished.connect(lambda *_: _cleanup())

    # Yield to the event loop so the Tools click handler finishes first
    QTimer.singleShot(0, _open)
