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

# Curated first wave: consumer-useful tools with clear Hive catalog jobs.
# key = primary TOOL_SPECS name used for install/detect.
LOCAL_TOOL_ENTRIES = (
    {
        'key': 'ffmpeg',
        'blurb': 'Convert, compress, and extract audio from video',
        'hue': 200,
    },
    {
        'key': 'blender',
        'blurb': 'Render 3D scenes and stills in the background',
        'hue': 28,
    },
    {
        'key': 'whisper-cli',
        'blurb': 'Transcribe speech into text or subtitles',
        'hue': 265,
    },
    {
        'key': 'piper',
        'blurb': 'Turn written words into spoken voiceovers',
        'hue': 145,
    },
    {
        'key': 'tesseract',
        'blurb': 'Make scanned pages searchable with OCR',
        'hue': 340,
    },
    {
        'key': 'soffice',
        'blurb': 'Convert documents and ebooks headlessly',
        'hue': 18,
    },
    {
        'key': 'realesrgan-ncnn-vulkan',
        'blurb': 'Enlarge and restore photos',
        'hue': 310,
    },
    {
        'key': 'darktable-cli',
        'blurb': 'Develop camera RAW photos in batch',
        'hue': 55,
    },
    {
        'key': 'demucs',
        'blurb': 'Split songs into vocals and instrument stems',
        'hue': 175,
    },
)

_CREDIT_DIR_BY_LABEL = {
    'Blender': 'blender',
    'LibreOffice': 'libreoffice',
    'darktable': 'darktable',
    'RawTherapee': 'rawtherapee',
    'Meshroom': 'meshroom',
    'COLMAP': 'colmap',
    'OpenDroneMap': 'opendronemap',
    'Natron': 'natron',
    'synfig': 'synfig',
    'Krita': 'krita',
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


def local_tool_entries():
    """Resolved catalog rows for the Tools panel (label, license, installed)."""
    from Support.HiveToolPrep import tool_is_installed

    rows = []
    for entry in LOCAL_TOOL_ENTRIES:
        key = entry['key']
        spec = _spec_for_key(key)
        if not spec:
            continue
        label = str(spec.get('label') or key)
        installed = False
        for alias in _alias_keys_for_tool(key):
            if tool_is_installed(alias, _spec_for_key(alias) or spec):
                installed = True
                break
        rows.append({
            'key': key,
            'label': label,
            'blurb': entry.get('blurb') or '',
            'license': str(spec.get('license') or ''),
            'hue': int(entry.get('hue') or 200),
            'installed': installed,
            'credits': credits_text_for_tool(key),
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


def credits_text_for_tool(tool_key):
    spec = _spec_for_key(tool_key)
    label = str(spec.get('label') or tool_key)
    license_name = str(spec.get('license') or '')
    github = str(spec.get('github') or '')
    lines = [
        '%s is a third-party open-source project.' % label,
        'Neuron does not ship or sell this tool.',
    ]
    if license_name:
        lines.append('License: %s' % license_name)
    if github:
        lines.append('Source: github.com/%s' % github)
    elif spec.get('winget_id'):
        lines.append('Install channel: winget (%s)' % spec.get('winget_id'))
    elif spec.get('bundled'):
        lines.append('Already included with Neuron for Hive and local work.')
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
                        lines.append(body[:1200])
                    break
                except Exception:
                    pass
    lines.append('')
    lines.append('Attribution folder: System/THIRD_PARTY_LICENSES/_HIVE_PEER_TOOLS/')
    return '\n'.join(lines)


def make_tool_icon(label, hue=200, size=(120, 80), installed=None):
    """Neuron-made placeholder icon (initials on a tinted tile + ready/not-ready dot)."""
    w, h = int(size[0]), int(size[1])
    pm = QPixmap(w, h)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        grad = QLinearGradient(0, 0, w, h)
        c1 = QColor.fromHsv(int(hue) % 360, 90, 70)
        c2 = QColor.fromHsv((int(hue) + 40) % 360, 110, 45)
        grad.setColorAt(0.0, c1)
        grad.setColorAt(1.0, c2)
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(2, 2, w - 4, h - 4, 10, 10)
        words = [p for p in str(label or '?').replace('-', ' ').split() if p]
        initials = ''.join(p[0] for p in words[:2]).upper() or '?'
        painter.setPen(QColor(245, 245, 245))
        font = QFont('Segoe UI', 18, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, initials)
        if installed is not None:
            # Corner status badge: green = ready, red = needs download
            dot_r = max(6, min(w, h) // 9)
            cx = w - dot_r - 8
            cy = h - dot_r - 8
            ring = QColor(20, 24, 32, 220)
            fill = QColor(46, 204, 113) if installed else QColor(231, 76, 60)
            painter.setBrush(QBrush(ring))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(cx - dot_r - 2, cy - dot_r - 2, (dot_r + 2) * 2, (dot_r + 2) * 2)
            painter.setBrush(QBrush(fill))
            painter.drawEllipse(cx - dot_r, cy - dot_r, dot_r * 2, dot_r * 2)
    finally:
        painter.end()
    return QIcon(pm)


def populate_third_party_list(lst, kind_role, key_role, kind_value):
    """
    Fill a dedicated third-party QListWidget.
    Visible text is Label - blurb only; license/status live in tooltip + icon dot.
    """
    if lst is None:
        return
    lst.setSortingEnabled(False)
    try:
        lst.setUniformItemSizes(False)
    except Exception:
        pass
    lst.clear()
    for row in local_tool_entries():
        label = row.get('label') or row.get('key')
        blurb = row.get('blurb') or 'Open-source tool for local work'
        text = '%s - %s' % (label, blurb)
        installed = bool(row.get('installed'))
        license_name = row.get('license') or ''
        status = 'Ready on this PC' if installed else 'Not downloaded yet'
        tip_bits = [status]
        if license_name:
            tip_bits.append('License: %s' % license_name)
        credits = (row.get('credits') or '').strip()
        tooltip = '\n'.join(tip_bits)
        if credits:
            tooltip = tooltip + '\n\n' + credits
        item = QListWidgetItem(text)
        item.setData(kind_role, kind_value)
        item.setData(key_role, row.get('key'))
        item.setToolTip(tooltip)
        try:
            item.setIcon(make_tool_icon(label, row.get('hue') or 200, installed=installed))
        except Exception:
            pass
        lst.addItem(item)


def refresh_third_party_list(lst, kind_role, key_role, kind_value):
    """Rebuild third-party tiles so ready dots update after install."""
    populate_third_party_list(lst, kind_role, key_role, kind_value)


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
    decline_button = QPushButton('Not now')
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
    btn_neuronize = QPushButton('Neuronize')
    btn_done = QPushButton('Done')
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
        self._jobs = jobs_for_tool(self.tool_key)
        self._pending_files = []
        self._selected_job = None
        self._busy = False

        self.setWindowTitle('%s - local tool' % self.label)
        self.setMinimumSize(920, 640)
        self.setModal(False)
        try:
            from Support.GlobalStyle import get_main_dialog_style
            self.setStyleSheet(get_main_dialog_style())
        except Exception:
            pass

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        icon_lbl = QLabel()
        icon_lbl.setPixmap(make_tool_icon(self.label, self._hue_for_key()).pixmap(QSize(72, 48)))
        header.addWidget(icon_lbl)
        head_text = QVBoxLayout()
        title = QLabel(self.label)
        title.setFont(QFont('Segoe UI', 16, QFont.Weight.Bold))
        head_text.addWidget(title)
        blurb = ''
        for row in LOCAL_TOOL_ENTRIES:
            if row['key'] == self.tool_key:
                blurb = row.get('blurb') or ''
                break
        sub = QLabel(blurb or 'Run Hive capabilities for this tool on your own machine.')
        sub.setWordWrap(True)
        head_text.addWidget(sub)
        header.addLayout(head_text, 1)
        root.addLayout(header)

        credits = QLabel(credits_text_for_tool(self.tool_key))
        credits.setWordWrap(True)
        credits.setStyleSheet(
            'background: rgba(0,0,0,40); padding: 8px; border-radius: 6px; color: #c5c9d3;'
        )
        root.addWidget(credits)

        body = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(QLabel('What you can do'))
        self.lst_jobs = QListWidget()
        self.lst_jobs.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        for job in self._jobs:
            item = QListWidgetItem(str(job.get('title') or job.get('id') or ''))
            item.setData(Qt.ItemDataRole.UserRole, job)
            self.lst_jobs.addItem(item)
        if not self._jobs:
            empty = QListWidgetItem('(No catalog jobs wired to this tool yet)')
            empty.setFlags(Qt.ItemFlag.NoItemFlags)
            self.lst_jobs.addItem(empty)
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
        btn_add = QPushButton('Add files...')
        btn_add.clicked.connect(self._add_files)
        btn_clear = QPushButton('Clear')
        btn_clear.clicked.connect(self._clear_files)
        file_row.addWidget(btn_add)
        file_row.addWidget(btn_clear)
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

        self.lbl_stage = QLabel('')
        self.lbl_stage.setStyleSheet('color: #9aa3b5;')
        right.addWidget(self.lbl_stage)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.hide()
        right.addWidget(self.bar)

        run_row = QHBoxLayout()
        self.btn_run = QPushButton('Run on this PC')
        self.btn_run.clicked.connect(self._run_selected)
        btn_close = QPushButton('Close')
        btn_close.clicked.connect(self.reject)
        run_row.addWidget(self.btn_run)
        run_row.addWidget(btn_close)
        right.addLayout(run_row)

        body.addLayout(right, 2)
        root.addLayout(body, 1)

        self.job_finished.connect(self._on_job_finished)
        if self.lst_jobs.count() and self._jobs:
            self.lst_jobs.setCurrentRow(0)

    def _hue_for_key(self):
        for row in LOCAL_TOOL_ENTRIES:
            if row['key'] == self.tool_key:
                return int(row.get('hue') or 200)
        return 200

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

        self.lbl_stage.setText('Checking required apps…')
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
        self.lbl_stage.setText('Working on this machine…')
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
        try:
            cb()
        except Exception:
            pass


def launch_local_tool(tool_key, parent=None):
    """Entry point from Tools.py double-click."""
    key = str(tool_key or '').strip()
    if not key:
        return
    if not tool_is_ready(key):
        prep = ensure_local_tool_ready(key, parent=parent)
        if not prep.get('ok'):
            QMessageBox.information(
                parent,
                _label_for_key(key),
                prep.get('message') or 'Install was declined or failed.',
            )
            return
        _notify_tools_list_refresh()
    else:
        # Keep dots honest if something was installed outside this session
        _notify_tools_list_refresh()
    dlg = LocalToolWorkspaceDialog(key, parent=parent)
    try:
        from Support.Misc import focus_for_user_open
        focus_for_user_open(dlg)
    except Exception:
        pass
    dlg.show()
    dlg.raise_()
    dlg.activateWindow()
    # Keep a reference so GC does not close a non-modal dialog early.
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
