
# Copyright (c) 2026 Sofia Kholina — https://github.com/sofiakholina
# SPDX-License-Identifier: GPL-3.0-only
"""Windows installer for the 3D-Generation workflows."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
import urllib.error
import urllib.request

import st_files as files
import st_gpu as gpu
import st_instance as runtime

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
CONTACT = "https://t.me/sofiakholina"
AUTHOR = "Copyright (c) 2026 Sofia Kholina — https://github.com/sofiakholina"
LEVEL = {"ok": ("Готово", "OK", 92), "action": ("Действие", "Action", 93),
         "error": ("Ошибка", "Error", 91), "step": ("Этап", "Step", 96), "cancel": ("Отмена", "Cancelled", 90)}


def version(value):
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)", value)
    return tuple(map(int, match.groups())) if match else ()


def gib(size):
    return f"{size / 1024**3:.2f} GB"


def download_problem(error):
    if isinstance(error, PermissionError):
        return ("Папка недоступна для записи.", "The folder is not writable.")
    if isinstance(error, urllib.error.HTTPError):
        return (f"Источник вернул HTTP {error.code}.", f"The source returned HTTP {error.code}.")
    if isinstance(error, urllib.error.URLError):
        return ("Связь с источником не установлена.", "Could not connect to the source.")
    if "space" in str(error).lower() or getattr(error, "winerror", None) in (39, 112):
        return ("Недостаточно места на диске.", "There is not enough disk space.")
    if isinstance(error, ValueError):
        return ("Загрузка неполная или содержимое не прошло проверку.",
                "The download is incomplete or failed verification.")
    return ("Ошибка чтения или записи. См. отчёт.", "Read or write failed. See the report.")


def redact(text):
    text = re.sub(r"(?i)(\b[a-z]:[\\/]+(?:Users|Documents and Settings)[\\/]+)[^\\/\r\n\"':]+", r"\1<user>", text)
    username = os.environ.get("USERNAME")
    if username:
        text = re.sub(rf"(?i)(?<![\w]){re.escape(username)}(?![\w])", "<user>", text)
    text = re.sub(r"(?i)(https?://)([^/\s]+)@", r"\1<redacted>@", text)
    text = re.sub(r"(https?://[^\s?#]+)[?#][^\s]+", r"\1?<redacted>", text)
    text = re.sub(r"\b(?:hf_|gh[pousr]_|github_pat_|sk-)[\w-]+\b", "<redacted>", text)
    return re.sub(r"(?im)\b((?:access[_ -]?token|token|password|passwd|secret|credential|authorization|"
                  r"api[_ -]?key|cookie)['\"]?\s*[:=]).*$", r"\1 <redacted>", text)


class Console:
    def __init__(self, args):
        self.args = args
        self.lines = []

    def text(self, ru, en):
        return ru if self.args.lang == "ru" else en

    def tell(self, ru, en, level=None, code=None):
        self.record((f"{code}: " if code else "") + en)
        message = self.text(ru, en)
        if level:
            title_ru, title_en, color = LEVEL[level]
            message = f"[{self.text(title_ru, title_en)}{(' ' + code) if code else ''}] {message}"
            if sys.stdout.isatty():
                message = f"\033[{color}m{message}\033[0m"
        print(message, flush=True)

    def record(self, text):
        self.lines.append(str(text))

    def confirm(self, key, ru, en):
        if key in self.args.answers:
            answer = self.args.answers[key]
        elif self.args.yes:
            answer = False
        else:
            while True:
                value = input(self.text(ru, en) + " [y/N] ").strip().casefold()
                if value in ("", "n", "no", "н", "нет", "y", "yes", "д", "да"):
                    answer = value in ("y", "yes", "д", "да")
                    break
        self.record(f"Decision {key}: {answer}")
        return answer

    def wait(self, ru, en):
        return not self.args.yes and input(self.text(ru, en) + " ").strip() == ""

    def report(self, status, user=None):
        if user:
            try:
                with (Path(user) / "comfyui.log").open("rb") as stream:
                    stream.seek(max(0, stream.seek(0, 2) - (96 << 10)))
                    lines = stream.read().decode("utf-8", errors="replace").splitlines()
                relevant = [line for line in lines if re.search(
                    r"(?i)import failed|cannot import|ModuleNotFoundError|no kernel image|"
                    r"out of memory|WinError \d+|DLL load failed|Device:|VRAM|pytorch version", line)
                    and not re.search(r"(?i)prompt|token|key|password|cookie|secret|authorization", line)]
                self.record("comfyui.log diagnostics:\n" + "\n".join(relevant[-20:]))
            except OSError:
                pass
        report = redact(f"{AUTHOR}\nStatus: {status}\n" + "\n".join(self.lines) + "\n")
        path = ROOT / "diagnostic_report.txt"
        try:
            fd, name = tempfile.mkstemp(dir=ROOT, prefix=".3d-generation-report-")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    handle.write(report)
                os.replace(name, path)
            finally:
                Path(name).unlink(missing_ok=True)
        except OSError:
            path = Path(tempfile.mkdtemp(prefix="3d-generation-report-")) / path.name
            path.write_text(report, encoding="utf-8")
        self.tell(f"Отчёт будет здесь: {path}", f"The report will be here: {path}")
        if status != "passed":
            self.tell(f"Если проблема осталась, отправьте отчёт разработчику: {CONTACT}",
                      f"If the problem persists, send the report to the developer: {CONTACT}")
            if os.name == "nt" and not self.args.yes:
                subprocess.Popen(["explorer.exe", f'/select,"{path}"'])


def recycle(path):
    """Ask the Windows Shell specifically for recycling, without a delete fallback."""
    if os.name != "nt" or ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(path.anchor)) != 3:
        return False

    from uuid import UUID

    def guid(value):
        return ctypes.create_string_buffer(UUID(value).bytes_le)

    def call(obj, slot, result, *arg_types):
        vtable = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(result, ctypes.c_void_p, *arg_types)(vtable[slot])

    ole = ctypes.windll.ole32
    hresult = ctypes.c_long
    initialized = ole.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED
    if initialized < 0:
        return False
    operation = ctypes.c_void_p()
    item = ctypes.c_void_p()
    try:
        clsid = guid("3ad05575-8857-4850-9277-11b85bdb8e09")
        iid_operation = guid("947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8")
        iid_item = guid("43826d1e-e718-42ee-bc55-a1e261c37bfe")
        if ole.CoCreateInstance(clsid, None, 1, iid_operation, ctypes.byref(operation)) < 0:
            return False
        if ctypes.windll.shell32.SHCreateItemFromParsingName(
                ctypes.c_wchar_p(str(path)), None, iid_item, ctypes.byref(item)) < 0:
            return False
        flags = 0x00080000 | 0x00004000 | 0x00000040  # recycle, warn, allow undo
        aborted = ctypes.c_int()
        return (
            call(operation, 5, hresult, ctypes.c_uint)(operation, flags) >= 0

            and call(operation, 18, hresult, ctypes.c_void_p, ctypes.c_void_p)(operation, item, None) >= 0
            and call(operation, 21, hresult)(operation) >= 0
            and call(operation, 22, hresult, ctypes.POINTER(ctypes.c_int))(operation, ctypes.byref(aborted)) >= 0
            and not aborted.value and not path.exists()
        )
    finally:
        for obj in (item, operation):
            if obj.value:
                call(obj, 2, ctypes.c_ulong)(obj)  # IUnknown::Release
        ole.CoUninitialize()


class Setup:
    def __init__(self, args, console, manifest):
        self.args, self.ui, self.man = args, console, manifest
        self.comfy = args.comfy
        self.instance = None
        self.graphs = {}
        self.state = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "SofiaKholina" / "3D-Generation"

    def bind(self, previous=None):
        while True:
            running = runtime.processes()
            self.ui.record(f"Processes: {[(p.pid, p.root, p.python) for p in running]}")
            instance = None
            if len(running) == 1:
                proc = running[0]
                if proc.root == runtime.canonical(self.comfy) and proc.python == runtime.canonical(sys.executable):
                    instance = runtime.inspect(proc, self.args.port)
            if instance and (not previous or (instance.key == previous.key and
                             (instance.process.pid, instance.process.born) !=
                             (previous.process.pid, previous.process.born))):
                self.instance = instance
                flags = [a.split("=", 1)[0] for a in instance.process.args if a.startswith("--")]
                self.ui.record(f"PID={proc.pid}; endpoint={instance.host}:{instance.port}; cwd={proc.cwd}; "
                               f"base={instance.base}; user={instance.user}; flags={flags}; paths={instance.folders}")
                return True
            if running:
                self.ui.tell(f"Оставьте открытым только выбранный ComfyUI: {self.comfy}. Дождитесь загрузки.",
                             f"Leave only the selected ComfyUI open: {self.comfy}. Wait for it to load.", "action", "E02")
            else:
                self.ui.tell(f"Выбранный ComfyUI закрыт или не запустился: {self.comfy}",
                             f"The selected ComfyUI is closed or failed to start: {self.comfy}", "action", "E01")
            if not self.ui.wait("Откройте его и нажмите здесь Enter. Для выхода из установщика введите 0.",
                                "Open it and press Enter here. Enter 0 to exit the installer."):
                return False

    def guard(self):
        if runtime.processes():
            raise RuntimeError("ComfyUI is still running or restarted before a write")
        return True

    def close(self, dedicated):
        if not dedicated:
            self.ui.tell("Если вы редактировали workflow, сохраните изменения.",
                         "If you edited a workflow, save your changes.")
        while self.ui.wait("Закройте ComfyUI и нажмите здесь Enter. Для выхода из установщика введите 0.",
                           "Close ComfyUI and press Enter here. Enter 0 to exit the installer."):
            try:
                return self.guard()
            except RuntimeError:
                self.ui.tell("ComfyUI ещё работает.", "ComfyUI is still running.", "action", "E02")
        return False

    def workflows(self):
        return Path(self.instance.user) / "default" / "workflows"

    def known(self):
        return list(dict.fromkeys(name for group in self.man["groups"] for name in group["workflows"]))

    def select(self, check):
        known = self.known()
        progress = self.journal.data
        saved = progress["installed"] if check else (
            progress["selected"] if progress.get("version") == self.man["version"] else [])
        if check and not saved:
            saved = [name for name in known if (self.workflows() / name).is_file()]
        default = [name for name in saved if name in known] or known
        if check and self.args.workflows is None:
            return default
        print(self.ui.text("Выберите, какие workflow установить", "Choose which workflows to install"))
        for index, name in enumerate(known, 1):
            print(f"  {index}. {Path(name).stem}")
        choice = self.args.workflows
        while True:
            if choice is None:
                choice = "" if self.args.yes else input(self.ui.text(
                    "0 — установить все, или укажите номер нужного (если два — то номера через пробел), "
                    "далее нажать Enter.\nВаш выбор: ",
                    "0 — install all, or enter the number of the workflow you want. "
                    "For two workflows, separate the numbers with a space. Then press Enter.\nYour choice: "))
            try:
                indices = sorted({int(i) for i in choice.replace(",", " ").split()})
                if indices == [0]:
                    return known
                if all(1 <= i <= len(known) for i in indices):
                    return [known[i - 1] for i in indices] if indices else default
            except ValueError:
                pass
            self.ui.tell("Введите номера из списка.", "Enter numbers from the list.", "action")
            if self.args.workflows is not None:
                return []
            choice = None

    def relevant(self, group, selected):
        return [item for item in self.man[group] if set(item["workflows"]) & set(selected)]

    def dedicated(self):
        i = self.instance
        if (not runtime.private_destination(i.base, i.user) or not runtime.private_destination(i.base, sys.prefix)
                or sys.prefix == sys.base_prefix or len(i.folders["custom_nodes"]) != 1):
            return False
        config = Path(sys.prefix) / "pyvenv.cfg"
        if not config.is_file() or not re.search(r"(?im)^\s*include-system-site-packages\s*=\s*false\s*$",
                                                config.read_text(encoding="utf-8")):
            return False
        root = Path(i.user)
        if (root / "sofiakholina_install.json").exists():
            return False
        for parent in map(Path, i.folders["custom_nodes"]):
            if parent.is_dir():
                for path in parent.iterdir():
                    if path.name in ("__pycache__", "example_node.py.example"):
                        continue
                    own = self.journal.owned(path, "node")
                    if not own or files.tree(path) != own["snapshot"]:
                        return False
        for path in root.rglob("*.json"):
            if path.name == "comfy.settings.json":
                continue
            own = self.journal.owned(path, "workflow")
            if not own or files.signature(path) != own["snapshot"]:
                return False
        return True


    def isolation(self):
        if self.args.kind == "comfy-desktop":
            self.ui.tell("В Comfy Desktop создайте отдельную установку с NVIDIA. Имя можно выбрать, например "
                         "3D-Generation. Приложение скачивать повторно не нужно. Для новой установки нужно место. "
                         "Модели можно использовать из общей папки.",
                         "Create a separate NVIDIA installation in Comfy Desktop. You can name it 3D-Generation. "
                         "You can keep the Desktop app and use the shared models folder. Allow space for the new installation.",
                         "action")
        else:
            self.ui.tell("Распакуйте NVIDIA Portable в отдельную папку и запустите run_nvidia_gpu.bat: "
                         "https://github.com/Comfy-Org/ComfyUI/releases",
                         "Extract NVIDIA Portable to a separate folder and run run_nvidia_gpu.bat: "
                         "https://github.com/Comfy-Org/ComfyUI/releases", "action")
        if self.ui.confirm("isolated_install", "Продолжить с отдельной установкой при следующем запуске?",
                           "Continue with a separate installation next time?"):
            ticket = self.state / "awaiting-separate-instance"
            temp = ticket.with_suffix(".pending")
            temp.write_text(self.instance_id(), encoding="ascii")
            os.replace(temp, ticket)
        self.ui.tell("Закройте прежний ComfyUI, откройте новую установку и повторите запуск этого BAT.",
                     "Close the old ComfyUI, open the new installation and run this BAT again.")

    def instance_id(self):
        process = self.instance.process
        identity = [process.root, process.python, self.instance.base]
        return hashlib.sha256(json.dumps(identity).encode("utf-8")).hexdigest()

    def verify_separate_instance(self):
        ticket = self.state / "awaiting-separate-instance"
        if not ticket.is_file():
            return True
        if ticket.read_text(encoding="ascii") == self.instance_id():
            self.ui.tell("Открыта прежняя установка. Для продолжения откройте отдельную установку ComfyUI.",
                         "The previous installation is open. Open the separate ComfyUI installation to continue.",
                         "action", "E02")
            if not self.ui.confirm("cancel_isolation", "Отменить переход к отдельной установке?",
                                   "Cancel switching to a separate installation?"):
                return False
        ticket.unlink()
        return True

    def environment(self, selected, repair=True):
        instance = self.instance
        system = instance.stats["system"]
        v = version(str(system["comfyui_version"]))
        self.ui.record(f"ComfyUI system: { {k: system.get(k) for k in ('os','ram_total','ram_free','python_version','pytorch_version','comfyui_version')} }")
        self.ui.record(f"Disk free at base: {shutil.disk_usage(instance.base).free}")
        minimum = self.man["comfyui_min"]
        if v < version(minimum):
            self.ui.tell(f"Необходимо обновить ComfyUI до {minimum} или новее штатным способом.",
                         f"Update ComfyUI to {minimum} or later using its normal update method.", "error", "E03")
            if self.args.kind == "portable":
                self.ui.tell("В папке Portable запустите update\\update_comfyui.bat.",
                             "In the Portable folder, run update\\update_comfyui.bat.")
            elif self.args.kind.startswith("comfy-desktop"):
                self.ui.tell("Установите обновление через Comfy Desktop.", "Install the update through Comfy Desktop.")
            if self.ui.wait("После обновления ComfyUI нажмите здесь Enter. Для выхода из установщика введите 0.",
                            "After updating ComfyUI, press Enter here. Enter 0 to exit the installer."):
                return self.bind(instance) and self.environment(selected, repair)
            return False
        if v > version(self.man["comfyui_tested"]):
            self.ui.tell("Версия ComfyUI новее проверенной. Сверяем ноды с этой версией.",
                         "This ComfyUI version is newer than the tested version. Checking node schemas.", "step")
        hardware = gpu.adapters()
        try:
            result = gpu.probe(instance)
        except (OSError, subprocess.TimeoutExpired) as error:
            result = {"error": str(error)}
        device = instance.device.get("type")
        forced = "--cpu" in instance.process.args
        self.ui.record(f"Adapters: {hardware}; ComfyUI device: {instance.device}; Torch probe: {result}")
        if device == "cuda" and not forced and result.get("ok") and result.get("matches_server") and result.get("cuda"):
            for name in selected:
                limit = self.man["recommended_vram_gib"][name]
                if result["vram"] < (limit - 0.05) * 1024**3:
                    self.ui.tell(f"{name}: рекомендуется {limit} GB VRAM, доступно {gib(result['vram'])}.",
                                 f"{name}: {limit} GB VRAM recommended, {gib(result['vram'])} available.", "action")
            detail = f"{result.get('name', instance.device.get('name'))}, {gib(result['vram'])} VRAM"
            self.ui.tell(f"Пробная операция на GPU выполнена: {detail}", f"GPU test operation passed: {detail}", "ok")
            return True
        if forced:
            self.ui.tell("ComfyUI запущен в режиме CPU. Если есть подходящий GPU, запустите вариант NVIDIA без --cpu.",
                         "ComfyUI was started in CPU mode. With a supported GPU, open the NVIDIA configuration without --cpu.",
                         "action", "E04")
        elif device == "cpu" and result.get("torch", "").endswith("+cpu"):
            self.ui.tell("Установлен PyTorch для CPU. Для этих workflow нужен GPU.",
                         "CPU-only PyTorch is installed. These workflows require a GPU.", "action", "E04")
        else:
            self.ui.tell("Не удалось подтвердить работу PyTorch на выбранном GPU.",
                         "PyTorch operation on the selected GPU could not be verified.", "error", "E04")
        if not repair:
            return False
        table = json.loads((TOOLS / "torch_compatibility.json").read_text(encoding="utf-8"))
        candidate = gpu.repair_candidate(table, hardware, instance, result, v)
        if not hardware["nvidia"]:
            self.ui.tell("Проверьте доступность нод и моделей в Comfy Cloud (https://cloud.comfy.org) "
                         "или используйте аренду подходящего NVIDIA GPU.",
                         "Check node and model availability in Comfy Cloud (https://cloud.comfy.org) "
                         "or rent a supported NVIDIA GPU.", "action")
            return False
        if not candidate or self.args.kind != "comfy-desktop" or not self.dedicated():
            self.isolation()
            return False
        self.ui.record(f"Repair candidate: {candidate}")
        if not self.ui.confirm("repair_torch", "Проверить и установить совместимый PyTorch в этой установке? "
                               "Потребуется несколько GB. При сбое может потребоваться пересоздать установку.",
                               "Check and install compatible PyTorch in this installation? "
                               "This uses several GB. If it fails, you may need to recreate the installation."):
            return False
        if not self.close(True):
            return False
        outcome = gpu.repair(instance.process.root, candidate, self.guard, self.ui.record)
        if outcome != "restart":
            self.ui.record(f"Repair stopped at: {outcome}")
            self.ui.tell("Ремонт PyTorch не завершён. Если установка пакетов началась, восстановите эту "
                         "отдельную установку или создайте её заново. Подробности в отчёте.",
                         "PyTorch repair stopped. If package installation started, restore or recreate "
                         "this dedicated installation. See the report.", "error", "E05")
            return False
        return self.bind(instance) and self.environment(selected, repair=False)

    def schemas(self):
        instance = self.instance
        verified = runtime.selected_server(self, self.args.port)
        if (not verified or verified.key != instance.key or verified.process != instance.process
                or (verified.host, verified.port) != (instance.host, instance.port)):
            raise RuntimeError("Selected process or listener changed during diagnostics")
        info = instance.api("/api/object_info", timeout=45)
        if (instance.host, instance.port) not in set(runtime.listening_ports(instance.process.pid)):
            raise RuntimeError("Listener changed during schema diagnostics")
        return info

    def check_graph(self, name, schemas, installed=False):
        graph = self.graphs[name]
        path = self.workflows() / name
        if installed and path.is_file():
            try:
                graph = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(graph.get("nodes"), list):
                    raise ValueError("Expected workflow nodes")
            except (OSError, ValueError, AttributeError) as error:
                self.ui.record(f"{path}: {error}")
                return [("JSON", "invalid", "")]
        return files.workflow_issues(graph, schemas, [m["name"] for m in self.relevant("models", [name])])

    def graph_message(self, name, issue):
        kind, change, param = issue
        messages = {"invalid": ("файл workflow не читается", "workflow file cannot be read"),
                    "node": ("не зарегистрирована", "not registered"), "type": ("изменился тип входа", "input type differs"),
                    "input": ("отсутствует вход", "input missing"), "new": ("новый обязательный вход", "new required input"),
                    "model": ("модель отсутствует в списке ноды", "model missing from node options")}
        ru, en = messages[change]
        code = "E06" if kind in self.man["custom_classes"] else "E07"
        self.ui.tell(f"{name} / {kind}: {ru} {param}", f"{name} / {kind}: {en} {param}", "action", code)

    def verify(self, selected, schemas):
        ready = True
        for name in selected:
            correct = (self.workflows() / name).is_file()
            if not correct:
                self.ui.tell(f"{name}: файл отсутствует. Запустите Install.bat.",
                             f"{name}: file missing. Run Install.bat.", "action", "E07")
            issues = self.check_graph(name, schemas, installed=True)
            for issue in issues:
                self.graph_message(name, issue)
            correct &= not issues
            for node in self.relevant("nodes", [name]):
                found, conflicts = files.node_locations(self.instance, node)
                self.ui.record(f"{node['name']} pin={node['ref']}; found={found}; conflicts={conflicts}")
                if len(found) != 1 or conflicts:
                    self.ui.tell(f"{name}: проверьте папки {node['name']}.",
                                 f"{name}: check the {node['name']} folders.", "action", "E06")
                    correct = False
            for model in self.relevant("models", [name]):
                status, path = files.available_model(self.instance, model, self.journal)
                self.ui.record(f"{name}: {model['name']} {status} at {path}")
                if status != "ok":
                    self.ui.tell(f"{name}: проверьте модель {model['name']}.",
                                 f"{name}: check model {model['name']}.", "action", "E08")
                    correct = False
            if correct:
                self.ui.tell(name, name, "ok")
            ready &= correct
        return ready

    def node_plan(self, selected, schemas):
        changes = []
        for node in self.relevant("nodes", selected):
            found, conflicts = files.node_locations(self.instance, node)
            compatible = not any(issue[0] in self.man["custom_classes"] and issue[1] != "model"
                                 for name in selected for issue in self.check_graph(name, schemas))
            if compatible and len(found) == 1 and not conflicts:
                self.journal.data["used_nodes"][node["name"]] = found[0]
                continue
            target = Path(self.instance.base) / "custom_nodes" / node["folder"]
            if conflicts or len(found) > 1 or (found and (self.journal.possibly_shared(target) or
                    found[0] != runtime.canonical(target) or not self.journal.owned(target, "node"))):
                self.ui.tell(f"Папка {node['name']} сторонняя или повторяется. Проверьте отчёт.",
                             f"The {node['name']} folder is external or duplicated. See the report.", "action", "E06")
                continue
            current = files.tree(target) if found else None
            if found and not self.ui.confirm("replace_nodes",
                                             f"Сделать резервную копию и восстановить {node['name']}?",
                                             f"Back up and repair {node['name']}?"):
                continue
            changes.append((node, target, current))
        return changes

    def install_node(self, node, target, current):
        self.guard()
        if not runtime.private_destination(self.instance.base, target) or node.get("pip"):
            raise ValueError("Node destination or dependency change is outside the allowed scope")
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent, prefix=".3d-generation-node-") as temp:
            temp = Path(temp)
            archive = temp / "node.zip"
            with urllib.request.urlopen(node["url"], timeout=45) as response:
                data = response.read((32 << 20) + 1)
            if len(data) > (32 << 20):
                raise ValueError("Node archive exceeds 32 MB")
            archive.write_bytes(data)
            if files.digest(archive) != node["sha256"]:
                raise ValueError("Node ZIP SHA-256 differs from the pinned archive")
            source = files.extract_node(archive, temp / "unpacked", node)
            snapshot = files.tree(source)
            self.guard()
            backup = None
            if current is not None:
                if files.tree(target) != current:
                    raise ValueError("Node files changed after confirmation")
                root = Path(self.instance.base) / "sofiakholina_backup"
                if not runtime.private_destination(self.instance.base, root):
                    raise ValueError("Backup destination is outside ComfyUI")
                root.mkdir(exist_ok=True)
                backup = Path(tempfile.mkdtemp(dir=root, prefix=node["folder"] + "-")) / target.name
                os.rename(target, backup)
                self.ui.record(f"Node backup: {backup}")
            try:
                os.rename(source, target)
            except OSError:
                if backup and not target.exists():
                    os.rename(backup, target)
                raise
            self.journal.data["used_nodes"][node["name"]] = str(target)
            self.journal.claim(target, "node", snapshot)


    def apply(self, selected, schemas, check):
        allowed = []
        for name in selected:
            issues = [item for item in self.check_graph(name, schemas)
                      if item[0] not in self.man["custom_classes"] and item[1] != "model"]
            if issues:
                for issue in issues:
                    self.graph_message(name, issue)
            else:
                allowed.append(name)
        if not check and allowed != selected:
            if not self.ui.confirm("install_incompatible", "Установить все выбранные workflow, включая несовместимые?",
                                   "Install all selected workflows, including incompatible ones?"):
                if not allowed or not self.ui.confirm("install_compatible", "Установить только совместимые workflow?",
                                                      "Install only compatible workflows?"):
                    return 3
                selected = allowed
        if not check:
            self.journal.data.update(selected=selected, version=self.man["version"])
        nodes = self.node_plan(selected, schemas)
        for node, dest, _ in nodes:
            self.ui.tell(f"Требуется нода {node['name']} → {dest}", f"Required node {node['name']} → {dest}", "action")
        models = []
        for model in self.relevant("models", selected):
            status, target = files.available_model(self.instance, model, self.journal)
            if status == "ok":
                self.journal.data["used_models"][model["name"]] = str(target)
            elif status == "missing":
                self.ui.tell(f"Требуется {model['name']} ({gib(model['size'])}) → {target}",
                             f"Required {model['name']} ({gib(model['size'])}) → {target}", "action")
                models.append((model, target))
            else:
                self.ui.tell(f"Проверьте модель {model['name']} и пути моделей: {target}",
                             f"Check {model['name']} and the configured folders: {target}", "action", "E08")
        if models and not self.ui.confirm("models", "Скачать недостающие модели?", "Download missing models?"):
            models = []
            self.ui.tell("Для загрузки моделей снова запустите Install.bat или Check.bat.",
                         "Run Install.bat or Check.bat again to download the models.")
        workflows = []
        had_conflicts = False
        if not check:
            for name in selected:
                path = self.workflows() / name
                reference = ROOT / "workflows" / name
                if not path.exists() and not path.is_symlink():
                    workflows.append((name, path, reference))
                elif path.is_file() and files.digest(path) == files.digest(reference):
                    if name not in self.journal.data["installed"]:
                        self.journal.data["installed"].append(name)
                else:
                    had_conflicts = True
                    self.ui.tell(f"Файл {name} сохранён. Чтобы установить файл проекта, переименуйте свой workflow "
                                 "и повторите Install.bat.",
                                 f"Existing {name} was kept. To install the project workflow, rename your workflow "
                                 "and run Install.bat again.", "action", "E09")
        self.journal.save()
        if not (nodes or models or workflows):
            return 0 if self.verify(selected, schemas) and not had_conflicts else 2
        if check and not self.ui.confirm("repair_files", "Восстановить перечисленные файлы?",
                                         "Repair the listed files?"):
            return 2
        if not self.close(self.dedicated()):
            return 3
        previous = self.instance
        errors = had_conflicts
        for node, path, current in nodes:
            try:
                self.install_node(node, path, current)
            except (OSError, ValueError) as error:
                self.ui.record(f"{node['name']}: {error}")
                self.ui.tell(f"Не удалось установить {node['name']}. См. отчёт.",
                             f"Could not install {node['name']}. See the report.", "error", "E06")
                errors = True
        for model, path in models:
            try:
                files.download_model(model, path, self.journal, self.guard,
                                     lambda done, total: print(f"  {gib(done)} / {gib(total)}", flush=True))
            except (OSError, ValueError, EOFError) as error:
                self.ui.record(f"{model['name']}: {error}")
                ru, en = download_problem(error)
                self.ui.tell(f"{model['name']}: {ru} Источник: {model['urls'][0]}",
                             f"{model['name']}: {en} Source: {model['urls'][0]}", "error", "E08")
                errors = True
        for name, path, ref in workflows:
            self.guard()
            if not runtime.private_destination(previous.base, path):
                raise ValueError("Workflow path is outside the selected installation")
            files.publish_bytes(path, ref.read_bytes())
            if name not in self.journal.data["installed"]:
                self.journal.data["installed"].append(name)
            self.journal.claim(path, "workflow", files.signature(path))
        self.ui.tell("Откройте снова тот же ComfyUI.",
                     "Reopen the same ComfyUI installation.", "step")
        if not self.bind(previous):
            return 2
        environment_ok = self.environment(selected, repair=False)
        files_ok = self.verify(selected, self.schemas())
        return 0 if environment_ok and files_ok and not errors else 2

    def removable(self, kind, path, snapshot):
        i = self.instance
        if not path.exists() or not runtime.private_destination(i.base, path) or files.linked(path):
            return False
        if kind == "workflow":
            return (path.parent == self.workflows() and path.name.casefold() in {name.casefold() for name in self.known()}
                    and files.signature(path) == snapshot)
        if self.journal.possibly_shared(path):
            return False
        if kind == "node":
            return (path.parent == Path(i.base) / "custom_nodes" and
                    path.name in {item["folder"] for item in self.man["nodes"]} and files.tree(path) == snapshot)
        if kind == "model":
            return any(path == Path(i.base) / "models" / m["folder"] / m["name"]
                       and [runtime.canonical(path.parent)] == i.folders.get(m["folder"])
                       for m in self.man["models"]) and files.signature(path) == snapshot
        return False

    def uninstall(self):
        owned = self.journal.data["files"]
        if not owned:
            self.ui.tell("Нет файлов с подтверждённым владением.", "No files with verified ownership.")
            return 0
        dedicated = self.dedicated()
        kinds = {"workflow"}
        for kind, ru, en in (("node", "s_tools", "s_tools"), ("model", "модели", "models")):
            if dedicated and any(item["kind"] == kind for item in owned.values()):
                if self.ui.confirm(f"remove_{kind}s", f"Предложить переместить {ru} в Корзину?",
                                   f"Include {en} in the files to recycle?"):
                    kinds.add(kind)
        targets = []
        for name, item in owned.items():
            path = Path(name)
            if item["kind"] in kinds and self.removable(item["kind"], path, item["snapshot"]):
                self.ui.tell(f"В Корзину: {path}", f"Recycle: {path}")
                targets.append((path, item))
            elif path.exists():
                self.ui.tell(f"Сохранён: {path}", f"Kept: {path}")
        if not targets:
            return 0
        if not self.ui.confirm("remove_files", "Переместить перечисленные файлы в Корзину?",
                               "Move the listed files to the Recycle Bin?") or not self.close(dedicated):
            return 3
        errors = False
        for path, item in targets:
            self.guard()
            if self.removable(item["kind"], path, item["snapshot"]) and recycle(path):
                del owned[runtime.canonical(path)]
                if item["kind"] == "workflow":
                    self.journal.data["installed"] = [name for name in self.journal.data["installed"]
                                                      if name.casefold() != path.name.casefold()]
                self.journal.save()
            else:
                errors = True
                self.ui.tell(f"Файл сохранён: {path}", f"File kept: {path}", "action", "E09")
        return 2 if errors else 0

    def run(self):
        if not self.bind():
            return 2
        with files.locked(self.state):
            self.journal = files.Journal(self.state / "instances", self.instance)
            if self.args.command == "uninstall":
                return self.uninstall()
            if not self.verify_separate_instance():
                return 2
            check = self.args.command == "check"
            selected = self.select(check)
            if not selected:
                return 3
            self.graphs = {name: json.loads((ROOT / "workflows" / name).read_text(encoding="utf-8"))
                           for name in selected}
            if not self.environment(selected):
                if check and runtime.selected_server(self, self.args.port):
                    self.verify(selected, self.schemas())
                return 2
            schemas = self.schemas()
            if check and self.verify(selected, schemas):
                return 0
            return self.apply(selected, schemas, check)


def args_for(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["install", "check", "uninstall"])
    parser.add_argument("--comfy", required=True)
    parser.add_argument("--base")
    parser.add_argument("--kind", default="manual")
    parser.add_argument("--extra-yaml", action="append")
    parser.add_argument("--lang", choices=("ru", "en"), default="en")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--set", action="append", default=[])
    parser.add_argument("--port", action="append", type=int)
    parser.add_argument("--workflows")
    parser.add_argument("--no-pause", action="store_true")
    args = parser.parse_args(argv)
    args.answers = {}
    for entry in args.set:
        key, separator, value = entry.partition("=")
        if separator and value.lower() in ("y", "n"):
            args.answers[key] = value.lower() == "y"
    return args


def update_check(console, man):
    if not console.confirm("check_update", "Проверить обновление на GitHub, если вы скачивали репозиторий давно?",
                           "Check for an update on GitHub if you downloaded the repository a while ago?"):
        return True
    try:
        with urllib.request.urlopen(man["update_url"], timeout=6) as response:
            remote = json.loads(response.read(1 << 20))
        if version(remote["version"]) > version(man["version"]):
            console.tell(f"Доступна версия {remote['version']}: {man['repo_url']}",
                         f"Version {remote['version']} is available: {man['repo_url']}", "action")
            return console.confirm("continue_update", "Продолжить с этой версией?", "Continue with this version?")
    except (OSError, ValueError, KeyError, TypeError) as error:
        console.record(f"Update check unavailable: {error}")
    return True


def main():
    if os.name == "nt":
        os.system("")
    args = args_for()
    console = Console(args)
    console.record(f"Mode: {args.command}; OS: {platform.platform()}; Python: {sys.version}, {sys.executable}")
    setup = None
    try:
        manifest = json.loads((TOOLS / "manifest.json").read_text(encoding="utf-8"))
        setup = Setup(args, console, manifest)
        modes = {"install": "Установка", "check": "Проверка", "uninstall": "Удаление"}
        title = f"{manifest['name']} {manifest['version']}"
        console.tell(f"{modes[args.command]} · {title}", f"{args.command.capitalize()} · {title}", "step")
        result = setup.run() if args.command == "uninstall" or update_check(console, manifest) else 3
    except (KeyboardInterrupt, EOFError):
        result = 3
    except Exception:
        console.record(traceback.format_exc())
        console.tell("Не удалось завершить работу. См. отчёт." if args.command != "uninstall" else
                     "Не удалось завершить удаление. Повторите проверку через Check.bat.",
                     "Could not finish. See the report." if args.command != "uninstall" else
                     "Could not finish removal. Run Check.bat for diagnostics.", "error", "E10")
        result = 1
    status = {0: "passed", 1: "failed", 2: "action required", 3: "cancelled"}[result]
    if result == 0 and args.command != "uninstall":
        console.tell("Все проверки пройдены. Ошибки при генерации всё ещё возможны.",
                     "All checks passed. Errors are still possible during generation.", "ok")
        console.tell("При проблеме запустите Check.bat и следуйте инструкциям. Если проблема осталась, "
                     f"отправьте отчёт разработчику: {CONTACT}",
                     "If a problem occurs, run Check.bat and follow the instructions. If it persists, "
                     f"send the report to the developer: {CONTACT}")
    elif result == 2:
        console.tell("Требуется действие. См. сообщения выше.", "Action required. See the messages above.", "action")
    elif result == 3:
        console.tell("Работа остановлена.", "Operation stopped.", "cancel")
    if args.command != "uninstall":
        user = setup.instance.user if setup and setup.instance else None
        if user is None and args.base:
            user = Path(args.base) / "user"
        try:
            console.report(status, user)
        except OSError:
            console.tell("Не удалось записать или открыть отчёт.", "Could not write or open the report.", "error", "E10")
            result = 1
    return result


if __name__ == "__main__":
    raise SystemExit(main())
