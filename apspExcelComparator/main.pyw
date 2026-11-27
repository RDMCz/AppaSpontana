import os
import pathlib

import PySide6.QtCore as QtC
import PySide6.QtGui as QtG
import PySide6.QtWidgets as QtW
import openpyxl

_PATH = pathlib.Path(__file__).parent
_LAST_PATH_FILE = "last_path.txt"

_CHECKED = QtC.Qt.Checked
_UNCHECKED = QtC.Qt.Unchecked


class MainWindow(QtW.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("apspExcelComparator")

        self.directory_path: str = ""  # Loads XLSX files from this directory
        self.files_checked_dict: dict[str, bool] = {}  # Checked means user chose the file to be compared

        main_layout = QtW.QHBoxLayout()

        # Side panel with folder/file choosing and settings
        side_container = QtW.QWidget()
        side_layout = QtW.QVBoxLayout()
        side_layout.setContentsMargins(0, 0, 0, 0)

        button_layout_container = QtW.QWidget()
        button_layout = QtW.QHBoxLayout()
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_change_dir = QtW.QPushButton("Change directory...")
        button_change_dir.setIcon(self.style().standardIcon(QtW.QStyle.SP_DirLinkIcon))
        button_change_dir.clicked.connect(self.button_change_dir_clicked)
        button_layout.addWidget(button_change_dir)
        button_reveal_dir = QtW.QPushButton()
        button_reveal_dir.clicked.connect(self.button_reveal_dir_clicked)
        button_reveal_dir.setIcon(self.style().standardIcon(QtW.QStyle.SP_FileDialogContentsView))
        button_reveal_dir.setToolTip("Reveal directory in explorer")
        button_reveal_dir.setFixedWidth(32)
        button_layout.addWidget(button_reveal_dir)
        button_layout_container.setLayout(button_layout)
        side_layout.addWidget(button_layout_container)

        self.file_list = QtW.QListWidget()
        self.file_list.itemClicked.connect(self.file_clicked)
        side_layout.addWidget(self.file_list)

        self.checkbox_ignore_types = QtW.QCheckBox("Ignore data types")
        self.checkbox_ignore_types.clicked.connect(self.checkbox_ignore_types_clicked)
        side_layout.addWidget(self.checkbox_ignore_types)

        side_container.setLayout(side_layout)
        side_container.setFixedWidth(256)
        main_layout.addWidget(side_container)

        # Main part of the program: memo showing the differences found
        self.memo = QtW.QTextEdit()
        self.memo.setReadOnly(True)
        memo_font = QtG.QFont("Consolas")
        memo_font.setStyleHint(QtG.QFont.StyleHint.Monospace)
        self.memo.setFont(memo_font)
        main_layout.addWidget(self.memo)

        main_container = QtW.QWidget()
        main_container.setLayout(main_layout)
        self.setCentralWidget(main_container)
        self.setMinimumSize(1280, 800)

        # Load directory from previous session, if any
        last_path_path = _PATH / _LAST_PATH_FILE
        if last_path_path.exists():
            with open(last_path_path, "r", encoding="utf-8") as f_in:
                possible_path = pathlib.Path(f_in.read())
                if possible_path.exists():
                    self.directory_path = str(possible_path)
                    self.file_list_refresh()

    def refresh_memo(self):
        """Compares selected XLSX files."""
        self.memo.setText("Loading...")
        QtW.QApplication.processEvents()

        files_to_compare = [k for k, v in self.files_checked_dict.items() if v]

        if len(files_to_compare) < 2:
            self.memo.setText("Select at least 2 files to compare")
            return

        path = pathlib.Path(self.directory_path)
        sheets = [openpyxl.load_workbook(path / x).active for x in files_to_compare]
        sheets = [x for x in sheets if x is not None]

        max_row = max([x.max_row for x in sheets])
        max_col = max([x.max_column for x in sheets])

        result_text = ""

        for row_n in range(1, max_row - 1):
            sheet_rows = []
            for sheet in sheets:
                sheet_row = []
                for col_n in range(1, max_col - 1):
                    value = sheet.cell(row=row_n, column=col_n).value
                    if self.checkbox_ignore_types.checkState() == _CHECKED:
                        value = str(value)
                    sheet_row.append(value)
                sheet_rows.append(sheet_row)

            all_same = True
            for col_idx in range(max_col):
                first = sheet_rows[0][col_idx] if col_idx < len(sheet_rows[0]) else None
                # Compare first with others
                for sheet_row in sheet_rows[1:]:
                    other = sheet_row[col_idx] if col_idx < len(sheet_row) else None
                    if other != first:
                        all_same = False
                        break

            if not all_same:
                result_text += f"\n\nRow {row_n}:"
                for sheet_row in sheet_rows:
                    result_text += f"\n{sheet_row}"

        self.memo.setText(result_text if len(result_text) > 0 else "No differences found")

    def file_clicked(self, item: QtW.QListWidgetItem):
        was_checked = item.checkState() == _CHECKED
        item.setCheckState(_UNCHECKED if was_checked else _CHECKED)
        self.files_checked_dict[item.text()] = not was_checked
        self.refresh_memo()

    def file_list_refresh(self):
        file_names = [f for f in os.listdir(self.directory_path) if f.endswith(".xlsx")]
        self.file_list.clear()
        self.files_checked_dict.clear()
        for file_name in file_names:
            item = QtW.QListWidgetItem(file_name)
            item.setFlags(QtC.Qt.ItemIsEnabled)
            item.setCheckState(_UNCHECKED)
            self.file_list.addItem(item)
            self.files_checked_dict[file_name] = False

    def button_change_dir_clicked(self):
        dialog = QtW.QFileDialog(self)
        possible_directory_path = dialog.getExistingDirectory(dir=self.directory_path)
        if not os.path.exists(possible_directory_path):
            return
        self.directory_path = possible_directory_path
        self.file_list_refresh()
        with open(_PATH / _LAST_PATH_FILE, "w", encoding="utf-8") as f_out:
            f_out.write(self.directory_path)

    def button_reveal_dir_clicked(self):
        QtG.QDesktopServices.openUrl(QtC.QUrl.fromLocalFile(self.directory_path))

    def checkbox_ignore_types_clicked(self):
        self.refresh_memo()


if __name__ == "__main__":
    app = QtW.QApplication([])

    window = MainWindow()
    window.show()

    app.exec()
