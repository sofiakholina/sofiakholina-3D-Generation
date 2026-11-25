# Если установка не завершилась / Troubleshooting

Сначала запустите **Check.bat** при открытом нужном ComfyUI. Если проблема остаётся, найдите `diagnostic_report.txt` по пути, который показал установщик, и отправьте файл разработчику. [Telegram](https://t.me/sofiakholina)

| Код | Что сделать |
| --- | --- |
| E01 | Запустите выбранный ComfyUI. Если его нет, установите [Comfy Desktop](https://www.comfy.org/download) с подходящим вариантом GPU. Если он не запускается, укажите его папку и приложите отчёт. |
| E02 | Оставьте открытым только нужный ComfyUI. Когда установщик попросит закрыть его или открыть снова, сделайте это до нажатия Enter. |
| E03 | Обновите ComfyUI штатным способом до указанной версии и откройте ту же установку. |
| E04 | Проверьте вариант запуска и тип GPU. Для CPU или неподтверждённой конфигурации следуйте подсказке установщика. |
| E05 | Проверьте этап сбоя PyTorch в отчёте. Если пакеты успели измениться, восстановите отдельную установку или создайте её заново. |
| E06 | Проверьте указанные папки нод и ошибки импорта в отчёте. Если Check предложит восстановить s_tools, прочитайте список файлов перед подтверждением. |
| E07 | Для отсутствующего workflow запустите Install. Для ошибки класса или входа в ноде приложите отчёт с названием workflow. |
| E08 | Проверьте папку модели, место на диске и источник, указанный установщиком. При повторном запуске незавершённая загрузка продолжится, если источник поддерживает докачку. |
| E09 | Если есть одноимённый workflow, переименуйте свой файл перед установкой. Если файл сохранился после Uninstall, проверьте сообщение и корзину выбранного диска. |
| E10 | Найдите путь к отчёту и проверьте записанную ошибку. При недоступной папке установщик попробует записать отчёт во временную папку Windows. |

## English

Run **Check.bat** with the intended ComfyUI open. If the problem persists, find `diagnostic_report.txt` at the path shown by the installer and send it to the developer. [Telegram](https://t.me/sofiakholina)

| Code | What to do |
| --- | --- |
| E01 | Start the selected ComfyUI. If you need to install it, get [Comfy Desktop](https://www.comfy.org/download) and select the appropriate GPU option. If it fails to start, provide its folder and attach the report. |
| E02 | Leave only the intended ComfyUI open. When asked to close or reopen it, do so before pressing Enter. |
| E03 | Update ComfyUI to the required version using its normal update method and open the same installation. |
| E04 | Check the launch configuration and GPU type. For CPU or an unverified GPU configuration, follow the installer instructions. |
| E05 | Check the failed PyTorch stage in the report. If packages were changed, restore or recreate the dedicated installation. |
| E06 | Check the node folders and import errors listed in the report. If Check offers to repair s_tools, review the listed files before confirming. |
| E07 | For a missing workflow, run Install. For a node class or input error, include the workflow name when sending the report. |
| E08 | Check the model folder, free disk space and the source shown by the installer. An interrupted download resumes on the next run if the source supports it. |
| E09 | If a workflow with the same name exists, rename your file before installing. For a file retained during Uninstall, check the message and the drive's Recycle Bin. |
| E10 | Find the report path and check the recorded error. If the installer folder is unwritable, the installer tries the Windows temporary folder. |
