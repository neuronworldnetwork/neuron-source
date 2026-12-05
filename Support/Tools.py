import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget, QListView, QListWidgetItem

import Support.Header as init
from Support.BaseDialog import BaseDialog
from Support.GlobalStyle import main_dialog_style
from Support.Header import neuron_viewer_dialog, newspapers_dialog
from Support.Initializations import setShadowEffect
from Support.ContextMenu import ctx_new_postIt_triggered

TOOL_CALCULATOR = 0
TOOL_DICTIONARY = 1
TOOL_EDITOR = 2
TOOL_NEURON_BROWSER = 3
TOOL_NEURON_VIEWER = 4
TOOL_NEWS_FEED = 5
TOOL_POST_IT = 6
TOOL_RADIO = 7
TOOL_TRANSLATOR = 8
TOOL_TV = 9
TOOL_CALENDAR = 10
TOOL_VOTING = 11
TOOL_NEURON_EYES = 12

_TOOL_KIND_NEURON = 'neuron'
_TOOL_KIND_SECTION = 'section'
_TOOL_KIND_THIRD_PARTY = 'third_party'

# English title prefixes (Tools.ui item text before " - "). Order matches TOOL_* indices.
_TOOL_LABEL_PREFIXES = (
    (TOOL_CALCULATOR, "Calculator"),
    (TOOL_DICTIONARY, "Dictionary"),
    (TOOL_EDITOR, "Editor"),
    (TOOL_NEURON_BROWSER, "Browser"),
    (TOOL_NEURON_VIEWER, "Viewer"),
    (TOOL_NEWS_FEED, "News"),
    (TOOL_POST_IT, "Post-it"),
    (TOOL_RADIO, "Radio"),
    (TOOL_TRANSLATOR, "Translator"),
    (TOOL_TV, "TV"),
    (TOOL_CALENDAR, "Calendar"),
    (TOOL_VOTING, "Voting"),
    (TOOL_NEURON_EYES, "NEURON EYES"),
)

# Full English labels from Tools.ui — used to resolve translated item text via catalog.
_TOOL_EN_LABELS = (
    (TOOL_CALCULATOR, "Calculator - Do your calculations here"),
    (TOOL_DICTIONARY, "Dictionary - Check out meanings and hear word pronounciations"),
    (TOOL_EDITOR, "Editor - Create simple text documents"),
    (TOOL_NEURON_BROWSER, "Browser - Browse the WEB in a secure and untraced way"),
    (TOOL_NEURON_VIEWER, "Viewer - Open PDF, Excel, Audio, Video and Image files"),
    (TOOL_NEWS_FEED, "News - Read online newspapers and magazines from all over the world"),
    (TOOL_POST_IT, "Post-it - Leave reminders in rooms for yourself or others"),
    (TOOL_RADIO, "Radio - Listen to online radio stations from around the world"),
    (TOOL_TRANSLATOR, "Translator - Translate singol words or entire texts"),
    (TOOL_TV, "TV - Thousands of free streaming TV channels from around the world"),
    (TOOL_CALENDAR, "Calendar - Manage appointments, alarm clock or just remember things"),
    (TOOL_VOTING, "Voting - Create and participate in decentralized democratic votes"),
    (TOOL_NEURON_EYES, "NEURON EYES - Hand gestures and facial expressions apps can subscribe to"),
)

_TOOL_ID_ROLE = Qt.ItemDataRole.UserRole
_TOOL_KIND_ROLE = Qt.ItemDataRole.UserRole + 1
_TOOL_TP_KEY_ROLE = Qt.ItemDataRole.UserRole + 2


def _title_token(text):
    """First segment of a tool label before ' - ' or ':'."""
    raw = (text or "").strip()
    if not raw:
        return ""
    for sep in (" - ", ":"):
        if sep in raw:
            return raw.split(sep, 1)[0].strip()
    return raw


def _tool_index_from_text(text):
    text = (text or "").strip()
    if not text:
        return None
    for idx, prefix in _TOOL_LABEL_PREFIXES:
        if text.startswith(prefix):
            return idx
    try:
        from Support.Languages import languages_enabled, resolve_text
        if languages_enabled():
            for idx, en_label in _TOOL_EN_LABELS:
                translated = (resolve_text(en_label, form="Tools") or "").strip()
                if not translated:
                    continue
                if text == translated or text.startswith(_title_token(translated)):
                    return idx
    except Exception:
        pass
    return None


def _tool_index_from_item(item):
    if item is None:
        return None
    data = item.data(_TOOL_ID_ROLE)
    if data is not None:
        try:
            return int(data)
        except (TypeError, ValueError):
            pass
    return _tool_index_from_text(item.text())


def _stamp_tool_item_ids(lst):
    """Bind each list row to TOOL_* via UserRole (survives sort/translation)."""
    if lst is None:
        return
    lst.setSortingEnabled(False)
    for i in range(lst.count()):
        item = lst.item(i)
        if item is None:
            continue
        if item.data(_TOOL_KIND_ROLE) in (_TOOL_KIND_SECTION, _TOOL_KIND_THIRD_PARTY):
            continue
        idx = _tool_index_from_text(item.text())
        if idx is None:
            # XML insertion order matches TOOL_* when sorting is off
            idx = i
        item.setData(_TOOL_ID_ROLE, idx)
        item.setData(_TOOL_KIND_ROLE, _TOOL_KIND_NEURON)


def _make_section_item(text):
    item = QListWidgetItem(text)
    item.setData(_TOOL_KIND_ROLE, _TOOL_KIND_SECTION)
    item.setFlags(Qt.ItemFlag.ItemIsEnabled)
    font = QFont(item.font())
    font.setBold(True)
    font.setPointSize(max(10, font.pointSize()))
    item.setFont(font)
    return item


def _populate_third_party_tools(lst):
    """Append THIRD PARTY TOOLS section from the local curated catalog."""
    if lst is None:
        return
    try:
        from Support.LocalThirdPartyTools import local_tool_entries, make_tool_icon
    except Exception as exc:
        print('Local third-party tools unavailable: %s' % exc)
        return

    # Avoid duplicating if init_tools_ui runs more than once
    for i in range(lst.count()):
        it = lst.item(i)
        if it and it.data(_TOOL_KIND_ROLE) == _TOOL_KIND_THIRD_PARTY:
            return

    neuron_header = False
    for i in range(lst.count()):
        it = lst.item(i)
        if it and it.data(_TOOL_KIND_ROLE) == _TOOL_KIND_SECTION and 'NEURON TOOLS' in (it.text() or ''):
            neuron_header = True
            break
    if not neuron_header:
        lst.insertItem(0, _make_section_item('NEURON TOOLS'))

    lst.addItem(_make_section_item('THIRD PARTY TOOLS'))
    for row in local_tool_entries():
        status = 'installed' if row.get('installed') else 'not installed'
        license_name = row.get('license') or ''
        text = '%s - %s (%s%s)' % (
            row.get('label') or row.get('key'),
            row.get('blurb') or 'Open-source tool for local work',
            status,
            (', %s' % license_name) if license_name else '',
        )
        item = QListWidgetItem(text)
        item.setData(_TOOL_KIND_ROLE, _TOOL_KIND_THIRD_PARTY)
        item.setData(_TOOL_TP_KEY_ROLE, row.get('key'))
        item.setToolTip(row.get('credits') or text)
        try:
            item.setIcon(make_tool_icon(row.get('label') or row.get('key'), row.get('hue') or 200))
        except Exception:
            pass
        lst.addItem(item)


def _focus_launched_tool(idx):
    """Bring the tool window the user just opened to the foreground."""
    from Support.Misc import focus_for_user_open, allow_browser_foreground

    widget = None
    if idx == TOOL_NEURON_BROWSER:
        allow_browser_foreground()
        try:
            from Support.Misc import raise_neuron_browser_window
            raise_neuron_browser_window()
            QTimer.singleShot(300, raise_neuron_browser_window)
            QTimer.singleShot(800, raise_neuron_browser_window)
        except Exception:
            pass
        return
    if idx == TOOL_CALCULATOR:
        calc = getattr(init, 'calculator', None)
        widget = getattr(calc, 'calculator', None) or calc
    elif idx == TOOL_DICTIONARY:
        widget = getattr(init, 'dictionary', None) or getattr(init, 'dictionary_dialog', None)
    elif idx == TOOL_EDITOR:
        widget = getattr(init, 'NeuronEdit', None)
    elif idx == TOOL_NEURON_VIEWER:
        widget = getattr(init, 'neuron_viewer', None) or getattr(init, 'neuron_viewer_dialog', None)
    elif idx == TOOL_NEWS_FEED:
        widget = getattr(init, 'news_feed', None) or getattr(init, 'newspapers_dialog', None)
    elif idx == TOOL_POST_IT:
        posts = getattr(init, 'postIt_list', None) or []
        widget = posts[-1] if posts else None
        if widget is not None:
            widget = getattr(widget, 'postIt', None) or widget
    elif idx == TOOL_RADIO:
        widget = getattr(init, 'radio', None) or getattr(init, 'radio_dialog', None)
    elif idx == TOOL_TRANSLATOR:
        widget = getattr(init, 'neuron_translator_dialog', None)
    elif idx == TOOL_TV:
        widget = getattr(init, 'tv_player_dialog', None)
    elif idx == TOOL_CALENDAR:
        widget = getattr(init, 'calendar_dialog', None)
    elif idx == TOOL_VOTING:
        widget = getattr(init, 'voting_dialog', None)
    elif idx == TOOL_NEURON_EYES:
        widget = getattr(init, 'neuron_eyes_dialog', None)

    if widget is not None:
        focus_for_user_open(widget)


class Tools(BaseDialog):
    """
    ToolsDialog class that serves as a wrapper for the Tools dialog.
    This class follows the pattern expected by the Menu.py file and is based on Profile.py template.
    """
    def __init__(self, parent=None):
        super().__init__(
            parent=parent,
            ui_file=None,
            taskbar_icon="Tools.webp",
            window_title="Tools",
            min_width=1040,
            min_height=850,
            dialog_var_name="tools_dialog",
        )

        # Store a reference in the initialization module for backward compatibility
        self.btnToolsIcons = None
        self.btnToolsDetails = None
        self.lstTools = None
        init.tools_dialog = self

        # Set window properties
        self.tab = None
        
        # Store reference to parent for tool functions
        self.parent_ref = parent
        
        # Animation properties
        self.animation = None
        self.exit_animation = None
        self.opacity_animation = None
        self.exit_animation_group = None
        self._is_closing = False  # Flag to prevent re-triggering close animation

        # Load the UI file into the content_area
        ui_path = os.path.join(init.PATH_UI, "Tools.ui")
        self.load_ui(ui_path)

        # Store in globals for close_all_dialogs function
        globals()['tools_dialog'] = self

        print("Tools UI created successfully")

    def on_ui_loaded(self):
        """
        Called by BaseDialog after UI is loaded.
        Initialize the tools specific functionality here.
        """
        # Find and store references to important widgets from the loaded UI
        self.find_and_store_widgets()

        # Initialize the tools UI
        self.init_tools_ui()

    def find_and_store_widgets(self):
        """
        Find and store references to important widgets from the loaded UI.
        """
        try:
            if not hasattr(self, 'tab') or not self.tab:
                print("Warning: No tab widget found when trying to find and store widgets")
                return

            # Store references to widgets that tools functionality will need
            widgets_to_find = ['btnToolsIcons', 'btnToolsDetails', 'lstTools']

            widgets_found = 0
            for widget_name in widgets_to_find:
                widget = self.tab.findChild(QWidget, widget_name)
                if widget:
                    setattr(self, widget_name, widget)
                    widgets_found += 1
                else:
                    print(f"Warning: Widget '{widget_name}' not found in UI")


            for child in self.content_area.findChildren(QWidget):
                child.setStyleSheet(main_dialog_style)

        except Exception as e:
            print(f"Error finding and storing widgets: {e}")

    def init_tools_ui(self):
        """
        Initialize the tools UI after it's loaded.
        """
        try:
            # Setup tools-specific functionality
            if hasattr(self, 'lstTools') and self.lstTools:
                # Keep Tools.ui insertion order (= TOOL_* indices). Alphabetical
                # sort + translated labels made row() open the wrong tool.
                self.lstTools.setSortingEnabled(False)
                try:
                    self.lstTools.setUniformItemSizes(False)
                except Exception:
                    pass
                _stamp_tool_item_ids(self.lstTools)
                _populate_third_party_tools(self.lstTools)
                self.lstTools.setViewMode(QListView.ViewMode.IconMode)
                # Connect double-click event
                try:
                    self.lstTools.itemDoubleClicked.disconnect(self.handle_tool_double_click)
                except Exception:
                    pass
                self.lstTools.itemDoubleClicked.connect(self.handle_tool_double_click)

            # Connect button events
            if hasattr(self, 'btnToolsIcons') and self.btnToolsIcons:
                self.btnToolsIcons.clicked.connect(self.handle_show_tools_icons)
                
            if hasattr(self, 'btnToolsDetails') and self.btnToolsDetails:
                self.btnToolsDetails.clicked.connect(self.handle_show_tools_details)

        except Exception as e:
            print(f"Error initializing tools UI: {e}")

    def _close_tools_for_launch(self):
        """Close Tools so its teardown cannot steal focus from the launched tool."""
        self._is_closing = True
        try:
            from Support.BaseDialog import clear_function_window_reclaim_suppress
            clear_function_window_reclaim_suppress()
        except Exception:
            pass
        try:
            init.taskbar.remove_user_icon("Tools.webp")
        except Exception:
            pass
        if init.tools_dialog == self:
            init.tools_dialog = None
        self.hide()
        self.close()

    def handle_tool_double_click(self, item):
        """
        Handle double-click on a tool item to start the tool.
        """
        try:
            kind = item.data(_TOOL_KIND_ROLE) if item is not None else None
            if kind == _TOOL_KIND_SECTION:
                return

            if kind == _TOOL_KIND_THIRD_PARTY:
                tool_key = item.data(_TOOL_TP_KEY_ROLE)
                if not tool_key:
                    return
                self._close_tools_for_launch()
                from Support.LocalThirdPartyTools import launch_local_tool
                launch_local_tool(str(tool_key), parent=None)
                return

            idx = _tool_index_from_item(item)
            if idx is None:
                return

            self._close_tools_for_launch()
            start_tool_by_index(None, idx)
            QTimer.singleShot(0, lambda i=idx: _focus_launched_tool(i))
            QTimer.singleShot(150, lambda i=idx: _focus_launched_tool(i))

        except Exception as e:
            print(f"Error starting tool: {e}")

    def handle_show_tools_icons(self):
        """
        Handle showing tools in icon mode.
        """
        try:
            if hasattr(self, 'btnToolsDetails') and self.btnToolsDetails:
                self.btnToolsDetails.setChecked(False)
            if hasattr(self, 'lstTools') and self.lstTools:
                self.lstTools.setViewMode(QListView.ViewMode.IconMode)
        except Exception as e:
            print(f"Error switching to icon mode: {e}")

    def handle_show_tools_details(self):
        """
        Handle showing tools in details mode.
        """
        try:
            if hasattr(self, 'btnToolsIcons') and self.btnToolsIcons:
                self.btnToolsIcons.setChecked(False)
            if hasattr(self, 'lstTools') and self.lstTools:
                self.lstTools.setViewMode(QListView.ViewMode.ListMode)
        except Exception as e:
            print(f"Error switching to details mode: {e}")

    def close_dialog(self):
        """
        Close the dialog and clean up resources.
        """
        try:
            init.taskbar.remove_user_icon("Tools.webp")
        except:
            pass  # Ignore errors if taskbar is not available

        # Clear the dialog reference before closing
        if init.tools_dialog == self:
            init.tools_dialog = None

        self.close()

    def closeEvent(self, event):
        """
        Handle the close event with animation.
        """
        if not self._is_closing:
            self._is_closing = True
            self.animate_slide_out()
            event.ignore()  # Prevent immediate close
        else:
            # Ensure proper cleanup when closing
            if init.tools_dialog == self:
                init.taskbar.remove_user_icon("Tools.webp")
                init.tools_dialog = None
            event.accept()  # Allow close after animation

    def animate_slide_out(self, duration=400):
        """Pos-only slide out (no windowOpacity)."""
        super().animate_slide_out(duration)

    def finish_close(self):
        """
        Complete the close operation after animation finishes.
        """
        # Clear the dialog reference and remove taskbar icon
        init.taskbar.remove_user_icon("Tools.webp")
        init.tools_dialog = None
        self.close()

    def run(self):
        """
        Show the Tools dialog.
        This method is called by the Menu.py open_dialog function.
        """
        # Close any open dialogs first
        from Support.Initializations import close_all_dialogs
        close_all_dialogs()

        self.show_with_animation()


def start_tool(self):
    """Launch the currently selected tool"""
    if not self.main_tab.lstTools.selectedItems():
        return
    
    self.setCursor(Qt.CursorShape.WaitCursor)
    item = self.main_tab.lstTools.selectedItems()[0]
    idx = _tool_index_from_item(item)
    if idx is None:
        self.setCursor(Qt.CursorShape.ArrowCursor)
        return
    start_tool_by_index(self, idx)
    QTimer.singleShot(0, lambda i=idx: _focus_launched_tool(i))
    self.setCursor(Qt.CursorShape.ArrowCursor)


def start_tool_by_index(parent_widget, idx):
    """Launch a tool by its index"""
    # Get the proper parent widget - use None if parent_widget is a mock object
    parent = None if hasattr(parent_widget, '__class__') and 'Mock' in str(parent_widget.__class__) else parent_widget

    # Neuron Browser — show chrome instantly, then load home (WebEngine cold start is slow)
    if idx == TOOL_NEURON_BROWSER:
        try:
            from Support.Misc import open_in_neuron_browser
            from Support.Header import WEB_APACHE_PORT, WEB_APACHE_SCHEME
            host = ''
            if isinstance(init.ME, dict):
                host = (init.ME.get('ip_local') or init.ME.get('ip') or '').strip()
            if not host:
                host = '127.0.0.1'
            home_url = "%s://%s:%s/NeuronWorldNetwork/index.html" % (
                WEB_APACHE_SCHEME, host, WEB_APACHE_PORT)
            # Phase 1: show window with no Chromium
            open_in_neuron_browser('about:blank', '0')
            # Phase 2: after chrome is visible, navigate to home
            QTimer.singleShot(400, lambda u=home_url: open_in_neuron_browser(u, '0'))
        except Exception as exc:
            print(f"NeuronBrowser: Database write failed: {exc}")

    # Calculator
    elif idx == TOOL_CALCULATOR:
        from Support.Calculator import Calculator
        init.calculator = Calculator(parent)
        init.calculator.show_calculator(init.PATH_UI + 'Calculator.ui')
        if parent:
            setShadowEffect(parent, init.calculator)
        init.calculator.calculator.show()

    # Dictionary
    elif idx == TOOL_DICTIONARY:
        from Support.Dictionary import Dictionary
        init.dictionary = Dictionary(parent)
        if parent:
            setShadowEffect(parent, init.dictionary)

    # Editor
    elif idx == TOOL_EDITOR:
        from Support.NeuronEditor import NeuronEditor
        init.NeuronEdit = NeuronEditor()
        init.NeuronEdit.reset()

    # Neuron Viewer
    elif idx == TOOL_NEURON_VIEWER:
        from Support.NeuronViewer import NeuronViewer
        init.neuron_viewer = NeuronViewer(parent)
        if parent:
            setShadowEffect(parent, neuron_viewer_dialog)

    # News Feed
    elif idx == TOOL_NEWS_FEED:
        from Support.Newspapers import Newspapers
        init.news_feed = Newspapers(parent)
        if parent:
            setShadowEffect(parent, newspapers_dialog)

    # Post-it
    elif idx == TOOL_POST_IT:
        ctx_new_postIt_triggered(parent)

    # Radio
    elif idx == TOOL_RADIO:
        from Support.Radio import Radio
        init.radio = Radio(parent)
        if parent:
            setShadowEffect(parent, init.radio)

    # Translator (ADMIN-only tool; not shipped to end users)
    elif idx == TOOL_TRANSLATOR:
        import importlib
        admin_py = os.path.join(getattr(init, 'MAIN_PATH', ''), 'ADMIN', 'NeuronTranslator.py')
        if not os.path.isfile(admin_py):
            return
        NeuronTranslator = importlib.import_module('ADMIN.NeuronTranslator').NeuronTranslator
        init.neuron_translator_dialog = NeuronTranslator(parent)
        if parent:
            setShadowEffect(parent, init.neuron_translator_dialog)

    # TV
    elif idx == TOOL_TV:
        from Support.TV import TVPlayer
        init.tv_player_dialog = TVPlayer(parent)
        if parent:
            setShadowEffect(parent, init.tv_player_dialog)

    # CALENDAR
    elif idx == TOOL_CALENDAR:
        from Support.Calendar import Calendar
        if init.calendar_dialog:
            init.calendar_dialog.close_dialog()
        init.calendar_dialog = Calendar(parent)
        init.calendar_dialog.run()
        if parent:
            setShadowEffect(parent, init.calendar_dialog)

    # VOTING
    elif idx == TOOL_VOTING:
        from Support.VotingDialog import VotingDialog
        if getattr(init, 'voting_dialog', None):
            try:
                init.voting_dialog.close()
            except Exception:
                pass
        init.voting_dialog = VotingDialog(parent)
        init.voting_dialog.show_with_animation()
        if parent:
            setShadowEffect(parent, init.voting_dialog)

    # NEURON EYES
    elif idx == TOOL_NEURON_EYES:
        from Support.NeuronEyes import open_neuron_eyes
        init.neuron_eyes_dialog = open_neuron_eyes(parent)
        if parent and getattr(init, 'neuron_eyes_dialog', None):
            setShadowEffect(parent, init.neuron_eyes_dialog)


# Tools icons
def show_tools_icons(self):
    self.main_tab.btnToolsDetails.setChecked(False)
    self.main_tab.lstTools.setViewMode(QListView.ViewMode.IconMode)


# Tools details
def show_tools_details(self):
    self.main_tab.btnToolsIcons.setChecked(False)
    self.main_tab.lstTools.setViewMode(QListView.ViewMode.ListMode)


# Helper function for backward compatibility
def get_tools_instance():
    """
    Get a Tools instance.
    This function is used for backward compatibility.
    
    Returns:
        Tools: A Tools instance
    """
    if not hasattr(get_tools_instance, 'instance') or get_tools_instance.instance is None:
        get_tools_instance.instance = Tools()
    return get_tools_instance.instance
