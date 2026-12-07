
# sofiakholina-3D-Generation

**Русский** · [English](#english)

**Генерация 3D-модели (без текстуры) по одному или нескольким видам в ComfyUI**

Workflow:

- **3D-Gen_TripoSplat — 3D по одному фото** (точный результат, но с «квадратными» следами на модели)
- **3D-Gen_Trellis — 3D по одному фото** (результат средний, но поверхность гладкая)
- **3D-Gen_Pixal_MV — 3D по 1–4 видам** (результат не слишком хороший, но есть мультивиды)

**Видео по этим workflow на [YouTube](https://youtu.be/Sw3rYAtZyCk) и [VK](https://vkvideo.ru/video-226908262_456239133)**

**Важно: финальные workflow отличаются от показанных в видео**. Используйте автоматическую установку по инструкции ниже или обратите внимание на пункт 2 в инструкции внутри workflow, если устанавливаете вручную (добавились ноды).

**Workflow для текстурирования любой вашей 3D-модели:** [sofiakholina-3D-Texturing](https://github.com/sofiakholina/sofiakholina-3D-Texturing).

## Установка

**Только для видеокарт NVIDIA от 6 GB VRAM с актуальным драйвером и ComfyUI версии 0.45.0 или новее.**

Свободное место на диске: ComfyUI — около 6 GB, модели — 16,93 GB для трёх workflow (можно использовать только один).

### Автоматически (Windows)

1. Установите ComfyUI: [Comfy Desktop](https://www.comfy.org/download); также подойдёт [ComfyUI Portable](https://github.com/Comfy-Org/ComfyUI/releases).
2. [Скачайте этот репозиторий](https://github.com/sofiakholina/sofiakholina-3D-Generation/archive/refs/heads/main.zip), распакуйте в любую папку. После успешной установки эту папку можно удалить.
3. Откройте нужный ComfyUI и запустите **Install.bat** из архива. Далее установщик задаст вопросы и сделает всё сам.

   Если Windows покажет «Система Windows защитила ваш компьютер» — **Подробнее → Выполнить в любом случае**.

4. Workflow находятся в ComfyUI в левой панели **Рабочие процессы** (клавиша W в открытом Comfy).

### Вручную

Скачайте нужный workflow - **кнопка значка загрузки (Download raw file)**
- [3D-Gen_TripoSplat](https://github.com/sofiakholina/sofiakholina-3D-Generation/blob/main/workflows/3D-Gen_TripoSplat.json)
- [3D-Gen_Trellis](https://github.com/sofiakholina/sofiakholina-3D-Generation/blob/main/workflows/3D-Gen_Trellis.json)
- [3D-Gen_Pixal_MV](https://github.com/sofiakholina/sofiakholina-3D-Generation/blob/main/workflows/3D-Gen_Pixal_MV.json)

Перетяните файл workflow в открытый ComfyUI и выполните шаги из заметки **START** внутри workflow.

## Если не работает

Откройте нужный ComfyUI, запустите **Install.bat** и следуйте инструкциям. Если проблема осталась, найдите файл `diagnostic_report.txt` рядом с Install.bat или по пути из окна установщика. Проверьте, нет ли в отчёте личных данных, затем отправьте его разработчику в [Telegram](https://t.me/sofiakholina).

## Известные особенности

- Если Windows сообщает об отсутствии VCRUNTIME140.dll или MSVCP140.dll, установите Microsoft Visual C++ Redistributable: https://aka.ms/vc14/vc_redist.x64.exe
- В старом интерфейсе Comfy (не Nodes 2.0) видны служебные настройки Save 3D — их не нужно менять.

## Лицензия

GPL-3.0 (файл LICENSE). Сторонние шаблоны workflow и модели — со своими лицензиями. Ноды s_tools — [sofiakholina-s_tools](https://github.com/sofiakholina/sofiakholina-s_tools).

Файл [dino_v3_L_naf_fp32.safetensors](https://huggingface.co/Comfy-Org/Pixal3D) объединяет DINOv3 ViT-L/16 (DINOv3 License) и NAF (Apache-2.0).

---

## English

**Generate an untextured 3D model from one or more views in ComfyUI**

Workflows:

- **3D-Gen_TripoSplat — 3D from one photo** (accurate results, but with square marks on the model)
- **3D-Gen_Trellis — 3D from one photo** (fair results, but a smooth surface)
- **3D-Gen_Pixal_MV — 3D from 1–4 views** (limited quality, but supports multiple views)

**Videos about these workflows on [YouTube](https://youtu.be/Sw3rYAtZyCk) and [VK](https://vkvideo.ru/video-226908262_456239133)**

**Important: the final workflows differ from those shown in the video**. Use the automatic installation instructions below or pay attention to step 2 of the instructions inside the workflow if installing manually (new nodes have been added).

**Workflows for texturing any of your 3D models:** [sofiakholina-3D-Texturing](https://github.com/sofiakholina/sofiakholina-3D-Texturing).

## Install

**Requires an NVIDIA GPU with at least 6 GB VRAM and an up-to-date driver, and ComfyUI 0.45.0 or later.**

Free disk space: about 6 GB for ComfyUI and 16.93 GB for the models of all three workflows (you can use just one).

### Automatic (Windows)

1. Install ComfyUI: [Comfy Desktop](https://www.comfy.org/download) or [ComfyUI Portable](https://github.com/Comfy-Org/ComfyUI/releases).
2. [Download this repository](https://github.com/sofiakholina/sofiakholina-3D-Generation/archive/refs/heads/main.zip) and extract it to any folder. You can delete this folder after a successful installation.
3. Open the intended ComfyUI and run **Install.bat** from the archive. The installer will ask you a few questions and handle the rest.

   If Windows shows “Windows protected your PC”, select **More info → Run anyway**.

4. Find your workflows in the **Workflows** panel on the left in ComfyUI (press W while Comfy is open).

### Manual

Download the workflow you need (Download raw file button):
- [3D-Gen_TripoSplat](https://github.com/sofiakholina/sofiakholina-3D-Generation/blob/main/workflows/3D-Gen_TripoSplat.json)
- [3D-Gen_Trellis](https://github.com/sofiakholina/sofiakholina-3D-Generation/blob/main/workflows/3D-Gen_Trellis.json)
- [3D-Gen_Pixal_MV](https://github.com/sofiakholina/sofiakholina-3D-Generation/blob/main/workflows/3D-Gen_Pixal_MV.json)

Drag the workflow file into the open ComfyUI window and follow the steps in the **START** note inside the workflow.

## Troubleshooting

Open the intended ComfyUI, run **Install.bat** and follow the instructions. If the issue persists, find `diagnostic_report.txt` next to Install.bat or at the path shown by the installer. Review the report for personal information before sending it to the developer on [Telegram](https://t.me/sofiakholina).

## Known issues

- If Windows reports a missing VCRUNTIME140.dll or MSVCP140.dll, install the Microsoft Visual C++ Redistributable: https://aka.ms/vc14/vc_redist.x64.exe
- The older ComfyUI interface (not Nodes 2.0) shows internal Save 3D settings. Do not change them.

## License

GPL-3.0 (see LICENSE). Third-party workflow templates and models have their own licenses. s_tools nodes: [sofiakholina-s_tools](https://github.com/sofiakholina/sofiakholina-s_tools).

The [dino_v3_L_naf_fp32.safetensors](https://huggingface.co/Comfy-Org/Pixal3D) file combines DINOv3 ViT-L/16 (DINOv3 License) and NAF (Apache-2.0).

### Comfy Org workflow templates (MIT)

The workflows are based on [Comfy Org workflow templates](https://github.com/Comfy-Org/workflow_templates).

```
MIT License

Copyright (c) 2023-present Comfy Org

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
