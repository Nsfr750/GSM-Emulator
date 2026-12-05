"""
PySide6 GUI for the GSM / LTE Smart Card Emulator.

Runs the emulators as subprocesses of main.py via QProcess and streams
their output into a log pane. Serial ports are enumerated with pyserial;
configurations can be saved/loaded in the emulator.ini format understood
by main.py --config.

Usage:
    python gui.py

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import configparser
import os
import sys
from typing import Optional

from PySide6.QtCore import QProcess
from PySide6.QtGui import QIcon, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from lang.language_manager import DEFAULT_LANGUAGE, LanguageManager
from version import __version__

_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
_MAIN_PY = os.path.join(_PROJECT_DIR, "main.py")
_ICON_PNG = os.path.join(_PROJECT_DIR, "assets", "SIM.png")

# When compiled with Nuitka the GUI runs the CLI executable instead of
# spawning "python main.py"; the binary sits next to the GUI in dist/.
_IS_FROZEN = getattr(sys, "frozen", False) or "__compiled__" in dir()
_CLI_EXE = os.path.join(
    os.path.dirname(sys.executable) if _IS_FROZEN else _PROJECT_DIR,
    "GSM-EMULATOR_CLI" + (".exe" if sys.platform == "win32" else ""),
)

DEFAULT_BAUDRATES = ["9600", "19200", "38400", "57600", "115200"]
DEFAULT_ICCID = "8912345678901234567"
_CLOSE_STYLE = "background-color: red; color: white; font-weight: bold;"


def list_serial_ports() -> list:
    """Return the available serial port device names (empty on failure)."""
    try:
        from serial.tools import list_ports

        return sorted(p.device for p in list_ports.comports())
    except Exception:
        return []


class EmulatorGUI(QMainWindow):
    """Main window of the emulator GUI."""

    def __init__(self) -> None:
        """Build the window and all widgets."""
        super().__init__()
        self.lang = LanguageManager(DEFAULT_LANGUAGE)
        self._proc: Optional[QProcess] = None

        if os.path.exists(_ICON_PNG):
            self.setWindowIcon(QIcon(_ICON_PNG))

        self._build_ui()
        self._apply_menu()
        self.retranslate_ui()
        self._on_type_change()
        self.statusBar().showMessage(self.lang.t("status_ready"))

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        """Create the central widget tree (texts set by retranslate_ui)."""
        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        # Emulator type
        self.type_box = QGroupBox()
        type_row = QHBoxLayout(self.type_box)
        self.gsm_radio = QRadioButton()
        self.lte_radio = QRadioButton()
        self.gsm_radio.setChecked(True)
        self.gsm_radio.toggled.connect(self._on_type_change)
        type_row.addWidget(self.gsm_radio)
        type_row.addWidget(self.lte_radio)
        type_row.addStretch()
        root.addWidget(self.type_box)

        # Credentials (rebuilt per emulator type)
        self.cred_box = QGroupBox()
        self.cred_form = QFormLayout(self.cred_box)
        root.addWidget(self.cred_box)

        self.imsi_edit = QLineEdit("310260123456789")
        self.ki_edit = QLineEdit("00112233445566778899AABBCCDDEEFF")
        self.k_edit = QLineEdit("465B5CE8B199B49FAA5F0A2EE238A6BC")
        self.op_edit = QLineEdit("CDC202D5123E20F62B6D676AC72CB318")
        self.iccid_edit = QLineEdit(DEFAULT_ICCID)
        self._cred_labels: list = []  # (QLabel, translation key)

        # Serial settings
        self.serial_box = QGroupBox()
        serial_grid = QGridLayout(self.serial_box)
        self.port_label = QLabel()
        self.port_combo = QComboBox()
        self.port_combo.setEditable(True)
        self.port_combo.addItems(list_serial_ports() or ["COM1"])
        self.refresh_btn = QPushButton()
        self.refresh_btn.clicked.connect(self._refresh_ports)
        self.baud_label = QLabel()
        self.baud_combo = QComboBox()
        self.baud_combo.setEditable(True)
        self.baud_combo.addItems(DEFAULT_BAUDRATES)
        serial_grid.addWidget(self.port_label, 0, 0)
        serial_grid.addWidget(self.port_combo, 0, 1)
        serial_grid.addWidget(self.refresh_btn, 0, 2)
        serial_grid.addWidget(self.baud_label, 0, 3)
        serial_grid.addWidget(self.baud_combo, 0, 4)
        serial_grid.setColumnStretch(5, 1)
        self.test_check = QCheckBox()
        self.test_check.setChecked(True)
        serial_grid.addWidget(self.test_check, 1, 0, 1, 6)

        self.vpcd_check = QCheckBox()
        self.vpcd_check.toggled.connect(self._on_vpcd_change)
        serial_grid.addWidget(self.vpcd_check, 2, 0, 1, 3)
        self.vpcd_port_label = QLabel()
        self.vpcd_port_edit = QLineEdit("35963")
        self.vpcd_port_edit.setMaximumWidth(80)
        serial_grid.addWidget(self.vpcd_port_label, 2, 3)
        serial_grid.addWidget(self.vpcd_port_edit, 2, 4)
        self._on_vpcd_change(False)
        root.addWidget(self.serial_box)

        # Output
        self.out_box = QGroupBox()
        out_lay = QVBoxLayout(self.out_box)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        out_lay.addWidget(self.output)
        root.addWidget(self.out_box, stretch=1)

        # Buttons
        btn_row = QHBoxLayout()
        self.start_btn = QPushButton()
        self.start_btn.clicked.connect(self.start)
        self.stop_btn = QPushButton()
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop)
        self.clear_btn = QPushButton()
        self.clear_btn.clicked.connect(self.output.clear)
        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.stop_btn)
        btn_row.addWidget(self.clear_btn)
        btn_row.addStretch()
        self.close_btn = QPushButton()
        self.close_btn.setStyleSheet(_CLOSE_STYLE)
        self.close_btn.clicked.connect(self.close)
        btn_row.addWidget(self.close_btn)
        root.addLayout(btn_row)

        self.resize(680, 620)

    def _apply_menu(self) -> None:
        """(Re)build the menu bar — deferred import avoids a cycle."""
        import menu

        menu.build_menu(self)

    def retranslate_ui(self) -> None:
        """Set every user-visible text from the current language."""
        t = self.lang.t
        self.setWindowTitle(f"{t('app_title')} v{__version__}")
        self.type_box.setTitle(t("emulator_type"))
        self.gsm_radio.setText(t("type_gsm"))
        self.lte_radio.setText(t("type_lte"))
        self.cred_box.setTitle(t("credentials"))
        for label, key in self._cred_labels:
            label.setText(t(key))
        self.serial_box.setTitle(t("serial"))
        self.port_label.setText(t("port"))
        self.refresh_btn.setText(t("refresh"))
        self.baud_label.setText(t("baudrate"))
        self.test_check.setText(t("test_mode"))
        self.vpcd_check.setText(t("vpcd_mode"))
        self.vpcd_port_label.setText(t("vpcd_port"))
        self.out_box.setTitle(t("output"))
        self.start_btn.setText(t("start"))
        self.stop_btn.setText(t("stop"))
        self.clear_btn.setText(t("clear_log"))
        self.close_btn.setText(t("close"))

    # -------------------------------------------------------------- helpers
    def _mode(self) -> str:
        """Return 'gsm' or 'lte' from the radio selection."""
        return "gsm" if self.gsm_radio.isChecked() else "lte"

    def _on_type_change(self) -> None:
        """Rebuild credential rows for the selected emulator type."""
        while self.cred_form.rowCount():
            self.cred_form.takeRow(0)
        self._cred_labels.clear()

        rows = [("imsi", self.imsi_edit)]
        if self._mode() == "gsm":
            rows.append(("ki", self.ki_edit))
        else:
            rows += [
                ("k", self.k_edit),
                ("op", self.op_edit),
                ("iccid", self.iccid_edit),
            ]
        for key, edit in rows:
            label = QLabel(self.lang.t(key))
            self._cred_labels.append((label, key))
            self.cred_form.addRow(label, edit)

    def _on_vpcd_change(self, checked: bool) -> None:
        """Enable/disable widgets when PC/SC bridge mode is toggled."""
        for w in (self.port_combo, self.refresh_btn, self.baud_combo):
            w.setEnabled(not checked)
        self.vpcd_port_label.setEnabled(checked)
        self.vpcd_port_edit.setEnabled(checked)
        self.test_check.setEnabled(not checked)

    def _refresh_ports(self) -> None:
        """Re-enumerate serial ports into the combobox."""
        self.port_combo.clear()
        ports = list_serial_ports()
        self.port_combo.addItems(ports or [self.lang.t("no_ports")])

    # ------------------------------------------------------------- process
    def _validate(self) -> Optional[str]:
        """Validate input fields; return an error message or None."""
        t = self.lang.t
        imsi = self.imsi_edit.text()
        if not (imsi.isdigit() and len(imsi) == 15):
            return t("err_imsi")
        if self._mode() == "gsm":
            if not self._is_hex16(self.ki_edit.text()):
                return t("err_hex16", field="Ki")
        else:
            for name, edit in (("K", self.k_edit), ("OP", self.op_edit)):
                if not self._is_hex16(edit.text()):
                    return t("err_hex16", field=name)
            iccid = self.iccid_edit.text()
            if not (iccid.isdigit() and 19 <= len(iccid) <= 20):
                return t("err_iccid")
        return None

    @staticmethod
    def _is_hex16(value: str) -> bool:
        """Check that a string parses to exactly 16 bytes."""
        try:
            return len(bytes.fromhex(value.replace(" ", ""))) == 16
        except ValueError:
            return False

    def _build_args(self) -> list:
        """Assemble the emulator argument list for current settings."""
        mode = self._mode()
        args = [mode, self.imsi_edit.text()]
        if mode == "gsm":
            args.append(self.ki_edit.text())
        else:
            args += [
                self.k_edit.text(),
                self.op_edit.text(),
                "--iccid",
                self.iccid_edit.text(),
            ]
        args += [
            "--port",
            self.port_combo.currentText(),
            "--baudrate",
            self.baud_combo.currentText(),
        ]
        if self.vpcd_check.isChecked():
            args += ["--vpcd", "--vpcd-port", self.vpcd_port_edit.text()]
        elif self.test_check.isChecked():
            args.append("--test")
        return args

    def start(self) -> None:
        """Start the emulator subprocess."""
        error = self._validate()
        if error:
            QMessageBox.warning(self, self.lang.t("err_title"), error)
            return

        self._proc = QProcess(self)
        self._proc.setWorkingDirectory(_PROJECT_DIR)
        self._proc.setProcessChannelMode(QProcess.MergedChannels)
        self._proc.readyReadStandardOutput.connect(self._on_stdout)
        self._proc.finished.connect(self._on_finished)

        args = self._build_args()
        if _IS_FROZEN:
            program, run_args = _CLI_EXE, args
        else:
            program, run_args = sys.executable, ["-u", _MAIN_PY] + args
        self._log(f"> {os.path.basename(program)} " + " ".join(run_args))
        self._proc.start(program, run_args)

        if not self._proc.waitForStarted(3000):
            QMessageBox.warning(
                self,
                self.lang.t("err_title"),
                self.lang.t("err_start", error=self._proc.errorString()),
            )
            self._proc = None
            return

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.statusBar().showMessage(self.lang.t("status_running", mode=self._mode().upper()))

    def stop(self) -> None:
        """Terminate the running emulator subprocess."""
        if self._proc and self._proc.state() != QProcess.NotRunning:
            self._proc.terminate()
            if not self._proc.waitForFinished(3000):
                self._proc.kill()
                self._proc.waitForFinished(1000)

    def _on_stdout(self) -> None:
        """Append subprocess output to the log pane."""
        data = bytes(self._proc.readAllStandardOutput()).decode("utf-8", "replace")
        self._log(data)

    def _on_finished(self, code: int, _status) -> None:
        """Handle emulator process termination."""
        self._proc = None
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        if self.test_check.isChecked() and code == 0:
            self.statusBar().showMessage(self.lang.t("status_test_done"))
        else:
            self.statusBar().showMessage(self.lang.t("status_stopped"))
        self._log(f"\n--- process exited with code {code} ---\n")

    def _log(self, text: str) -> None:
        """Append text to the output pane."""
        self.output.moveCursor(QTextCursor.MoveOperation.End)
        self.output.insertPlainText(text)
        self.output.ensureCursorVisible()

    # -------------------------------------------------------------- config
    def _to_config(self) -> configparser.ConfigParser:
        """Serialize current GUI settings into an INI structure."""
        cfg = configparser.ConfigParser()
        cfg["emulator"] = {
            "type": self._mode(),
            "test": str(self.test_check.isChecked()).lower(),
        }
        creds = {"imsi": self.imsi_edit.text()}
        if self._mode() == "gsm":
            creds["ki"] = self.ki_edit.text()
        else:
            creds.update(
                {
                    "k": self.k_edit.text(),
                    "op": self.op_edit.text(),
                    "iccid": self.iccid_edit.text(),
                }
            )
        cfg["credentials"] = creds
        cfg["serial"] = {
            "port": self.port_combo.currentText(),
            "baudrate": self.baud_combo.currentText(),
        }
        if self.vpcd_check.isChecked():
            cfg["vpcd"] = {
                "enabled": "true",
                "port": self.vpcd_port_edit.text(),
            }
        return cfg

    def save_config(self) -> None:
        """Save current settings to an INI file."""
        path, _ = QFileDialog.getSaveFileName(
            self,
            self.lang.t("menu_save_config"),
            "emulator.ini",
            "INI files (*.ini)",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as fh:
            self._to_config().write(fh)
        self.statusBar().showMessage(self.lang.t("config_saved", path=path))

    def load_config(self) -> None:
        """Load settings from an emulator.ini-style file."""
        path, _ = QFileDialog.getOpenFileName(
            self, self.lang.t("menu_load_config"), "", "INI files (*.ini)"
        )
        if not path:
            return
        cfg = configparser.ConfigParser()
        if not cfg.read(path):
            QMessageBox.warning(
                self,
                self.lang.t("err_title"),
                self.lang.t("config_error", error=path),
            )
            return

        mode = cfg.get("emulator", "type", fallback="gsm").lower()
        (self.lte_radio if mode == "lte" else self.gsm_radio).setChecked(True)
        self.test_check.setChecked(cfg.getboolean("emulator", "test", fallback=True))
        if cfg.has_section("credentials"):
            c = cfg["credentials"]
            self.imsi_edit.setText(c.get("imsi", self.imsi_edit.text()))
            self.ki_edit.setText(c.get("ki", self.ki_edit.text()))
            self.k_edit.setText(c.get("k", self.k_edit.text()))
            self.op_edit.setText(c.get("op", self.op_edit.text()))
            self.iccid_edit.setText(c.get("iccid", self.iccid_edit.text()))
        if cfg.has_section("serial"):
            self.port_combo.setCurrentText(cfg["serial"].get("port", self.port_combo.currentText()))
            self.baud_combo.setCurrentText(
                cfg["serial"].get("baudrate", self.baud_combo.currentText())
            )
        if cfg.has_section("vpcd"):
            self.vpcd_check.setChecked(cfg.getboolean("vpcd", "enabled", fallback=False))
            self.vpcd_port_edit.setText(cfg["vpcd"].get("port", self.vpcd_port_edit.text()))
        self._on_type_change()
        self.statusBar().showMessage(self.lang.t("config_loaded", path=path))

    # --------------------------------------------------------------- dialogs
    def set_language(self, code: str) -> None:
        """Switch the UI language and retranslate everything.

        Args:
            code: ISO language code (e.g. "en", "it")
        """
        if self.lang.set_language(code):
            self.retranslate_ui()
            self._apply_menu()
            self._on_type_change()

    def show_about(self) -> None:
        """Open the About dialog."""
        import about

        about.AboutDialog(self, self.lang)

    def show_help(self) -> None:
        """Open the Help dialog."""
        import help as help_mod

        help_mod.HelpDialog(self, self.lang)

    def show_sponsor(self) -> None:
        """Open the Sponsor dialog."""
        import sponsor

        sponsor.SponsorDialog(self, self.lang)

    # --------------------------------------------------------------- lifecycle
    def closeEvent(self, event) -> None:
        """Stop the emulator before closing the window."""
        self.stop()
        super().closeEvent(event)


def main() -> int:
    """GUI entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("GSM/LTE Smart Card Emulator")
    window = EmulatorGUI()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
