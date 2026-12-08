from __future__ import annotations

import shutil
import sqlite3
import sys
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QLockFile, QSignalBlocker, QThreadPool, QTimer, Qt
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QHBoxLayout, QMainWindow, QStackedWidget, QVBoxLayout, QWidget,
)

from core import cleanup, disk_scan, migration, skins, system_tasks
from core.history import History
from core.mascot import Mood, scan_mood
from core.protection import ProtectedPathError, SafetyPolicy
from core.scan_rules import discover
from core.skin_presets import DEFAULT_SKIN_KEY
from ui.controls import button, label, size_label
from ui.dialogs import confirm, notice, war_report
from ui.mascot_panel import MascotPanel
from ui.pages.about import AboutPage
from ui.pages.cleanup import CleanupPage
from ui.pages.disk_usage import DiskPage
from ui.pages.history import HistoryPage
from ui.pages.migration import MigrationPage
from ui.pages.settings import SettingsPage, language_picker
from ui.theme import apply_theme
from ui.workers import Work
from utils import config, windows
from utils.paths import AppPaths, WindowsPaths
from utils.i18n import set_language, tr


class MainWindow(QMainWindow):
    def __init__(self, app_paths: AppPaths, os_paths: WindowsPaths, lock: QLockFile,
                 *, settings: config.Settings | None = None):
        super().__init__()
        self.app_paths = app_paths
        self.os_paths = os_paths
        self.lock = lock
        self.settings_file = app_paths.data / "settings.json"
        self.settings = settings if settings is not None else config.load(self.settings_file)
        self.language = self.settings.language
        set_language(self.language)
        self.history = History(app_paths.data / "history.sqlite3")
        self.skins, self.skin_errors = skins.discover(app_paths)
        if self.settings.skin not in self.skins:
            self.settings.skin = DEFAULT_SKIN_KEY
        binary = Path(sys.executable).resolve() if getattr(sys, "frozen", False) else None
        self.policy = SafetyPolicy(os_paths, app_paths.home, binary)
        self.cleaner = cleanup.Cleaner(self.policy)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.task = None
        self.on_complete = None
        self.setWindowTitle(tr("空间观测站"))
        self.setMinimumSize(1150 if self.language == "en" else 1040, 660)
        self.resize(1240, 780)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(17, 13, 17, 12)
        root.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(label(tr("空间观测站"), "brand"))
        self.disk_available = label()
        header.addWidget(self.disk_available)
        header.addStretch()
        self.quick_language = language_picker()
        header.addWidget(label(tr("语言")))
        header.addWidget(self.quick_language)
        self.admin = button(tr("管理员模式") if windows.is_admin() else tr("以管理员重启"))
        self.admin.setEnabled(not windows.is_admin())
        self.admin.clicked.connect(self._elevate)
        header.addWidget(self.admin)
        root.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(14)
        rail = QWidget()
        rail.setObjectName("rail")
        rail.setFixedWidth(175 if self.language == "en" else 139)
        rail_layout = QVBoxLayout(rail)
        rail_layout.setContentsMargins(10, 13, 10, 12)
        self.navigation = QButtonGroup(self)
        self.stack = QStackedWidget()
        self.cleanup_page = CleanupPage()
        self.disk_page = DiskPage()
        self.migration_page = MigrationPage(os_paths)
        self.settings_page = SettingsPage()
        self.history_page = HistoryPage(self.history)
        for index, (caption, page) in enumerate((
            (tr("安全清理"), self.cleanup_page), (tr("空间分析"), self.disk_page),
            (tr("目录迁移"), self.migration_page), (tr("清理日志"), self.history_page),
            (tr("外观"), self.settings_page), (tr("关于与支持"), AboutPage()),
        )):
            control = button(caption)
            control.setObjectName("nav")
            control.setCheckable(True)
            self.navigation.addButton(control, index)
            rail_layout.addWidget(control)
            self.stack.addWidget(page)
        self.navigation.button(0).setChecked(True)
        self.navigation.idClicked.connect(self._page)
        rail_layout.addStretch()
        body.addWidget(rail)
        body.addWidget(self.stack, 1)
        self.mascot = MascotPanel(self.skins[self.settings.skin])
        self.mascot.setFixedWidth(280)
        self.mascot.clicked.connect(lambda: self._mood(self.mascot.mood))
        self.mascot.skin_changed.connect(self._skin)
        body.addWidget(self.mascot)
        root.addLayout(body, 1)

        footer = QHBoxLayout()
        self.status = label(tr("就绪"))
        footer.addWidget(self.status, 1)
        self.cancel = button(tr("取消扫描"))
        self.cancel.hide()
        self.cancel.clicked.connect(self._cancel)
        footer.addWidget(self.cancel)
        root.addLayout(footer)

        self.cleanup_page.scan_requested.connect(self._scan_cache)
        self.cleanup_page.clean_requested.connect(self._clean)
        self.cleanup_page.warning_requested.connect(lambda: self._mood(Mood.WARNING))
        self.cleanup_page.system_requested.connect(self._deep)
        self.disk_page.scan_requested.connect(self._scan_disk)
        self.disk_page.reveal_requested.connect(self._reveal)
        self.disk_page.delete_requested.connect(self._delete_file)
        self.migration_page.prepare_requested.connect(self._prepare_migration)
        self.migration_page.reclaim_requested.connect(self._reclaim)
        self.settings_page.skin_changed.connect(self._skin)
        self.settings_page.reload_requested.connect(self._reload_skin)
        self.settings_page.editor.save_requested.connect(self._save_skin)
        self.language_pickers = (self.quick_language, self.settings_page.language)
        for picker in self.language_pickers:
            picker.setCurrentIndex(picker.findData(self.settings.language))
            picker.currentIndexChanged.connect(
                lambda index, control=picker: self._change_language(control.itemData(index))
            )
        self._refresh_settings()
        self._disk_space()
        QTimer.singleShot(0, lambda: self._mood(Mood.IDLE))

    def _page(self, index: int):
        self.stack.setCurrentIndex(index)
        if self.stack.currentWidget() is self.history_page:
            self.history_page.refresh()

    def _disk_space(self):
        try:
            disk = shutil.disk_usage(self.os_paths.drive)
            self.disk_available.setText(tr("C 盘可用 {0} / {1}", size_label(disk.free), size_label(disk.total)))
        except OSError as error:
            self.disk_available.setText(tr("C 盘余量读取失败：{0}", error))

    def _mood(self, mood: Mood) -> str:
        return self.mascot.show_pose(mood)

    def _refresh_settings(self):
        self.settings_page.refresh(self.skins, self.settings.skin, self.skin_errors)
        self.mascot.sync_skins(self.skins, self.settings.skin)
        apply_theme(QApplication.instance(), self.skins[self.settings.skin].accent)

    def _save(self) -> bool:
        try:
            config.save(self.settings_file, self.settings)
        except OSError as error:
            notice(self, tr("保存设置失败"), str(error), error=True)
            return False
        return True

    def _change_language(self, language: str):
        previous = self.settings.language
        self.settings.language = language
        if not self._save():
            self.settings.language = previous
        for picker in self.language_pickers:
            with QSignalBlocker(picker):
                picker.setCurrentIndex(picker.findData(self.settings.language))
        if self.settings.language != previous:
            self.status.setText(tr("语言设置已保存。重新启动程序后生效。", language=language)
                                if language != self.language else tr("就绪"))

    def _skin(self, key: str):
        self.settings.skin = key
        self.mascot.skin = self.skins[key]
        self._mood(self.mascot.mood)
        self._refresh_settings()
        self._save()

    def _reload_skin(self):
        try:
            self.skins, self.skin_errors = skins.discover(self.app_paths)
        except (OSError, ValueError) as error:
            notice(self, tr("读取皮肤失败"), str(error), error=True)
            return
        self._skin(self.settings.skin if self.settings.skin in self.skins else DEFAULT_SKIN_KEY)

    def _save_skin(self, key, name, color, changes):
        template = self.skins[key]

        def done(skin):
            self.skins[skin.key] = skin
            self._skin(skin.key)
            self.settings_page.editor.select(skin.key)
            self.status.setText(tr("已保存并切换到 {0}", skin.display_name))

        self._start(
            lambda _cancel, _progress: skins.save_custom_skin(self.app_paths, template, name, color, changes),
            done, text=tr("正在复制和验证皮肤资源…"),
        )

    def _elevate(self):
        if self.task is not None:
            return
        try:
            windows.restart_elevated()
            self.close()
        except OSError as error:
            notice(self, tr("管理员启动"), str(error), error=True)

    def _start(self, action, complete, *, text: str, scanning: bool = False):
        if self.task is not None:
            return
        if scanning:
            self._mood(Mood.SCANNING)
        self.on_complete = complete
        work = Work(action)
        self.task = work
        self.stack.setEnabled(False)
        self.cancel.setVisible(scanning)
        self.cancel.setEnabled(True)
        self.admin.setEnabled(False)
        self.status.setText(text)
        work.signals.progress.connect(self.status.setText)
        work.signals.completed.connect(self._complete)
        work.signals.failed.connect(self._error)
        self.pool.start(work)

    def _cancel(self):
        if self.task is not None:
            self.task.cancel.set()
            self.cancel.setEnabled(False)
            self.status.setText(tr("正在停止扫描…"))

    def _unlock(self):
        self.task = None
        self.admin.setEnabled(not windows.is_admin())
        self.stack.setEnabled(True)
        self.cancel.hide()
        self._disk_space()

    def _complete(self, result):
        callback, self.on_complete = self.on_complete, None
        self._unlock()
        self.status.setText(tr("就绪"))
        callback(result)

    def _error(self, error: str):
        self._unlock()
        self.on_complete = None
        self.status.setText(tr("操作未完成"))
        self._mood(Mood.WARNING)
        notice(self, tr("操作未完成"), error, error=True)

    def _scan_cache(self):
        def scan(cancel, progress):
            report = cleanup.scan(discover(self.os_paths), self.policy, cancel, progress)
            return None if cancel.is_set() else report

        def done(report):
            if report is None:
                self._mood(Mood.IDLE)
                self.status.setText(tr("已取消扫描"))
                return
            self.cleanup_page.show_report(report)
            wechat = sum(group.size for group in report.groups if group.rule.title.startswith("微信"))
            self._mood(scan_mood(report.size, wechat))

        self._start(scan, done, text=tr("准备扫描缓存…"), scanning=True)

    def _store_cleanup(self, operation, result):
        try:
            return result, self.history.record_cleanup(operation, result), None
        except (OSError, sqlite3.Error) as error:
            return result, None, str(error)

    def _show_cleanup(self, report):
        result, card, error = report
        if result.files:
            line = self._mood(Mood.HAPPY)
        else:
            line = self._mood(Mood.WARNING)
        if card:
            war_report(self, card, line, self.mascot.skin.display_name)
        else:
            notice(self, tr("操作结束，日志保存失败"),
                   tr("已处理 {0} 项，处理量 {1}。\n{2}", result.files, size_label(result.processed_bytes), error),
                   error=True)

    def _clean(self):
        report = self.cleanup_page.report
        selected, bin_selected, permanent = self.cleanup_page.selection()
        if not report or (not selected and not bin_selected):
            notice(self, tr("选择清理项"), tr("请先勾选至少一项。"))
            return
        amount = sum(report.groups[index].size for index in selected)
        if bin_selected:
            amount += report.recycle.bytes
        method = tr("彻底删除") if permanent else tr("移入回收站")
        if not confirm(self, tr("确认清理范围"), tr("选中 {0} 个缓存组，处理方式：{1}。\n预计处理量：{2}。", len(selected), method, size_label(amount))
                       + (tr("\n同时清空扫描时预览的 C 盘回收站。") if bin_selected else "")):
            return
        if permanent or bin_selected:
            line = self._mood(Mood.WARNING)
            if not confirm(self, tr("二次确认"), tr("{0}\n此操作包含不可恢复的删除，是否继续？", line), advanced=True):
                return

        def run(_cancel, progress):
            return self._store_cleanup(
                "分类清理", self.cleaner.selected(report, selected, permanent, bin_selected, progress)
            )

        def done(result):
            self.cleanup_page.invalidate()
            self._show_cleanup(result)

        self._start(run, done, text=tr("正在处理已确认的缓存…"))

    def _scan_disk(self):
        documents = self.os_paths.documents

        def run(cancel, progress):
            return disk_scan.scan_disk(self.os_paths.drive, cancel, progress,
                                       (documents / "WeChat Files", documents / "xwechat_files"))

        def done(report):
            self.disk_page.show_report(report)
            largest = report.large_files[0].stamp.size if report.large_files else 0
            self._mood(scan_mood(largest, report.wechat_bytes))

        self._start(run, done, text=tr("准备读取 C 盘…"), scanning=True)

    def _reveal(self, path: Path):
        try:
            windows.reveal(path)
        except OSError as error:
            notice(self, tr("打开位置失败"), str(error), error=True)

    def _delete_file(self, entry: cleanup.Candidate, permanent: bool):
        try:
            self.policy.radar(entry.path)
        except (OSError, ProtectedPathError) as error:
            line = self._mood(Mood.WARNING)
            notice(self, tr("文件操作已拦截"), f"{line}\n{error}", error=True)
            return
        mode = tr("彻底删除") if permanent else tr("移入回收站")
        if not confirm(self, tr("确认大文件操作"), tr("{0}以下文件？\n{1}\n{2}", mode, entry.path, size_label(entry.stamp.size))):
            return
        if permanent:
            line = self._mood(Mood.WARNING)
            if not confirm(self, tr("二次确认"), tr("{0}\n文件删除后无法从回收站恢复。", line), advanced=True):
                return

        def run(_cancel, _progress):
            return self._store_cleanup("大文件雷达", self.cleaner.large_file(entry, permanent))

        def done(report):
            if report[0].files and self.disk_page.report:
                original = self.disk_page.report
                self.disk_page.show_report(replace(original, large_files=tuple(
                    item for item in original.large_files if item.path != entry.path
                )))
                self.disk_page.status.setText(tr("文件已处理，重新扫描可更新目录占用。"))
            self._show_cleanup(report)

        self._start(run, done, text=tr("正在复核文件和处理…"))

    def _deep(self, action: system_tasks.SystemAction):
        title = action.value[0]
        line = self._mood(Mood.WARNING)
        if not windows.is_admin():
            if confirm(self, tr("需要管理员权限"), tr("{0}\n是否以管理员身份重启？", line), advanced=True):
                self._elevate()
            return
        effects = {
            system_tasks.SystemAction.HIBERNATE_OFF: tr("关闭休眠并移除 hiberfil.sys，快速启动可能同时停用。"),
            system_tasks.SystemAction.HIBERNATE_ON: tr("启用休眠并重新创建休眠文件，会占用空间。"),
            system_tasks.SystemAction.COMPONENTS: tr("使用 Windows DISM 清理已被替代的组件，任务可能持续数分钟。"),
        }
        if not confirm(self, title, effects[action], advanced=True):
            return
        if not confirm(self, tr("系统操作二次确认"), tr("{0}\n确认执行：{1}？", line, tr(title)), advanced=True):
            return

        def run(_cancel, _progress):
            result = system_tasks.run(action, self.os_paths.drive)
            capacity = tr("C 盘可用 {0} → {1}", size_label(result.free_before), size_label(result.free_after))
            text = tr("{0}\n返回码 {1}\n{2}", capacity, result.code, result.message)
            self.history.record_event(title, tr("返回码 {0}", result.code), text, result.ok)
            return result.ok, text

        def done(result):
            ok, details = result
            self._mood(Mood.HAPPY if ok else Mood.WARNING)
            notice(self, title, details[:1500], error=not ok)

        self._start(run, done, text=tr("正在{0}…", tr(title)))

    def _prepare_migration(self, source: Path, destination: Path):
        def checked(plan):
            line = self._mood(Mood.WARNING)
            message = (
                tr("{0}\n\n原目录：{1}\n目标：{2}\n内容：{3} · {4:,} 项\nD 盘可用：{5}\n确认后复制和校验数据，建立目录联接，并在 C 盘保留原件备份。", line, plan.source, plan.destination, size_label(plan.bytes), plan.entries, size_label(plan.target_free))
            )
            if confirm(self, tr("确认迁移"), message, advanced=True):
                self._start(copy, migrated, text=tr("正在迁移并验证文件…"))

        def copy(_cancel, progress):
            try:
                result = migration.migrate(plan=chosen[0], p=self.os_paths,
                                           app_home=self.app_paths.home, progress=progress)
            except (OSError, ProtectedPathError) as error:
                self.history.record_event("目录迁移", "迁移失败", str(error), False)
                raise
            self.history.record_event("目录迁移", "已建立目录联接",
                                      tr("{0} → {1}\n备份：{2}", result.source, result.destination, result.backup), True)
            return result

        def migrated(result):
            self.migration_page.completed(result)
            self._mood(Mood.HAPPY)

        chosen = []

        def prepared(plan):
            chosen.append(plan)
            checked(plan)

        self._start(lambda _cancel, _progress: migration.prepare(
            source, destination, self.os_paths, self.app_paths.home
        ), prepared, text=tr("正在核对 D 盘容量与源文件占用…"))

    def _reclaim(self, result: migration.MigrationResult):
        line = self._mood(Mood.WARNING)
        if not confirm(self, tr("释放备份空间"),
                       tr("{0}\n请确认原路径已能正常使用。\n校验成功后会永久删除 C 盘备份：{1}", line, result.backup),
                       advanced=True):
            return

        def run(_cancel, progress):
            size = migration.reclaim(result, progress)
            self.history.record_event("释放迁移备份空间", size_label(size), str(result.backup), True)
            return size

        def done(size):
            self._mood(Mood.HAPPY)
            self.migration_page.reclaimed(tr("已删除经核验的 C 盘备份，处理量 {0}。", size_label(size)))

        self._start(run, done, text=tr("正在核验迁移备份…"))

    def closeEvent(self, event):
        if self.task is not None:
            if self.cancel.isVisible():
                self._cancel()
            self.status.setText(tr("正在处理任务，结束后即可关闭窗口。"))
            event.ignore()
            return
        self.mascot.stop_motion()
        self.lock.unlock()
        super().closeEvent(event)
